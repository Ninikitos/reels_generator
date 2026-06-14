"""
ContentResearcher: generates a large, diverse set of code snippet + question
pairs by spreading calls across the topic bank and deduplicating results.

Output: research_YYYYMMDD_HHMMSS.json  (review it, then rename to posts.json)
"""

from __future__ import annotations

import json
import random
import time
from datetime import datetime
from pathlib import Path

import anthropic

from reel.config import Config
from reel.ai.topic_bank import all_topics, category_names

# ── Prompts ────────────────────────────────────────────────────────────────────

SYSTEM_PROMPT = """
You are a Python and computer science educator creating short coding quiz content
for Instagram Reels (@nickilin.dev).

Your audience: early-to-mid level developers preparing for coding interviews.

Rules for each snippet:
- CODE: 2–6 lines of Python, no imports unless they're part of the point
- QUESTION: one clear question that asks what the output is, what it does,
  or what concept it demonstrates — end with an emoji
- DIFFICULTY: tag it as "beginner", "intermediate", or "advanced"
- CONCEPT: one-line plain-English explanation of the core concept being tested
  (this helps with content planning, not shown on screen)
- Prefer surprising, non-obvious behavior that sparks "I didn't know that!" reactions
- Never use placeholder names like foo/bar — use realistic variable names

Return ONLY a valid JSON array. No preamble, no markdown fences, no explanation.
""".strip()

USER_PROMPT_TEMPLATE = """
Generate {count} unique coding quiz posts for the topic: "{topic}" (category: {category})

Each object must have exactly these keys:
  "code_snippet"  - the Python code (use \\n for newlines)
  "question"      - the quiz question with emoji
  "concept"       - one-line explanation of what this tests
  "difficulty"    - "beginner" | "intermediate" | "advanced"

Make each snippet meaningfully different from the others in this batch.
""".strip()


class ContentResearcher:
    """
    Generates 30–50 diverse code snippet + question pairs across the topic bank.

    Strategy:
    - Randomly samples N topics from the bank, spread across categories
    - Calls Claude once per topic (2–3 snippets per call = efficient)
    - Deduplicates by concept to avoid near-duplicate posts
    - Saves a dated JSON file for review before importing to posts.json
    """

    def __init__(self, config: Config) -> None:
        if not config.anthropic_api_key:
            raise EnvironmentError(
                "ANTHROPIC_API_KEY environment variable is not set.\n"
                "Export it: export ANTHROPIC_API_KEY=sk-ant-..."
            )
        self._config = config
        self._client = anthropic.Anthropic(api_key=config.anthropic_api_key)

    # ── Public interface ───────────────────────────────────────────────────────

    def run(
        self,
        total: int = 40,
        snippets_per_topic: int = 3,
        categories: list[str] | None = None,
        output_dir: Path = Path("."),
    ) -> Path:
        """
        Generate `total` snippets spread across topics and save to a dated JSON file.

        Args:
            total:               Target number of snippets (30–50 recommended)
            snippets_per_topic:  How many snippets to request per Claude call (2–4)
            categories:          Limit to specific categories (None = all)
            output_dir:          Where to save the output JSON

        Returns:
            Path to the saved JSON file.
        """
        topics    = self._sample_topics(total, snippets_per_topic, categories)
        results   = []
        seen      = set()  # deduplicate by concept

        total_calls = len(topics)
        print(f"🔍 Researching {total} snippets across {total_calls} topic batches...\n")

        for i, (category, topic) in enumerate(topics, 1):
            print(f"   [{i:02d}/{total_calls}] {category} → {topic}")
            try:
                batch = self._generate_batch(category, topic, snippets_per_topic)
                fresh = self._deduplicate(batch, seen)
                results.extend(fresh)
                seen.update(entry["concept"].lower() for entry in fresh)
                print(f"           +{len(fresh)} snippets (total: {len(results)})")

                # Respect API rate limits — short pause between calls
                if i < total_calls:
                    time.sleep(0.5)

            except Exception as exc:
                print(f"           ⚠️  Skipped ({exc})")
                continue

            if len(results) >= total:
                break

        output_path = self._save(results[:total], output_dir)
        self._print_summary(results[:total], output_path)
        return output_path

    # ── Private helpers ────────────────────────────────────────────────────────

    def _sample_topics(
        self,
        total: int,
        per_topic: int,
        categories: list[str] | None,
    ) -> list[tuple[str, str]]:
        """
        Sample topics evenly across categories so the output is diverse.
        Returns slightly more topics than needed to account for deduplication.
        """
        pool = all_topics()
        if categories:
            pool = [(c, t) for c, t in pool if c in categories]

        needed = (total // per_topic) + 4  # buffer for deduplication losses

        # Spread across categories: pick from each in round-robin style
        by_category: dict[str, list[tuple[str, str]]] = {}
        for c, t in pool:
            by_category.setdefault(c, []).append((c, t))

        # Shuffle within each category for variety
        for bucket in by_category.values():
            random.shuffle(bucket)

        # Round-robin across categories until we have enough
        selected: list[tuple[str, str]] = []
        category_list = list(by_category.values())
        i = 0
        while len(selected) < needed:
            bucket = category_list[i % len(category_list)]
            if bucket:
                selected.append(bucket.pop(0))
            i += 1
            if all(not b for b in category_list):
                break

        return selected

    def _generate_batch(self, category: str, topic: str, count: int) -> list[dict]:
        prompt = USER_PROMPT_TEMPLATE.format(
            count    = count,
            topic    = topic,
            category = category,
        )
        message = self._client.messages.create(
            model      = self._config.ai_model,
            max_tokens = 1024,
            system     = SYSTEM_PROMPT,
            messages   = [{"role": "user", "content": prompt}],
        )
        raw   = message.content[0].text.strip()
        clean = raw.removeprefix("```json").removesuffix("```").strip()

        entries = json.loads(clean)

        # Inject category metadata for review
        for entry in entries:
            entry["category"] = category
            entry["topic"]    = topic
            entry["exported"] = False
            entry["caption"]  = None
            entry["hashtags"] = None
            entry["published"] = False
            # broll_theme is left blank — user assigns it when matching to video
            entry["broll_theme"] = ""

        return entries

    def _deduplicate(self, batch: list[dict], seen: set[str]) -> list[dict]:
        """Remove entries whose concept is already in the seen set."""
        fresh = []
        for entry in batch:
            concept_key = entry.get("concept", "").lower()
            if concept_key and concept_key not in seen:
                fresh.append(entry)
                seen.add(concept_key)
        return fresh

    def _save(self, results: list[dict], output_dir: Path) -> Path:
        output_dir.mkdir(exist_ok=True)
        timestamp   = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = output_dir / f"research_{timestamp}.json"

        with open(output_path, "w") as f:
            json.dump(results, f, indent=2)

        return output_path

    def _print_summary(self, results: list[dict], path: Path) -> None:
        # Count by category
        by_category: dict[str, int] = {}
        by_difficulty: dict[str, int] = {}
        for r in results:
            by_category[r.get("category", "?")] = by_category.get(r.get("category", "?"), 0) + 1
            by_difficulty[r.get("difficulty", "?")] = by_difficulty.get(r.get("difficulty", "?"), 0) + 1

        print(f"\n{'─' * 50}")
        print(f"✅ Generated {len(results)} snippets → {path}\n")

        print("  By category:")
        for cat, count in sorted(by_category.items(), key=lambda x: -x[1]):
            bar = "█" * count
            print(f"    {cat:<30} {bar} ({count})")

        print("\n  By difficulty:")
        for diff, count in sorted(by_difficulty.items()):
            print(f"    {diff:<12} {count}")

        print(f"\n{'─' * 50}")
        print("📋 Next steps:")
        print(f"   1. Open {path.name} and review the snippets")
        print("   2. Fill in 'broll_theme' for each post (city / desk / coffee_shop / ...)")
        print("   3. Delete any you don't want")
        print("   4. Rename the file to posts.json")
        print("   5. Run: python generate_reel.py export")
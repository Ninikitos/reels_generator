from __future__ import annotations

import anthropic

from reel.config import Config
from reel.models import Post

# ── Prompts ────────────────────────────────────────────────────────────────────

SYSTEM_PROMPT = """
You are a social media copywriter for @nickilin.dev, an Instagram account
about Python coding, interview prep, and developer career growth.

Tone: sharp, relatable, slightly witty — like a senior dev friend texting you.
Audience: Python developers at early-to-mid level, especially interview preppers.

When writing captions:
- Open with a hook (no "Hey guys", no "In this post")
- Reference the code snippet naturally — don't just repeat the question
- Add context or a useful insight that makes following worthwhile
- End with a CTA tied to the question (e.g. "Drop your answer 👇")
- Keep it under 150 words

When writing hashtags:
- 15–20 hashtags
- Mix: broad (#python, #coding) + niche (#pythontips, #leetcode) + career (#techjobs, #softwareengineer)
- Return them as a single space-separated string starting with #
- No newlines inside the hashtag string

Return ONLY valid JSON with exactly two keys: "caption" and "hashtags".
No preamble, no markdown fences.
""".strip()

USER_PROMPT_TEMPLATE = """
Write an Instagram caption and hashtag set for this coding reel.

Code snippet:
{code_snippet}

Engagement question shown on screen:
{question}
""".strip()


class CaptionGenerator:
    """
    Generates an Instagram caption + hashtag block for each exported post.
    Keeps all copy logic isolated — swap the prompt or model without
    touching any other part of the pipeline.
    """

    def __init__(self, config: Config) -> None:
        if not config.anthropic_api_key:
            raise EnvironmentError(
                "ANTHROPIC_API_KEY environment variable is not set.\n"
                "Export it before running: export ANTHROPIC_API_KEY=sk-ant-..."
            )
        self._config = config
        self._client = anthropic.Anthropic(api_key=config.anthropic_api_key)

    # ── Public interface ───────────────────────────────────────────────────────

    def generate(self, post: Post) -> tuple[str, str]:
        """
        Generate caption and hashtags for a single post.
        Returns (caption, hashtags) as a tuple.
        """
        raw = self._call_api(post)
        return self._parse_response(raw)

    # ── Private helpers ────────────────────────────────────────────────────────

    def _call_api(self, post: Post) -> str:
        prompt = USER_PROMPT_TEMPLATE.format(
            code_snippet = post.code_snippet,
            question     = post.question,
        )
        message = self._client.messages.create(
            model      = self._config.ai_model,
            max_tokens = 512,
            system     = SYSTEM_PROMPT,
            messages   = [{"role": "user", "content": prompt}],
        )
        return message.content[0].text

    def _parse_response(self, raw: str) -> tuple[str, str]:
        import json
        try:
            clean  = raw.strip().removeprefix("```json").removesuffix("```").strip()
            result = json.loads(clean)
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"Claude returned invalid JSON.\nRaw response:\n{raw}"
            ) from exc

        caption  = result.get("caption", "").strip()
        hashtags = result.get("hashtags", "").strip()

        if not caption or not hashtags:
            raise ValueError(f"Missing caption or hashtags in response: {result}")

        return caption, hashtags
#!/usr/bin/env python3
"""
Instagram Reel Generator — @nickilin.dev

Commands:
  research  --total 40 [--categories ...] [--per-topic 3]
                        Research topics + generate code snippets via Claude AI
                        → saves research_YYYYMMDD_HHMMSS.json for review

  export                Render MP4 reels for all pending posts in posts.json
  captions              Generate Instagram captions + hashtags via Claude AI

Required environment variable (for AI steps):
  ANTHROPIC_API_KEY     Claude API key  (export ANTHROPIC_API_KEY=sk-ant-...)

Workflow:
  1. python generate_reel.py research --total 40
  2. Review research_*.json → fill broll_theme, delete unwanted → rename to posts.json
  3. python generate_reel.py export
  4. python generate_reel.py captions
  5. Post manually to Instagram 🎯
"""

import argparse
import sys
from pathlib import Path


from dotenv import load_dotenv
from reel import ReelGenerator
from reel.ai.topic_bank import category_names

load_dotenv()

def main() -> None:
    parser = argparse.ArgumentParser(
        prog        = "generate_reel.py",
        description = "Instagram Reel automation for @nickilin.dev",
        formatter_class = argparse.RawDescriptionHelpFormatter,
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # ── research ──────────────────────────────────────────────────────────────
    research_parser = sub.add_parser(
        "research",
        help="Generate diverse code snippet + question pairs via Claude AI",
    )
    research_parser.add_argument(
        "--total",
        type    = int,
        default = 40,
        help    = "Total number of snippets to generate (default: 40)",
    )
    research_parser.add_argument(
        "--per-topic",
        type    = int,
        default = 3,
        dest    = "per_topic",
        help    = "Snippets per Claude call / topic (default: 3)",
    )
    research_parser.add_argument(
        "--categories",
        nargs   = "+",
        default = None,
        metavar = "CATEGORY",
        help    = (
            "Limit to specific categories. Available: "
            + ", ".join(category_names())
        ),
    )
    research_parser.add_argument(
        "--output-dir",
        default = ".",
        dest    = "output_dir",
        help    = "Where to save the output JSON (default: current directory)",
    )

    # ── export ────────────────────────────────────────────────────────────────
    sub.add_parser("export", help="Render MP4 reels for all pending posts in posts.json")

    # ── captions ──────────────────────────────────────────────────────────────
    sub.add_parser("captions", help="Generate captions + hashtags for exported posts")

    # ── Parse + dispatch ──────────────────────────────────────────────────────
    args      = parser.parse_args()
    generator = ReelGenerator()

    if args.command == "research":
        from reel.ai.content_researcher import ContentResearcher
        from reel.config import Config
        researcher = ContentResearcher(Config())
        researcher.run(
            total              = args.total,
            snippets_per_topic = args.per_topic,
            categories         = args.categories,
            output_dir         = Path(args.output_dir),
        )

    elif args.command == "export":
        generator.run()

    elif args.command == "captions":
        from reel.ai.caption_generator import CaptionGenerator
        from reel.config import Config
        gen = CaptionGenerator(Config())
        repo = generator._repo
        for i, post in enumerate(repo.all()):
            if not post.exported:
                continue
            caption, hashtags = gen.generate(post)
            print(f"\n── Post {i + 1} ──\n{caption}\n\n{hashtags}")


if __name__ == "__main__":
    main()
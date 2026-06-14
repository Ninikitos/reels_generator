# Reels Generator — Project Reference

Instagram Reel automation for **@nickilin.dev**. Generates syntax-highlighted coding quiz videos (Python code + question overlays on b-roll footage) and the Instagram captions to go with them.

---

## Workflow

```
1. python main.py research --total 40
   → research_YYYYMMDD_HHMMSS.json

2. Open the JSON, fill in broll_theme, delete unwanted → rename to posts.json

3. python main.py export
   → output/post_001.mp4 … post_NNN.mp4

4. python main.py captions
   → prints caption + hashtags for each exported post

5. Post manually to Instagram
```

---

## Project Layout

```
reels_generator/
├── main.py                   # CLI entry point (research / export / captions)
├── posts.json                # Source of truth: all posts, export state
├── broll/                    # B-roll library, organized by theme
│   ├── city/                 #   city theme clips
│   └── desk/                 #   desk theme clips
├── output/                   # Rendered MP4s (post_001.mp4, …)
├── reel/
│   ├── __init__.py           # Re-exports ReelGenerator
│   ├── config.py             # Config dataclass — all tunable settings
│   ├── generator.py          # ReelGenerator facade (wires everything together)
│   ├── models/
│   │   └── post.py           # Post dataclass + JSON serialisation
│   ├── storage/
│   │   └── repository.py     # PostRepository — all reads/writes to posts.json
│   ├── media/
│   │   ├── clip_selector.py  # ClipSelector — b-roll picking + no-adjacent rule
│   │   └── processor.py      # VideoProcessor — MoviePy pipeline → MP4
│   ├── rendering/
│   │   └── renderer.py       # OverlayRenderer — PIL code block + question pill
│   └── ai/
│       ├── topic_bank.py     # TOPIC_BANK dict: 12 categories × 10 topics
│       ├── content_researcher.py  # ContentResearcher — calls Claude, saves JSON
│       └── caption_generator.py  # CaptionGenerator — calls Claude, returns copy
├── pyproject.toml
└── .env                      # ANTHROPIC_API_KEY (never committed)
```

---

## Call Stack

### `export` command

```
main.py
└── ReelGenerator.run()
    ├── PostRepository.pending()              → [(index, Post), …]
    ├── PostRepository.last_exported_clip()   → str | None
    ├── ClipSelector.seed_last_clip()         → seeds no-adjacent rule from prior run
    └── for each (index, post):
        └── ReelGenerator._process_one()
            ├── ClipSelector.pick(post.broll_theme)
            │   ├── _get_candidates(theme)
            │   │   └── _discover_clips(theme)   → scans broll/<theme>/
            │   └── random.choice (excluding last used)
            ├── VideoProcessor.export(post, clip_path, index)
            │   ├── _load_and_fit(clip_path)
            │   │   ├── VideoFileClip(clip_path)
            │   │   ├── resized()                → scale to cover 1080×1920
            │   │   ├── cropped()                → center-crop to exact dimensions
            │   │   └── Loop() or subclipped()   → loop short / trim long clips
            │   ├── _build_code_overlay(post.code_snippet)
            │   │   └── OverlayRenderer.render_code_block()
            │   │       ├── Pygments ImageFormatter (monokai, shrinks font to fit)
            │   │       └── _apply_rounded_mask()
            │   ├── _build_question_overlay(post.question, …)
            │   │   └── OverlayRenderer.render_question_block()
            │   │       ├── _wrap_text()          → greedy word-wrap in pixels
            │   │       └── draw.rounded_rectangle + draw.text
            │   ├── video.image_transform(apply_overlays)
            │   │   └── _composite(frame, overlays)   → PIL paste per frame
            │   └── write_videofile() → output/post_NNN.mp4
            └── PostRepository.mark_exported(index, clip_path)  → saves posts.json
```

### `research` command

```
main.py
└── ContentResearcher.run(total, snippets_per_topic, categories, output_dir)
    ├── _sample_topics()
    │   ├── all_topics()              → flat (category, topic) list from TOPIC_BANK
    │   └── round-robin across categories, shuffled within each
    └── for each (category, topic):
        ├── _generate_batch()
        │   └── anthropic.messages.create()   → JSON array of snippet dicts
        ├── _deduplicate()            → deduplicate by concept field
        └── _save() → research_YYYYMMDD_HHMMSS.json
```

### `captions` command

```
main.py
└── CaptionGenerator.generate(post)   → called for every exported post
    ├── _call_api(post)
    │   └── anthropic.messages.create()   → JSON {caption, hashtags}
    └── _parse_response(raw)          → (caption, hashtags)
```

---

## Data Model

### `Post` (posts.json entry)

| Field | Type | Description |
|---|---|---|
| `broll_theme` | str | Subfolder name under `broll/` (e.g. `"city"`, `"desk"`) |
| `code_snippet` | str | Python code rendered on screen |
| `question` | str | Quiz question shown as overlay pill |
| `exported` | bool | `true` after the MP4 is written |
| `clip_used` | str \| null | Relative path to the b-roll clip used |

The `research` command also writes `category`, `topic`, `concept`, `difficulty`, `caption`, `hashtags`, `published` fields into its output JSON — these are for your review only and are stripped when you rename/trim the file to `posts.json`.

---

## Configuration (`reel/config.py`)

All settings live in the frozen `Config` dataclass. Override by passing a custom instance.

| Setting | Default | What it controls |
|---|---|---|
| `ai_model` | `claude-haiku-4-5` | Claude model used for research + captions |
| `posts_json` | `posts.json` | Input data file |
| `broll_dir` | `broll/` | Root of b-roll library |
| `output_dir` | `output/` | Where MP4s are written |
| `target_width/height` | `1080 × 1920` | Output resolution (9:16) |
| `fps` | `30` | Video frame rate |
| `reel_duration` | `10` | Seconds per reel |
| `video_margin` | `25 px` | Gap between overlay and screen edge |
| `code_font_size` | `56` | Starting font size (auto-shrinks to fit) |
| `code_style` | `monokai` | Pygments colour scheme |
| `question_font_size` | `44` | Question pill font size |
| `question_bg_color` | `(20,20,20,210)` | RGBA pill background |

---

## Environment Variables

```
ANTHROPIC_API_KEY=sk-ant-...    # Required for research and captions commands
```

Set in `.env` at the project root (loaded automatically via `python-dotenv`).

---

## Adding a New B-roll Theme

1. Create `broll/<theme_name>/` and drop `.mov` or `.mp4` clips into it.
2. In `posts.json`, set `"broll_theme": "<theme_name>"` on any post.
3. No code changes needed — `ClipSelector` discovers folders dynamically.

## Adding a New Topic Category

Edit `reel/ai/topic_bank.py`: add a new key to `TOPIC_BANK` with a list of topic strings. The `research` command picks it up automatically via `all_topics()`.

## Changing the Visual Style

All rendering is in `reel/rendering/renderer.py` (`OverlayRenderer`):
- Code block appearance → `render_code_block()` (Pygments formatter settings)
- Question pill appearance → `render_question_block()` (colors, padding, font)
- Tunable constants are exposed through `Config` (see above)

## Changing the AI Prompts

- Research prompts: `SYSTEM_PROMPT` / `USER_PROMPT_TEMPLATE` in `reel/ai/content_researcher.py`
- Caption prompts: `SYSTEM_PROMPT` / `USER_PROMPT_TEMPLATE` in `reel/ai/caption_generator.py`

---

## Dependencies

| Package | Purpose |
|---|---|
| `anthropic` | Claude API client (research + captions) |
| `moviepy` | Video loading, cropping, looping, export |
| `pillow` | PIL image rendering (code block + question pill) |
| `pygments` | Syntax highlighting → PNG image |
| `python-dotenv` | `.env` loading |

Install / run with [uv](https://github.com/astral-sh/uv):

```bash
uv run main.py export
```

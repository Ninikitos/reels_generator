from __future__ import annotations

from .media import ClipSelector, VideoProcessor
from .rendering import OverlayRenderer
from .storage import PostRepository
from .config import Config

class ReelGenerator:
    """
    Facade: single entry point that wires all components together.

    Callers (generate_reel.py) interact only with this class —
    they're fully decoupled from the internals of how clips are
    selected, overlays are rendered, or videos are exported.

    Dependency graph:
        ReelGenerator
        ├── PostRepository   (reads / writes posts.json)
        ├── ClipSelector     (picks b-roll, enforces no-adjacent rule)
        ├── OverlayRenderer  (builds PIL images for code + question)
        └── VideoProcessor   (MoviePy pipeline → MP4)
    """

    def __init__(self, config: Config | None = None) -> None:
        self._config    = config or Config()
        self._repo      = PostRepository(self._config.posts_json)
        self._selector  = ClipSelector(self._config)
        self._renderer  = OverlayRenderer(self._config)
        self._processor = VideoProcessor(self._config, self._renderer)

    # ── Public interface ───────────────────────────────────────────────────────

    def run(self) -> None:
        """Process all pending posts sequentially."""
        pending = self._repo.pending()

        if not pending:
            print("✅ All posts already exported! Update posts.json and re-run.")
            return

        print(f"🎬 {len(pending)} post(s) to export | "
              f"{len(self._repo.all())} total in posts.json\n")

        # Seed the selector so the no-adjacent rule holds across runs
        self._selector.seed_last_clip(self._repo.last_exported_clip())

        for index, post in pending:
            self._process_one(index, post)

        print("🏁 All done! Check the output/ folder.")

    # ── Private helpers ────────────────────────────────────────────────────────

    def _process_one(self, index: int, post) -> None:
        label = f"[{index + 1}/{len(self._repo.all())}]"
        print(f"{label} theme={post.broll_theme!r} | {post.question[:50]}...")

        try:
            clip_path = self._selector.pick(post.broll_theme)
            print(f"      clip  → {clip_path}")

            out_path  = self._processor.export(post, clip_path, index + 1)
            print(f"      saved → {out_path}\n")

            self._repo.mark_exported(index, clip_path)

        except Exception as exc:
            print(f"\n❌ Failed on post {index + 1}: {exc}")
            raise SystemExit(1) from exc
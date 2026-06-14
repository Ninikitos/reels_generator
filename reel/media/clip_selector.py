from __future__ import annotations

import random
from pathlib import Path

from reel.config import Config


class ClipSelector:
    """
    Strategy: encapsulates the b-roll selection algorithm.

    Rules:
    - Picks from the theme subfolder specified per post.
    - Never picks the same clip as the one immediately before it
      (no back-to-back repeats), even across separate script runs.
    - Falls back to any clip if a theme folder has only one option.

    Swapping selection logic (e.g. least-recently-used, weighted) means
    only changing this class — callers stay untouched.
    """

    def __init__(self, config: Config) -> None:
        self._config    = config
        self._last_clip: str | None = None

    # ── Public interface ───────────────────────────────────────────────────────

    def seed_last_clip(self, clip: str | None) -> None:
        """Pre-seed from the last exported clip (preserves rule across runs)."""
        self._last_clip = clip

    def pick(self, theme: str) -> str:
        """
        Pick a clip from the given theme folder, avoiding the last used clip.
        Updates internal state so the next call respects the rule automatically.
        """
        candidates = self._get_candidates(theme)
        chosen = random.choice(candidates)
        self._last_clip = chosen
        return chosen

    # ── Private helpers ────────────────────────────────────────────────────────

    def _get_candidates(self, theme: str) -> list[str]:
        clips = self._discover_clips(theme)

        # Filter out the last clip to prevent back-to-back repeat
        without_last = [c for c in clips if c != self._last_clip]

        # Fallback: if the folder only has one clip, allow repeat
        return without_last if without_last else clips

    def _discover_clips(self, theme: str) -> list[str]:
        folder = self._config.broll_dir / theme

        if not folder.exists():
            raise FileNotFoundError(
                f"B-roll theme folder not found: '{folder}'\n"
                f"Available themes: {self._list_available_themes()}"
            )

        clips = [
            str(p) for p in folder.iterdir()
            if p.suffix in self._config.video_extensions
        ]

        if not clips:
            raise FileNotFoundError(
                f"No video files found in: '{folder}'\n"
                f"Supported formats: {self._config.video_extensions}"
            )

        return clips

    def _list_available_themes(self) -> list[str]:
        broll = self._config.broll_dir
        if not broll.exists():
            return []
        return [d.name for d in broll.iterdir() if d.is_dir()]
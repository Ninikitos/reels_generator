from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image
from moviepy.video.io.VideoFileClip import VideoFileClip
from moviepy.video.fx.Loop import Loop

from reel.config import Config
from ..models import Post
from ..rendering import OverlayRenderer


class VideoProcessor:
    """
    Single Responsibility: everything that touches MoviePy lives here.

    Given a Post and a clip path, it:
      1. Loads the .MOV / .MP4
      2. Crops + resizes to 9:16 (1080×1920)
      3. Loops or trims to the configured duration
      4. Composites code + question overlays on every frame
      5. Exports a ready-to-post .MP4
    """

    def __init__(self, config: Config, renderer: OverlayRenderer) -> None:
        self._config   = config
        self._renderer = renderer

    # ── Public interface ───────────────────────────────────────────────────────

    def export(self, post: Post, clip_path: str, output_index: int) -> Path:
        """
        Full pipeline: clip → overlays → MP4.
        Returns the path of the exported file.
        """
        cfg = self._config
        cfg.output_dir.mkdir(exist_ok=True)

        video = self._load_and_fit(clip_path)

        # Pre-render overlays once (not per-frame) for performance
        code_img, code_pos = self._build_code_overlay(post.code_snippet)
        q_img,    q_pos    = self._build_question_overlay(post.question, code_pos, code_img.height)

        def apply_overlays(frame: np.ndarray) -> np.ndarray:
            return self._composite(frame, [(code_img, code_pos), (q_img, q_pos)])

        final      = video.image_transform(apply_overlays)
        out_path   = cfg.output_dir / f"post_{output_index:03d}.mp4"

        final.write_videofile(
            str(out_path),
            fps    = cfg.fps,
            codec  = "libx264",
            audio  = False,
            preset = "fast",
            logger = None,
        )

        video.close()
        return out_path

    # ── Private helpers ────────────────────────────────────────────────────────

    def _load_and_fit(self, clip_path: str) -> VideoFileClip:
        """Load, resize to fill 9:16, center-crop, then loop/trim."""
        cfg   = self._config
        video = VideoFileClip(clip_path)

        # Scale up to cover the target canvas
        vid_w, vid_h = video.size
        scale  = max(cfg.target_width / vid_w, cfg.target_height / vid_h)
        new_w  = int(vid_w * scale)
        new_h  = int(vid_h * scale)
        video  = video.resized((new_w, new_h))

        # Center-crop to exact target dimensions
        cx = (new_w - cfg.target_width)  // 2
        cy = (new_h - cfg.target_height) // 2
        video = video.cropped(
            x1 = cx, y1 = cy,
            x2 = cx + cfg.target_width,
            y2 = cy + cfg.target_height,
        )

        # Loop if shorter than desired duration, trim if longer
        if video.duration < cfg.reel_duration:
            video = video.with_effects([Loop(duration=cfg.reel_duration)])
        else:
            video = video.subclipped(0, cfg.reel_duration)

        return video

    def _build_code_overlay(self, code: str) -> tuple[Image.Image, tuple[int, int]]:
        cfg       = self._config
        max_width = cfg.target_width - cfg.video_margin * 2
        img       = self._renderer.render_code_block(code, max_width)
        x         = (cfg.target_width - img.width) // 2
        y         = cfg.target_height // 4
        return img, (x, y)

    def _build_question_overlay(
        self,
        question: str,
        code_pos: tuple[int, int],
        code_height: int,
    ) -> tuple[Image.Image, tuple[int, int]]:
        cfg       = self._config
        max_width = cfg.target_width - cfg.video_margin * 2
        img       = self._renderer.render_question_block(question, max_width)
        x         = (cfg.target_width - img.width) // 2
        y         = code_pos[1] + code_height + 50
        return img, (x, y)

    @staticmethod
    def _composite(
        frame: np.ndarray,
        overlays: list[tuple[Image.Image, tuple[int, int]]],
    ) -> np.ndarray:
        """Paste each PIL RGBA overlay onto the video frame at its position."""
        base = Image.fromarray(frame).convert("RGBA")
        for img, pos in overlays:
            base.paste(img, pos, img)
        return np.array(base.convert("RGB"))
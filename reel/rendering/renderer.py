from __future__ import annotations

from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from pygments import highlight
from pygments.formatters import ImageFormatter
from pygments.lexers import PythonLexer

from reel.config import Config


class OverlayRenderer:
    """
    Factory: builds PIL Image overlays (code block + question pill)
    that VideoProcessor composites onto each video frame.

    Keeping rendering isolated here means tweaking fonts, colors, or
    styling never touches video logic.
    """

    def __init__(self, config: Config) -> None:
        self._config = config
        self._font   = self._resolve_font(config.question_font_size)

    # ── Public interface ───────────────────────────────────────────────────────

    def render_code_block(self, code: str, max_width: int) -> Image.Image:
        """
        Syntax-highlighted code rendered via Pygments → PIL RGBA image
        with rounded corners. Font size shrinks until the image fits max_width.
        """
        font_size = self._config.code_font_size

        while True:
            formatter = ImageFormatter(
                style        = self._config.code_style,
                font_size    = font_size,
                line_numbers = False,
                image_pad    = self._config.code_padding,
                line_pad     = self._config.code_line_pad,
            )
            png_bytes = highlight(code, PythonLexer(), formatter)
            img = Image.open(BytesIO(png_bytes)).convert("RGBA")

            if img.width <= max_width:
                break

            # Scale font proportionally; subtract padding so scaling targets content
            pad = self._config.code_padding * 2
            scale = (max_width - pad) / max(img.width - pad, 1)
            new_size = max(8, int(font_size * scale))
            if new_size >= font_size:
                break  # can't shrink further (already at minimum)
            font_size = new_size

        return self._apply_rounded_mask(img)

    def render_question_block(self, text: str, max_width: int) -> Image.Image:
        """
        Question text inside a dark rounded pill → PIL RGBA image.
        Text is word-wrapped and centered.
        """
        cfg     = self._config
        img_w   = max_width
        usable  = img_w - cfg.question_padding * 2
        lines   = self._wrap_text(text, usable)

        line_h  = cfg.question_font_size + 12
        img_h   = len(lines) * line_h + cfg.question_padding * 2

        img  = Image.new("RGBA", (img_w, img_h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)

        draw.rounded_rectangle(
            [0, 0, img_w, img_h],
            radius = cfg.corner_radius,
            fill   = cfg.question_bg_color,
        )

        y = cfg.question_padding
        for line in lines:
            lw = int(draw.textlength(line, font=self._font))
            x  = (img_w - lw) // 2
            draw.text((x, y), line, font=self._font, fill=cfg.question_text_color)
            y += line_h

        return img

    # ── Private helpers ────────────────────────────────────────────────────────

    def _wrap_text(self, text: str, max_width: int) -> list[str]:
        """Greedy word-wrap to fit text within max_width pixels."""
        dummy_draw = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
        words, lines, line = text.split(), [], []

        for word in words:
            trial = " ".join(line + [word])
            w = dummy_draw.textlength(trial, font=self._font)
            if w <= max_width:
                line.append(word)
            else:
                if line:
                    lines.append(" ".join(line))
                line = [word]

        if line:
            lines.append(" ".join(line))

        return lines

    def _apply_rounded_mask(self, img: Image.Image) -> Image.Image:
        """Clip an image to rounded corners via an alpha mask."""
        mask = Image.new("L", img.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle(
            [0, 0, *img.size],
            radius = self._config.corner_radius,
            fill   = 255,
        )
        img.putalpha(mask)
        return img

    @staticmethod
    def _resolve_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
        for path in Config().font_candidates:
            if Path(path).exists():
                return ImageFont.truetype(path, size)
        return ImageFont.load_default()
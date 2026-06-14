import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Config:
    """
    Central configuration for the reel generator.
    frozen=True makes it immutable settings shouldn't change at runtime.
    """
    # General
    anthropic_api_key: str = field(default_factory=lambda: os.getenv("ANTHROPIC_API_KEY", ""))
    ai_model: str = "claude-haiku-4-5"

    # Paths
    posts_json: Path  = field(default=Path("posts.json"))
    broll_dir:  Path  = field(default=Path("broll"))
    output_dir: Path  = field(default=Path("output"))

    # Video
    target_width:   int   = 1080
    target_height:  int   = 1920
    fps:            int   = 30
    reel_duration:  int   = 10       # seconds
    video_margin:   int   = 25       # px gap from all video edges

    # Code overlay
    code_font_size: int   = 56
    code_style:     str   = "monokai"
    code_padding:   int   = 50
    code_line_pad:  int   = 20       # px between code lines (Pygments default is 2)

    # Question overlay
    question_font_size:  int   = 44
    question_padding:    int   = 40
    question_bg_color:   tuple = (20, 20, 20, 210)
    question_text_color: tuple = (255, 255, 255, 255)
    corner_radius:       int   = 26

    # Supported b-roll extensions
    video_extensions: tuple = (".mov", ".MOV", ".mp4", ".MP4")

    # System font fallback candidates (tried in order)
    font_candidates: tuple = (
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf",
        "/System/Library/Fonts/Menlo.ttc",
        "/Library/Fonts/Arial Bold.ttf",
        "/Windows/Fonts/arialbd.ttf",
    )
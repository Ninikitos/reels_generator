from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Post:
    """
    Represents a single Instagram reel entry from posts.json.
    Using a typed dataclass keeps the data shape explicit and IDE-friendly.
    """

    broll_theme:   str
    code_snippet:  str
    question:      str
    exported:      bool        = False
    clip_used:     str | None  = None

    # ── Serialization ─────────────────────────────────────────────────────────

    @classmethod
    def from_dict(cls, data: dict) -> Post:
        return cls(
            broll_theme  = data["broll_theme"],
            code_snippet = data["code_snippet"],
            question     = data["question"],
            exported     = data.get("exported", False),
            clip_used    = data.get("clip_used"),
        )

    def to_dict(self) -> dict:
        return {
            "broll_theme":  self.broll_theme,
            "code_snippet": self.code_snippet,
            "question":     self.question,
            "exported":     self.exported,
            "clip_used":    self.clip_used,
        }

    def __repr__(self) -> str:
        status = "✅" if self.exported else "⏳"
        return f"{status} Post(theme={self.broll_theme!r}, question={self.question[:40]!r}...)"
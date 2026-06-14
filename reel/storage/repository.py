from __future__ import annotations

import json
from pathlib import Path
from typing import Iterator

from ..models import Post


class PostRepository:
    """
    Repository pattern: abstracts all reads and writes to posts.json.

    The rest of the app works with Post objects and never touches
    JSON directly — if the storage format ever changes, only this
    class needs to update.
    """

    def __init__(self, path: Path) -> None:
        if not path.exists():
            raise FileNotFoundError(
                f"posts.json not found at {path}. "
                "Create it with at least one entry before running."
            )
        self._path  = path
        self._posts = self._load()

    # ── Public interface ───────────────────────────────────────────────────────

    def all(self) -> list[Post]:
        """Return all posts."""
        return list(self._posts)

    def pending(self) -> list[tuple[int, Post]]:
        """Return (index, post) pairs for posts not yet exported."""
        return [(i, p) for i, p in enumerate(self._posts) if not p.exported]

    def last_exported_clip(self) -> str | None:
        """
        Return the clip path used for the most recently exported post.
        Used to seed the no-adjacent-repeat rule across runs.
        """
        for post in reversed(self._posts):
            if post.exported and post.clip_used:
                return post.clip_used
        return None

    def mark_exported(self, index: int, clip_used: str) -> None:
        """Mark a post as done and persist immediately."""
        self._posts[index].exported  = True
        self._posts[index].clip_used = clip_used
        self._save()

    # ── Private helpers ────────────────────────────────────────────────────────

    def _load(self) -> list[Post]:
        with open(self._path) as f:
            return [Post.from_dict(entry) for entry in json.load(f)]

    def _save(self) -> None:
        with open(self._path, "w") as f:
            json.dump([p.to_dict() for p in self._posts], f, indent=2)

    def __len__(self) -> int:
        return len(self._posts)

    def __iter__(self) -> Iterator[Post]:
        return iter(self._posts)
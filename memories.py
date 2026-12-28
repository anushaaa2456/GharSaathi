"""Family memory wall: photo resizing and the portable album file."""

from __future__ import annotations

import base64
import io
import json
from typing import Any

from PIL import Image, ImageOps

MAX_MEMORIES = 24


def shrink_photo(raw: bytes, max_side: int = 1100) -> str:
    """Fix rotation, resize and return a base64 JPEG (metadata such as GPS is dropped)."""
    try:
        with Image.open(io.BytesIO(raw)) as img:
            photo = ImageOps.exif_transpose(img).convert("RGB")
            photo.thumbnail((max_side, max_side))
            out = io.BytesIO()
            photo.save(out, "JPEG", quality=82)
    except (OSError, Image.DecompressionBombError) as exc:
        raise ValueError("That photo could not be opened. Please try a JPG or PNG.") from exc
    return base64.b64encode(out.getvalue()).decode("ascii")


def export_album(memories: list[dict[str, str]], background: str) -> str:
    return json.dumps({"memories": memories, "background": background}, ensure_ascii=False)


def load_album(text: str) -> tuple[list[dict[str, str]], str]:
    """Read an album file. Every photo is re-encoded so nothing unsafe reaches the page."""
    data: Any = json.loads(text)
    if not isinstance(data, dict) or not isinstance(data.get("memories"), list):
        raise ValueError("This is not a GharSaathi album file.")

    def safe(value: Any) -> str:
        try:
            return shrink_photo(base64.b64decode(str(value), validate=True))
        except ValueError:
            return ""

    items = []
    for m in data["memories"][:MAX_MEMORIES]:
        if isinstance(m, dict) and (image := safe(m.get("image"))):
            items.append(
                {
                    "title": str(m.get("title") or "A memory")[:80],
                    "year": str(m.get("year") or "")[:20],
                    "story": str(m.get("story") or "")[:800],
                    "image": image,
                    "tags": str(m.get("tags") or "")[:120],
                    "audio": a if (a := str(m.get("audio") or "")).startswith("UklGR") and a.replace("+", "").replace("/", "").rstrip("=").isalnum() else "",
                }
            )
    return items, safe(data.get("background")) if data.get("background") else ""

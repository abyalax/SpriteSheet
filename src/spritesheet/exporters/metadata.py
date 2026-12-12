"""JSON metadata export: where each frame sits, for game engines and other tools."""

from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from spritesheet.core.sheet import Sheet
from spritesheet.core.sprite import Sprite
from spritesheet.shell.errors import ExportError


def export_metadata_json(
    sprite: Sprite,
    path: str | Path,
    *,
    sheet: Sheet | None = None,
    image_name: str | None = None,
    indices: Iterable[int] | None = None,
    indent: int | None = 2,
    overwrite: bool = False,
) -> Path:
    """Write a JSON sidecar describing where each frame sits on its sheet.

    The schema is intentionally simple and engine-agnostic::

        {
          "image": "idle.png",
          "size": {"w": 2688, "h": 539},
          "frameCount": 6,
          "frames": [
            {"index": 0, "label": null, "x": 0, "y": 0, "w": 448, "h": 539}
          ]
        }

    Args:
        sprite: Sprite whose frame boxes are described.
        path: Output file. A ``.json`` suffix is added when missing.
        sheet: The sheet the frames were cut from (or packed onto), used for the
            ``image``/``size`` fields. Omit it to leave those out.
        image_name: Overrides the ``image`` field; defaults to ``sheet.name`` plus
            ``.png`` when ``sheet`` is given.
        indices: Frames to describe, in the order given. Defaults to every frame.
        indent: Passed straight to :func:`json.dumps`; ``None`` writes it compact.
        overwrite: Overwrite an existing file.
    """
    chosen = list(range(len(sprite))) if indices is None else list(indices)
    if not chosen:
        raise ExportError(f"Sprite '{sprite.name}' has no frames to describe.")
    for index in chosen:
        sprite.check_index(index)

    frames: list[dict[str, Any]] = []
    for index in chosen:
        frame = sprite.frames[index]
        left, top, right, bottom = frame.box if frame.box is not None else (0, 0, *frame.size)
        frames.append(
            {
                "index": index,
                "label": frame.label,
                "x": left,
                "y": top,
                "w": right - left,
                "h": bottom - top,
            }
        )

    payload: dict[str, Any] = {}
    if sheet is not None:
        payload["image"] = image_name or f"{sheet.name}.png"
        payload["size"] = {"w": sheet.width, "h": sheet.height}
    elif image_name is not None:
        payload["image"] = image_name
    payload["frameCount"] = len(frames)
    payload["frames"] = frames

    target = _prepare(path, overwrite)
    try:
        target.write_text(json.dumps(payload, indent=indent), encoding="utf-8")
    except OSError as error:
        raise ExportError(f"Cannot write '{target}': {error}") from error
    return target


def _prepare(path: str | Path, overwrite: bool) -> Path:
    target = Path(path).expanduser()
    if target.suffix.lower() != ".json":
        target = target.with_name(target.name + ".json")
    if target.exists() and not overwrite:
        raise ExportError(f"{target} already exists; use --force to overwrite it.")
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        raise ExportError(f"Cannot create folder '{target.parent}': {error}") from error
    return target

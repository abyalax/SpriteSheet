"""Pack frames tightly onto one texture atlas sheet (unlike `merge`, cells are not
all the same size, so there is far less wasted space for a game engine to load).
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from PIL import Image

from spritesheet.shell.colors import RGBA
from spritesheet.core.frame import Frame
from spritesheet.core.sheet import Sheet
from spritesheet.core.sprite import Sprite
from spritesheet.shell.errors import MergeError
from spritesheet.processing.crop import auto_crop_frame


@dataclass(frozen=True)
class AtlasResult:
    """The packed sheet and a sprite whose frames point into it, in packing order."""

    sheet: Sheet
    sprite: Sprite


def pack_atlas(
    sprites: Sequence[Sprite],
    *,
    name: str = "atlas",
    padding: int = 1,
    max_width: int | None = None,
    trim: bool = False,
    background: RGBA = (0, 0, 0, 0),
) -> AtlasResult:
    """Pack every frame of ``sprites`` onto one sheet with a simple shelf packer.

    Frames are sorted tallest first and placed left to right, starting a new shelf
    (row) whenever the next frame would not fit in the remaining width. This is not
    as tight as a full bin-packer, but needs no extra dependency and packs well for
    the mixed frame sizes a sprite sheet typically has.

    Args:
        sprites: Sprites to pack; their own frame order is not preserved, since
            frames are placed by size for a tighter fit.
        name: Name for the new sheet and sprite.
        padding: Pixels kept between frames and around the sheet's edge.
        max_width: Sheet width to pack into. Defaults to a roughly square estimate
            from the total frame area.
        trim: Auto-crop each frame's transparent border before packing it (see
            :func:`spritesheet.processing.crop.auto_crop_frame`).
        background: RGBA fill of the sheet; transparent by default.
    """
    if not sprites:
        raise MergeError("Nothing to pack: give at least one sprite.")
    frames = [auto_crop_frame(frame) if trim else frame for sprite in sprites for frame in sprite]
    if not frames:
        raise MergeError("The selected sprites have no frames.")
    if padding < 0:
        raise MergeError("padding must not be negative.")
    if max_width is not None and max_width < 1:
        raise MergeError("max_width must be at least 1.")

    width_limit = max_width or _estimate_width(frames, padding)
    order = sorted(range(len(frames)), key=lambda i: frames[i].height, reverse=True)

    shelf_x = padding
    shelf_y = padding
    shelf_height = 0
    sheet_width = padding
    placements: list[tuple[Frame, int, int]] = []
    for index in order:
        frame = frames[index]
        box_w, box_h = frame.width + padding, frame.height + padding
        if shelf_x > padding and shelf_x + box_w > width_limit:
            shelf_y += shelf_height
            shelf_x = padding
            shelf_height = 0
        placements.append((frame, shelf_x, shelf_y))
        sheet_width = max(sheet_width, shelf_x + box_w)
        shelf_x += box_w
        shelf_height = max(shelf_height, box_h)
    sheet_height = shelf_y + shelf_height + padding
    sheet_width += padding

    canvas = Image.new("RGBA", (sheet_width, sheet_height), background)
    placed: list[Frame] = []
    for frame, x, y in placements:
        canvas.alpha_composite(frame.image, dest=(x, y))
        placed.append(
            Frame(frame.image.copy(), box=(x, y, x + frame.width, y + frame.height), label=frame.label)
        )

    sheet = Sheet(canvas, name)
    return AtlasResult(sheet=sheet, sprite=Sprite(name, placed, source=name))


def _estimate_width(frames: Sequence[Frame], padding: int) -> int:
    """A squarish starting width, based on the total area every frame needs."""
    total_area = sum((frame.width + padding) * (frame.height + padding) for frame in frames)
    widest = max(frame.width for frame in frames) + padding
    return max(widest, math.ceil(math.sqrt(total_area)))

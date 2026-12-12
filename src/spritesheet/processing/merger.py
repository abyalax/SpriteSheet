"""Pack frames from one or more sprites into a single sheet."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from PIL import Image

from spritesheet.shell.colors import RGBA
from spritesheet.core.frame import Frame
from spritesheet.core.sheet import Sheet
from spritesheet.core.sprite import Sprite
from spritesheet.shell.errors import MergeError

type Align = Literal["center", "top-left", "bottom-center"]
ALIGNMENTS: tuple[Align, ...] = ("center", "top-left", "bottom-center")


@dataclass(frozen=True)
class MergeResult:
    """The packed sheet and a sprite whose frames point into it."""

    sheet: Sheet
    sprite: Sprite


def merge_sprites(
    sprites: Sequence[Sprite],
    *,
    name: str = "merged",
    columns: int | None = None,
    padding: int = 0,
    align: Align = "center",
    background: RGBA = (0, 0, 0, 0),
    row_per_sprite: bool = False,
) -> MergeResult:
    """Place all frames of ``sprites`` on one sheet of equally sized cells.

    Args:
        sprites: Sprites to merge; frames keep their order.
        name: Name for the new sheet and sprite.
        columns: Cells per row. Defaults to the widest sprite when ``row_per_sprite``
            is set and to a roughly square layout otherwise.
        padding: Pixels between cells and around the border.
        align: Where a frame sits inside a cell that is larger than the frame.
        background: RGBA fill of the sheet; transparent by default.
        row_per_sprite: Start every sprite on a new row, leaving the rest of its last row empty.
    """
    if not sprites:
        raise MergeError("Nothing to merge: give at least one sprite.")
    total = sum(len(sprite) for sprite in sprites)
    if total == 0:
        raise MergeError("The selected sprites have no frames.")
    if align not in ALIGNMENTS:
        raise MergeError(f"Unknown alignment '{align}'. Use one of: {', '.join(ALIGNMENTS)}.")
    if padding < 0:
        raise MergeError("padding must not be negative.")

    if columns is None:
        columns = max(len(s) for s in sprites) if row_per_sprite else math.ceil(math.sqrt(total))
    if columns < 1:
        raise MergeError("columns must be at least 1.")
    columns = min(columns, max(len(s) for s in sprites) if row_per_sprite else total)

    slots = _arrange(sprites, columns, row_per_sprite)
    cell_w = max(frame.width for sprite in sprites for frame in sprite)
    cell_h = max(frame.height for sprite in sprites for frame in sprite)
    rows = math.ceil(len(slots) / columns)

    sheet_w = padding + columns * (cell_w + padding)
    sheet_h = padding + rows * (cell_h + padding)
    canvas = Image.new("RGBA", (sheet_w, sheet_h), background)

    placed: list[Frame] = []
    for position, frame in enumerate(slots):
        if frame is None:
            continue
        row, col = divmod(position, columns)
        cell_x = padding + col * (cell_w + padding)
        cell_y = padding + row * (cell_h + padding)
        dx, dy = _offset(align, cell_w - frame.width, cell_h - frame.height)
        x, y = cell_x + dx, cell_y + dy
        canvas.alpha_composite(frame.image, dest=(x, y))
        placed.append(
            Frame(frame.image.copy(), box=(x, y, x + frame.width, y + frame.height), label=frame.label)
        )

    sheet = Sheet(canvas, name)
    return MergeResult(sheet=sheet, sprite=Sprite(name, placed, source=name))


def _arrange(sprites: Sequence[Sprite], columns: int, row_per_sprite: bool) -> list[Frame | None]:
    """Order frames into grid slots; ``None`` marks an intentionally empty cell."""
    slots: list[Frame | None] = []
    for sprite in sprites:
        slots.extend(sprite.frames)
        if row_per_sprite:
            slots.extend([None] * (-len(slots) % columns))
    return slots


def _offset(align: Align, spare_x: int, spare_y: int) -> tuple[int, int]:
    match align:
        case "top-left":
            return 0, 0
        case "bottom-center":
            return spare_x // 2, spare_y
        case _:
            return spare_x // 2, spare_y // 2

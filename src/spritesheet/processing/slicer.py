"""Cut a sheet into frames along a regular grid."""

from __future__ import annotations

from dataclasses import dataclass

from spritesheet.core.frame import Box, Frame
from spritesheet.core.sheet import Sheet
from spritesheet.core.sprite import Sprite
from spritesheet.errors import SliceError


@dataclass(frozen=True)
class GridSpec:
    """A regular grid of equally sized cells.

    ``margin`` is the border around the whole grid and ``spacing`` the gap between
    neighbouring cells, both in pixels.
    """

    rows: int
    cols: int
    cell_width: int
    cell_height: int
    margin: int = 0
    spacing: int = 0

    @property
    def count(self) -> int:
        return self.rows * self.cols

    def boxes(self) -> list[Box]:
        """Cell rectangles in reading order (left to right, top to bottom)."""
        step_x = self.cell_width + self.spacing
        step_y = self.cell_height + self.spacing
        boxes: list[Box] = []
        for row in range(self.rows):
            top = self.margin + row * step_y
            for col in range(self.cols):
                left = self.margin + col * step_x
                boxes.append((left, top, left + self.cell_width, top + self.cell_height))
        return boxes


def resolve_grid(
    size: tuple[int, int],
    *,
    rows: int | None = None,
    cols: int | None = None,
    cell_width: int | None = None,
    cell_height: int | None = None,
    margin: int = 0,
    spacing: int = 0,
) -> GridSpec:
    """Fill in whatever the caller left out and check that the grid fits ``size``.

    Each axis needs either a cell count or a cell size. When only the count is given
    the cell size is the largest one that fits; when only the size is given as many
    cells as fit are used.
    """
    if margin < 0 or spacing < 0:
        raise SliceError("margin and spacing must not be negative.")
    width, height = size
    cols, cell_width = _resolve_axis("column", "cell width", width, cols, cell_width, margin, spacing)
    rows, cell_height = _resolve_axis("row", "cell height", height, rows, cell_height, margin, spacing)
    return GridSpec(rows, cols, cell_width, cell_height, margin, spacing)


def _resolve_axis(
    count_label: str,
    size_label: str,
    total: int,
    count: int | None,
    cell: int | None,
    margin: int,
    spacing: int,
) -> tuple[int, int]:
    if (count is not None and count < 1) or (cell is not None and cell < 1):
        raise SliceError(f"The {count_label} count and the {size_label} must be at least 1.")
    usable = total - 2 * margin
    if usable < 1:
        raise SliceError(f"The margin leaves no room along the {size_label.split()[1]}.")

    if count is None and cell is None:
        raise SliceError(f"Give the number of {count_label}s or the {size_label}.")
    if cell is None:
        assert count is not None
        cell = (usable - (count - 1) * spacing) // count
        if cell < 1:
            raise SliceError(f"{count} {count_label}s do not fit in {total}px.")
    elif count is None:
        count = (usable + spacing) // (cell + spacing)
        if count < 1:
            raise SliceError(f"A {size_label} of {cell}px does not fit in {total}px.")
    elif count * cell + (count - 1) * spacing > usable:
        raise SliceError(
            f"{count} {count_label}s of {cell}px need "
            f"{count * cell + (count - 1) * spacing}px but only {usable}px are available."
        )
    return count, cell


def slice_sheet(
    sheet: Sheet,
    spec: GridSpec,
    *,
    name: str | None = None,
    skip_empty: bool = False,
) -> Sprite:
    """Cut ``sheet`` along ``spec`` and return the frames as a sprite.

    Args:
        sheet: The sheet to cut.
        spec: Grid layout, see :func:`resolve_grid`.
        name: Name of the resulting sprite; defaults to the sheet name.
        skip_empty: Drop cells that are completely transparent.
    """
    frames: list[Frame] = []
    for box in spec.boxes():
        _, _, right, bottom = box
        if right > sheet.width or bottom > sheet.height:
            raise SliceError(f"Cell {box} falls outside the {sheet.width}x{sheet.height} sheet.")
        frame = Frame(sheet.image.crop(box), box=box)
        if skip_empty and frame.is_empty:
            continue
        frames.append(frame)
    return Sprite(name or sheet.name, frames, source=sheet.name)

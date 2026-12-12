"""Cut a sheet into frames along a regular grid, by hand or auto-detected."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from spritesheet.shell.colors import RGB
from spritesheet.core.frame import Box, Frame
from spritesheet.core.sheet import Sheet
from spritesheet.core.sprite import Sprite
from spritesheet.shell.errors import SliceError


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
    return _cut(sheet, spec.boxes(), name=name, skip_empty=skip_empty)


# -- automatic grid detection -------------------------------------------------------------------


@dataclass(frozen=True)
class DetectedGrid:
    """Cell rectangles inferred from a sheet's own gutters, in reading order.

    Unlike :class:`GridSpec`, cells are not required to share one size: each row and
    column keeps whatever height or width its own gutters imply, which copes with
    sheets where frames are trimmed to different sizes but still laid out in a grid.
    """

    rows: int
    cols: int
    boxes: list[Box]


def detect_grid(sheet: Sheet, *, background: RGB | None = None, tolerance: int = 20) -> DetectedGrid:
    """Infer a grid from rows and columns that are entirely empty (gutters).

    A pixel counts as empty when it is fully transparent, or - for sheets with no
    alpha channel - close enough to ``background`` (auto-detected from the corners
    when not given). Cells are the non-empty spans crossed with each other, so this
    only works when there is at least one fully empty row between every pair of
    rows of frames, and one fully empty column between every pair of columns -
    a single pixel of margin or spacing is enough.

    Args:
        sheet: The sheet to inspect.
        background: Colour treated as empty; ``None`` auto-detects it from the
            corners for sheets without transparency.
        tolerance: Largest per-channel difference from ``background`` still
            counted as empty.

    Raises:
        SliceError: No gutter was found on one or both axes, which usually means
            the frames touch with no margin or spacing. Use ``slice grid`` with
            explicit ``--rows``/``--cols`` (or ``--cell-w``/``--cell-h``) instead.
    """
    if tolerance < 0:
        raise SliceError("tolerance must not be negative.")
    if background is None and not sheet.has_alpha:
        background = sheet.guess_background()

    data = np.asarray(sheet.image, dtype=np.int16)
    alpha = data[..., 3]
    if background is None:
        empty = alpha == 0
    else:
        key = np.asarray(background, dtype=np.int16)
        distance = np.abs(data[..., :3] - key).max(axis=-1)
        empty = (alpha == 0) | (distance <= tolerance)

    row_spans = _spans(empty.all(axis=1))
    col_spans = _spans(empty.all(axis=0))
    if not row_spans or not col_spans:
        raise SliceError(
            "Cannot auto-detect a grid: no fully empty row or column separates the frames. "
            "Use 'slice grid' with explicit --rows/--cols (or --cell-w/--cell-h) instead."
        )

    boxes = [(left, top, right, bottom) for top, bottom in row_spans for left, right in col_spans]
    return DetectedGrid(rows=len(row_spans), cols=len(col_spans), boxes=boxes)


def slice_detected(
    sheet: Sheet,
    detected: DetectedGrid,
    *,
    name: str | None = None,
    skip_empty: bool = False,
) -> Sprite:
    """Cut ``sheet`` along a grid found by :func:`detect_grid`."""
    return _cut(sheet, detected.boxes, name=name, skip_empty=skip_empty)


def _spans(is_empty: np.ndarray) -> list[tuple[int, int]]:
    """Pixel ranges ``(start, end)`` (end exclusive) where ``is_empty`` is False."""
    spans: list[tuple[int, int]] = []
    start: int | None = None
    for index, empty in enumerate(is_empty.tolist()):
        if not empty and start is None:
            start = index
        elif empty and start is not None:
            spans.append((start, index))
            start = None
    if start is not None:
        spans.append((start, len(is_empty)))
    return spans


def _cut(sheet: Sheet, boxes: list[Box], *, name: str | None, skip_empty: bool) -> Sprite:
    frames: list[Frame] = []
    for box in boxes:
        _, _, right, bottom = box
        if right > sheet.width or bottom > sheet.height:
            raise SliceError(f"Cell {box} falls outside the {sheet.width}x{sheet.height} sheet.")
        frame = Frame(sheet.image.crop(box), box=box)
        if skip_empty and frame.is_empty:
            continue
        frames.append(frame)
    return Sprite(name or sheet.name, frames, source=sheet.name)

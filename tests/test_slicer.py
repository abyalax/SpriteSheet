import pytest
from PIL import Image

from spritesheet.core.sheet import Sheet
from spritesheet.shell.errors import SliceError
from spritesheet.processing.slicer import GridSpec, detect_grid, resolve_grid, slice_detected, slice_sheet


def test_rows_and_cols_fill_the_sheet():
    spec = resolve_grid((40, 20), rows=2, cols=4)
    assert (spec.cell_width, spec.cell_height) == (10, 10)
    assert spec.count == 8


def test_cell_size_determines_count():
    spec = resolve_grid((40, 20), cell_width=10, cell_height=10)
    assert (spec.cols, spec.rows) == (4, 2)


def test_margin_and_spacing_are_respected():
    spec = resolve_grid((50, 30), rows=1, cols=3, margin=2, spacing=3)
    assert spec.cell_width == (50 - 4 - 6) // 3
    boxes = spec.boxes()
    assert boxes[0][0] == 2
    assert boxes[1][0] - boxes[0][2] == 3


def test_boxes_are_in_reading_order():
    boxes = GridSpec(rows=2, cols=2, cell_width=5, cell_height=4).boxes()
    assert boxes == [(0, 0, 5, 4), (5, 0, 10, 4), (0, 4, 5, 8), (5, 4, 10, 8)]


@pytest.mark.parametrize(
    "kwargs",
    [
        {"rows": 2},  # horizontal axis unspecified
        {"rows": 0, "cols": 2},
        {"rows": 2, "cols": 2, "cell_width": 30, "cell_height": 5},  # does not fit
        {"rows": 1, "cols": 50},  # cell would be < 1px
        {"rows": 1, "cols": 1, "margin": 30},
    ],
)
def test_invalid_grids_raise(kwargs):
    with pytest.raises(SliceError):
        resolve_grid((40, 20), **kwargs)


def test_slice_sheet_returns_frames_with_boxes(color_sheet):
    sprite = slice_sheet(color_sheet, resolve_grid(color_sheet.size, rows=2, cols=4))
    assert len(sprite) == 8
    assert sprite.source == "colors"
    assert sprite[5].box == (10, 10, 20, 20)
    assert sprite[5].image.getpixel((0, 0)) == (150, 105, 100, 255)


def test_skip_empty_drops_transparent_cells(color_sheet):
    color_sheet.image.paste((0, 0, 0, 0), (0, 0, 10, 10))
    sprite = slice_sheet(color_sheet, resolve_grid(color_sheet.size, rows=2, cols=4), skip_empty=True)
    assert len(sprite) == 7


# -- automatic grid detection ---------------------------------------------------------------


def _gutter_sheet() -> Sheet:
    """A 20x14 canvas with 2x2 opaque squares, each 3x3px, separated by 2px empty gutters.

    Content is inset inside each cell rather than filling it, to show that the detected
    span is the tight extent of the content itself, not a nominal fixed-size cell.
    """
    image = Image.new("RGBA", (20, 14), (0, 0, 0, 0))
    for left, top in ((0, 0), (10, 0), (0, 8), (10, 8)):
        image.paste((200, 50, 50, 255), (left + 1, top + 1, left + 4, top + 4))
    return Sheet(image, "gutters")


def test_detect_grid_finds_cells_from_gutters():
    detected = detect_grid(_gutter_sheet())
    assert (detected.rows, detected.cols) == (2, 2)
    assert detected.boxes == [(1, 1, 4, 4), (11, 1, 14, 4), (1, 9, 4, 12), (11, 9, 14, 12)]


def test_slice_detected_cuts_along_the_detected_grid():
    sheet = _gutter_sheet()
    sprite = slice_detected(sheet, detect_grid(sheet), name="cells")
    assert sprite.name == "cells"
    assert sprite.source == "gutters"
    assert len(sprite) == 4
    assert sprite[0].box == (1, 1, 4, 4)
    assert sprite[0].image.getpixel((0, 0)) == (200, 50, 50, 255)


def test_detect_grid_raises_when_there_is_no_gutter():
    image = Image.new("RGBA", (10, 10), (10, 20, 30, 255))  # fully opaque, nothing empty anywhere
    with pytest.raises(SliceError, match="auto-detect"):
        detect_grid(Sheet(image, "solid"))


def test_detect_grid_uses_guessed_background_for_opaque_sheets(green_screen_sheet):
    detected = detect_grid(green_screen_sheet)
    assert (detected.rows, detected.cols) == (1, 1)
    assert detected.boxes == [(10, 10, 30, 30)]


def test_detect_grid_accepts_an_explicit_background_color():
    image = Image.new("RGBA", (10, 10), (1, 2, 3, 255))
    image.paste((250, 250, 250, 255), (2, 2, 6, 6))
    detected = detect_grid(Sheet(image, "explicit"), background=(1, 2, 3))
    assert detected.boxes == [(2, 2, 6, 6)]


def test_detect_grid_rejects_negative_tolerance(green_screen_sheet):
    with pytest.raises(SliceError):
        detect_grid(green_screen_sheet, tolerance=-1)

import pytest

from spritesheet.errors import SliceError
from spritesheet.processing.slicer import GridSpec, resolve_grid, slice_sheet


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

import pytest
from PIL import Image

from spritesheet.core.frame import Frame
from spritesheet.core.sprite import Sprite
from spritesheet.shell.errors import MergeError
from spritesheet.processing.merger import merge_sprites
from spritesheet.processing.slicer import resolve_grid, slice_sheet


def solid(width, height, color):
    return Frame(Image.new("RGBA", (width, height), color))


def test_round_trip_slice_then_merge_reproduces_sheet(color_sheet):
    sprite = slice_sheet(color_sheet, resolve_grid(color_sheet.size, rows=2, cols=4))
    result = merge_sprites([sprite], columns=4)
    assert result.sheet.size == color_sheet.size
    assert result.sheet.image.tobytes() == color_sheet.image.tobytes()


def test_padding_adds_gaps_and_border():
    sprite = Sprite("s", [solid(4, 4, (255, 0, 0, 255)) for _ in range(2)])
    result = merge_sprites([sprite], columns=2, padding=2)
    assert result.sheet.size == (2 + 2 * 6, 2 + 6)
    assert result.sprite[0].box == (2, 2, 6, 6)
    assert result.sprite[1].box == (8, 2, 12, 6)
    assert result.sheet.image.getpixel((0, 0))[3] == 0


def test_alignment_inside_larger_cell():
    sprite = Sprite("s", [solid(10, 10, (0, 0, 255, 255)), solid(4, 4, (255, 0, 0, 255))])
    bottom = merge_sprites([sprite], columns=2, align="bottom-center").sprite[1].box
    top = merge_sprites([sprite], columns=2, align="top-left").sprite[1].box
    centered = merge_sprites([sprite], columns=2, align="center").sprite[1].box
    assert bottom == (13, 6, 17, 10)
    assert top == (10, 0, 14, 4)
    assert centered == (13, 3, 17, 7)


def test_row_per_sprite_pads_the_last_row():
    first = Sprite("a", [solid(2, 2, (255, 0, 0, 255)) for _ in range(3)])
    second = Sprite("b", [solid(2, 2, (0, 255, 0, 255)) for _ in range(2)])
    result = merge_sprites([first, second], row_per_sprite=True)
    assert result.sheet.size == (6, 4)
    assert [frame.box[1] for frame in result.sprite] == [0, 0, 0, 2, 2]


def test_default_layout_is_roughly_square():
    sprite = Sprite("s", [solid(2, 2, (1, 2, 3, 255)) for _ in range(9)])
    assert merge_sprites([sprite]).sheet.size == (6, 6)


def test_background_fill():
    sprite = Sprite("s", [solid(2, 2, (255, 0, 0, 255))])
    result = merge_sprites([sprite], padding=1, background=(0, 255, 0, 255))
    assert result.sheet.image.getpixel((0, 0)) == (0, 255, 0, 255)


def test_semi_transparent_pixels_are_preserved():
    sprite = Sprite("s", [Frame(Image.new("RGBA", (2, 2), (200, 100, 50, 128)))])
    assert merge_sprites([sprite]).sheet.image.getpixel((0, 0)) == (200, 100, 50, 128)


def test_errors():
    with pytest.raises(MergeError):
        merge_sprites([])
    with pytest.raises(MergeError):
        merge_sprites([Sprite("empty")])
    with pytest.raises(MergeError):
        merge_sprites([Sprite("s", [solid(1, 1, (0, 0, 0, 255))])], columns=0)
    with pytest.raises(MergeError):
        merge_sprites([Sprite("s", [solid(1, 1, (0, 0, 0, 255))])], padding=-1)

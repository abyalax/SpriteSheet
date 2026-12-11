import pytest
from PIL import Image

from spritesheet.render.compositor import checkerboard, composite


def test_checkerboard_alternates_colors():
    board = checkerboard((16, 16), cell=4)
    assert board.size == (16, 16)
    assert board.mode == "RGBA"
    top_left = board.getpixel((0, 0))
    next_square = board.getpixel((4, 0))
    assert top_left != next_square
    # Two cells over is the same tone again.
    assert board.getpixel((8, 0)) == top_left


def test_checkerboard_rejects_tiny_cell():
    with pytest.raises(ValueError):
        checkerboard((10, 10), cell=0)


def test_composite_on_checkerboard_is_fully_opaque():
    transparent = Image.new("RGBA", (8, 8), (255, 0, 0, 0))
    result = composite(transparent, background=None)
    assert result.mode == "RGBA"
    # A fully transparent source pixel shows the (opaque) backdrop through it.
    assert result.getpixel((0, 0))[3] == 255


def test_composite_on_solid_color_blends_alpha():
    half = Image.new("RGBA", (4, 4), (255, 0, 0, 128))
    result = composite(half, background=(0, 255, 0))
    red, green, blue, alpha = result.getpixel((0, 0))
    assert alpha == 255
    # Roughly half red over green: red channel should sit between the two.
    assert 90 < red < 160
    assert 90 < green < 160
    assert blue == 0


def test_composite_fully_opaque_pixel_ignores_background():
    opaque = Image.new("RGBA", (4, 4), (10, 20, 30, 255))
    result = composite(opaque, background=(0, 255, 0))
    assert result.getpixel((0, 0)) == (10, 20, 30, 255)


def test_composite_converts_non_rgba_input():
    rgb = Image.new("RGB", (4, 4), (1, 2, 3))
    result = composite(rgb, background=(0, 0, 0))
    assert result.mode == "RGBA"
    assert result.getpixel((0, 0)) == (1, 2, 3, 255)

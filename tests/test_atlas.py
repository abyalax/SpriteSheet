import pytest
from PIL import Image

from spritesheet.core.frame import Frame
from spritesheet.core.sprite import Sprite
from spritesheet.shell.errors import MergeError
from spritesheet.processing.atlas import pack_atlas


def solid(width, height, color=(255, 0, 0, 255)):
    return Frame(Image.new("RGBA", (width, height), color))


def test_two_equal_frames_pack_side_by_side_until_the_width_runs_out():
    sprite = Sprite("s", [solid(4, 4), solid(4, 4)])
    result = pack_atlas([sprite], padding=0, max_width=10)
    assert result.sheet.size == (8, 4)
    assert [f.box for f in result.sprite] == [(0, 0, 4, 4), (4, 0, 8, 4)]


def test_padding_surrounds_every_frame():
    sprite = Sprite("s", [solid(4, 4), solid(4, 4)])
    result = pack_atlas([sprite], padding=1, max_width=8)
    assert result.sheet.size == (7, 12)
    assert [f.box for f in result.sprite] == [(1, 1, 5, 5), (1, 6, 5, 10)]


def test_tallest_frame_is_placed_first_and_starts_its_own_shelf():
    sprite = Sprite("s", [solid(4, 6), solid(4, 4), solid(4, 4)])
    result = pack_atlas([sprite], padding=0, max_width=6)
    assert result.sheet.size == (4, 14)
    assert [f.box for f in result.sprite] == [(0, 0, 4, 6), (0, 6, 4, 10), (0, 10, 4, 14)]


def test_frames_of_every_sprite_are_combined():
    first = Sprite("a", [solid(2, 2)])
    second = Sprite("b", [solid(2, 2), solid(2, 2)])
    result = pack_atlas([first, second], padding=0, max_width=20)
    assert len(result.sprite) == 3


def test_name_sets_sheet_and_sprite_name():
    result = pack_atlas([Sprite("s", [solid(2, 2)])], name="packed")
    assert result.sheet.name == "packed"
    assert result.sprite.name == "packed"
    assert result.sprite.source == "packed"


def test_background_defaults_to_transparent():
    result = pack_atlas([Sprite("s", [solid(2, 2)])], padding=2, max_width=10)
    assert result.sheet.image.getpixel((0, 0))[3] == 0


def test_background_fill_is_applied():
    result = pack_atlas([Sprite("s", [solid(2, 2)])], padding=2, max_width=10, background=(0, 255, 0, 255))
    assert result.sheet.image.getpixel((0, 0)) == (0, 255, 0, 255)


def test_trim_crops_transparent_borders_before_packing():
    padded = Frame(Image.new("RGBA", (10, 10), (0, 0, 0, 0)))
    padded.image.paste((255, 0, 0, 255), (3, 3, 7, 7))  # a 4x4 opaque square, inset
    sprite = Sprite("s", [padded])
    result = pack_atlas([sprite], padding=0, max_width=10, trim=True)
    assert result.sheet.size == (4, 4)


def test_without_trim_the_full_frame_size_is_kept():
    padded = Frame(Image.new("RGBA", (10, 10), (0, 0, 0, 0)))
    padded.image.paste((255, 0, 0, 255), (3, 3, 7, 7))
    sprite = Sprite("s", [padded])
    result = pack_atlas([sprite], padding=0, max_width=10, trim=False)
    assert result.sheet.size == (10, 10)


def test_default_max_width_is_roughly_square():
    sprite = Sprite("s", [solid(2, 2) for _ in range(9)])
    width, height = pack_atlas([sprite], padding=0).sheet.size
    assert width <= 10  # not one long single row
    assert height <= 10  # not one long single column


def test_errors():
    with pytest.raises(MergeError):
        pack_atlas([])
    with pytest.raises(MergeError):
        pack_atlas([Sprite("empty")])
    with pytest.raises(MergeError):
        pack_atlas([Sprite("s", [solid(1, 1)])], padding=-1)
    with pytest.raises(MergeError):
        pack_atlas([Sprite("s", [solid(1, 1)])], max_width=0)

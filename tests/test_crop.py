import pytest
from PIL import Image

from spritesheet.core.frame import Frame
from spritesheet.core.sprite import Sprite
from spritesheet.shell.errors import FrameError
from spritesheet.processing.crop import auto_crop_frame, auto_crop_sprite


def _padded_frame(box=None) -> Frame:
    """A 10x10 frame with a 4x4 opaque square at (3, 3)-(7, 7)."""
    image = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
    image.paste((255, 0, 0, 255), (3, 3, 7, 7))
    return Frame(image, box=box)


def test_crops_to_the_opaque_bounding_box():
    cropped = auto_crop_frame(_padded_frame())
    assert cropped.size == (4, 4)
    assert cropped.image.getpixel((0, 0)) == (255, 0, 0, 255)


def test_padding_keeps_a_transparent_border():
    cropped = auto_crop_frame(_padded_frame(), padding=2)
    assert cropped.size == (8, 8)
    # Two pixels of transparent border, then the opaque square starts.
    assert cropped.image.getpixel((0, 0))[3] == 0
    assert cropped.image.getpixel((2, 2)) == (255, 0, 0, 255)


def test_padding_is_clamped_to_the_frame_edges():
    cropped = auto_crop_frame(_padded_frame(), padding=100)
    assert cropped.size == (10, 10)


def test_rejects_negative_padding():
    with pytest.raises(FrameError):
        auto_crop_frame(_padded_frame(), padding=-1)


def test_fully_transparent_frame_is_unchanged():
    frame = Frame(Image.new("RGBA", (5, 5), (0, 0, 0, 0)))
    cropped = auto_crop_frame(frame)
    assert cropped.size == (5, 5)


def test_box_is_shifted_to_match_the_crop():
    frame = _padded_frame(box=(100, 200, 110, 210))
    cropped = auto_crop_frame(frame)
    assert cropped.box == (103, 203, 107, 207)


def test_frame_without_a_box_stays_without_one():
    cropped = auto_crop_frame(_padded_frame())
    assert cropped.box is None


def test_label_is_preserved():
    frame = Frame(_padded_frame().image, label="punch")
    assert auto_crop_frame(frame).label == "punch"


def test_auto_crop_sprite_crops_every_frame():
    sprite = Sprite("anim", [_padded_frame(), _padded_frame()])
    cropped = auto_crop_sprite(sprite, padding=1)
    assert len(cropped) == 2
    assert all(frame.size == (6, 6) for frame in cropped)
    assert cropped.name == "anim"

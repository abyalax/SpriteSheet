import pytest
from PIL import Image, ImageSequence

from spritesheet.core.frame import Frame
from spritesheet.core.sprite import Sprite
from spritesheet.shell.errors import ExportError
from spritesheet.exporters.gif import export_sprite_gif


def _anim(count: int = 3) -> Sprite:
    frames = []
    for i in range(count):
        image = Image.new("RGBA", (6, 6), (0, 0, 0, 0))
        image.paste((i * 40, 0, 0, 255), (0, 0, 3, 3))
        frames.append(Frame(image))
    return Sprite("anim", frames)


def test_writes_every_frame_and_adds_suffix(tmp_path):
    target = export_sprite_gif(_anim(4), tmp_path / "nested" / "out")
    assert target.name == "out.gif"
    with Image.open(target) as image:
        pages = list(ImageSequence.Iterator(image))
        assert len(pages) == 4


def test_fully_transparent_pixel_stays_transparent(tmp_path):
    frames = [Frame(Image.new("RGBA", (4, 4), (0, 0, 0, 0)))]
    target = export_sprite_gif(Sprite("blank", frames), tmp_path / "a.gif")
    with Image.open(target) as image:
        assert image.convert("RGBA").getpixel((0, 0))[3] == 0


def test_opaque_pixel_survives_with_its_color(tmp_path):
    image = Image.new("RGBA", (4, 4), (10, 200, 30, 255))
    target = export_sprite_gif(Sprite("solid", [Frame(image)]), tmp_path / "a.gif")
    with Image.open(target) as saved:
        rgba = saved.convert("RGBA")
        red, green, blue, alpha = rgba.getpixel((0, 0))
        assert alpha == 255
        assert (red, green, blue) == (10, 200, 30)


def test_translucent_pixel_is_blended_onto_matte(tmp_path):
    image = Image.new("RGBA", (4, 4), (255, 0, 0, 200))  # above the 128 threshold: stays opaque
    target = export_sprite_gif(Sprite("half", [Frame(image)]), tmp_path / "a.gif", matte=(0, 255, 0))
    with Image.open(target) as saved:
        red, green, _blue, alpha = saved.convert("RGBA").getpixel((0, 0))
        assert alpha == 255
        assert red > 0  # some of the original red remains
        assert green > 0  # blended with the green matte


def test_loop_count_is_written(tmp_path):
    target = export_sprite_gif(_anim(2), tmp_path / "a.gif", loop=3)
    with Image.open(target) as image:
        assert image.info.get("loop") == 3


def test_fps_controls_frame_delay(tmp_path):
    target = export_sprite_gif(_anim(2), tmp_path / "a.gif", fps=10.0)
    with Image.open(target) as image:
        assert image.info["duration"] == 100


def test_slow_fps_is_not_rounded_to_zero(tmp_path):
    target = export_sprite_gif(_anim(2), tmp_path / "a.gif", fps=200.0)
    with Image.open(target) as image:
        assert image.info["duration"] >= 20


def test_indices_choose_and_order_frames(tmp_path):
    target = export_sprite_gif(_anim(4), tmp_path / "a.gif", indices=[2, 0])
    with Image.open(target) as image:
        assert len(list(ImageSequence.Iterator(image))) == 2


def test_rejects_non_positive_fps(tmp_path):
    with pytest.raises(ExportError, match="fps"):
        export_sprite_gif(_anim(), tmp_path / "a.gif", fps=0)


def test_empty_sprite_raises(tmp_path):
    with pytest.raises(ExportError):
        export_sprite_gif(Sprite("none"), tmp_path / "a.gif")


def test_existing_file_needs_force(tmp_path):
    export_sprite_gif(_anim(2), tmp_path / "a.gif")
    with pytest.raises(ExportError, match="--force"):
        export_sprite_gif(_anim(2), tmp_path / "a.gif")
    export_sprite_gif(_anim(2), tmp_path / "a.gif", overwrite=True)

import pytest

from spritesheet.core.sheet import Sheet
from spritesheet.shell.errors import SheetError


def test_load_converts_to_rgba(assets):
    sheet = Sheet.load(assets / "Idle.jpeg")
    assert sheet.image.mode == "RGBA"
    assert sheet.size == (2555, 539)
    assert sheet.name == "Idle"
    assert not sheet.has_alpha


def test_load_missing_file_raises(tmp_path):
    with pytest.raises(SheetError, match="not found"):
        Sheet.load(tmp_path / "nope.png")


def test_load_rejects_unknown_extension(tmp_path):
    file = tmp_path / "notes.txt"
    file.write_text("hello")
    with pytest.raises(SheetError, match="Unsupported"):
        Sheet.load(file)


def test_load_rejects_corrupt_image(tmp_path):
    file = tmp_path / "broken.png"
    file.write_bytes(b"not a png")
    with pytest.raises(SheetError, match="Cannot read"):
        Sheet.load(file)


def test_guess_background_finds_solid_corners(green_screen_sheet):
    assert green_screen_sheet.guess_background() == (0, 177, 64)


def test_guess_background_is_none_for_busy_corners(color_sheet):
    assert color_sheet.guess_background() is None


def test_chroma_key_makes_background_transparent(green_screen_sheet):
    keyed = green_screen_sheet.chroma_key()
    assert keyed.has_alpha
    assert keyed.image.getpixel((0, 0))[3] == 0
    assert keyed.image.getpixel((20, 20)) == (200, 30, 30, 255)
    assert not green_screen_sheet.has_alpha  # original untouched


def test_chroma_key_without_detectable_color_raises(color_sheet):
    with pytest.raises(SheetError, match="Cannot detect"):
        color_sheet.chroma_key()


def test_chroma_key_on_real_sample_keeps_subject(assets):
    keyed = Sheet.load(assets / "Idle.jpeg").chroma_key()
    alpha = keyed.image.getchannel("A")
    assert alpha.getpixel((5, 5)) == 0  # screen
    assert alpha.getpixel((224, 400)) == 255  # jacket of the first frame

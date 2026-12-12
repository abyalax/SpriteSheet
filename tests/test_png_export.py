import pytest
from PIL import Image

from spritesheet.core.sprite import Sprite
from spritesheet.shell.errors import ExportError
from spritesheet.exporters.png import export_frames_png, export_sheet_png
from spritesheet.processing.slicer import resolve_grid, slice_sheet


def test_sheet_png_keeps_alpha_and_adds_suffix(tmp_path, green_screen_sheet):
    keyed = green_screen_sheet.chroma_key()
    target = export_sheet_png(keyed, tmp_path / "nested" / "out")
    assert target.name == "out.png"
    with Image.open(target) as image:
        assert image.mode == "RGBA"
        assert image.getpixel((0, 0))[3] == 0


def test_existing_file_needs_force(tmp_path, color_sheet):
    export_sheet_png(color_sheet, tmp_path / "a.png")
    with pytest.raises(ExportError, match="--force"):
        export_sheet_png(color_sheet, tmp_path / "a.png")
    export_sheet_png(color_sheet, tmp_path / "a.png", overwrite=True)


def test_export_frames_names_and_selection(tmp_path, color_sheet):
    sprite = slice_sheet(color_sheet, resolve_grid(color_sheet.size, rows=2, cols=4), name="hero")
    written = export_frames_png(sprite, tmp_path, indices=[0, 7])
    assert [p.name for p in written] == ["hero_000.png", "hero_007.png"]
    assert not (tmp_path / "hero_001.png").exists()


def test_export_frames_pattern_must_be_unique(tmp_path, color_sheet):
    sprite = slice_sheet(color_sheet, resolve_grid(color_sheet.size, rows=2, cols=4))
    with pytest.raises(ExportError, match="same file name"):
        export_frames_png(sprite, tmp_path, pattern="frame.png")
    with pytest.raises(ExportError, match="Invalid pattern"):
        export_frames_png(sprite, tmp_path, pattern="{oops}.png")


def test_export_frames_does_not_partially_write_on_clash(tmp_path, color_sheet):
    sprite = slice_sheet(color_sheet, resolve_grid(color_sheet.size, rows=1, cols=2), name="s")
    (tmp_path / "s_001.png").write_bytes(b"x")
    with pytest.raises(ExportError):
        export_frames_png(sprite, tmp_path)
    assert not (tmp_path / "s_000.png").exists()


def test_empty_sprite_raises(tmp_path):
    with pytest.raises(ExportError):
        export_frames_png(Sprite("none"), tmp_path)

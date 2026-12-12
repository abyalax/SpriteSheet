import json

import pytest
from PIL import Image

from spritesheet.core.frame import Frame
from spritesheet.core.sheet import Sheet
from spritesheet.core.sprite import Sprite
from spritesheet.shell.errors import ExportError
from spritesheet.exporters.metadata import export_metadata_json


def _sprite() -> Sprite:
    frames = [
        Frame(Image.new("RGBA", (4, 4)), box=(0, 0, 4, 4), label="a"),
        Frame(Image.new("RGBA", (6, 4)), box=(4, 0, 10, 4)),
    ]
    return Sprite("hero", frames, source="hero_sheet")


def test_writes_frame_boxes_and_adds_suffix(tmp_path):
    target = export_metadata_json(_sprite(), tmp_path / "nested" / "out")
    assert target.name == "out.json"
    payload = json.loads(target.read_text())
    assert payload["frameCount"] == 2
    assert payload["frames"][0] == {"index": 0, "label": "a", "x": 0, "y": 0, "w": 4, "h": 4}
    assert payload["frames"][1] == {"index": 1, "label": None, "x": 4, "y": 0, "w": 6, "h": 4}


def test_frame_without_a_box_uses_its_own_size_at_the_origin(tmp_path):
    sprite = Sprite("loose", [Frame(Image.new("RGBA", (3, 5)))])
    payload = json.loads(export_metadata_json(sprite, tmp_path / "a").read_text())
    assert payload["frames"][0] == {"index": 0, "label": None, "x": 0, "y": 0, "w": 3, "h": 5}


def test_sheet_adds_image_and_size(tmp_path):
    sheet = Sheet(Image.new("RGBA", (64, 32)), "hero_sheet")
    payload = json.loads(export_metadata_json(_sprite(), tmp_path / "a", sheet=sheet).read_text())
    assert payload["image"] == "hero_sheet.png"
    assert payload["size"] == {"w": 64, "h": 32}


def test_image_name_overrides_the_default(tmp_path):
    sheet = Sheet(Image.new("RGBA", (64, 32)), "hero_sheet")
    payload = json.loads(
        export_metadata_json(_sprite(), tmp_path / "a", sheet=sheet, image_name="custom.png").read_text()
    )
    assert payload["image"] == "custom.png"


def test_without_a_sheet_there_is_no_image_or_size_field(tmp_path):
    payload = json.loads(export_metadata_json(_sprite(), tmp_path / "a").read_text())
    assert "image" not in payload
    assert "size" not in payload


def test_indices_choose_and_order_frames(tmp_path):
    payload = json.loads(export_metadata_json(_sprite(), tmp_path / "a", indices=[1]).read_text())
    assert [f["index"] for f in payload["frames"]] == [1]


def test_indent_none_writes_compact_json(tmp_path):
    target = export_metadata_json(_sprite(), tmp_path / "a", indent=None)
    assert "\n" not in target.read_text()


def test_empty_sprite_raises(tmp_path):
    with pytest.raises(ExportError):
        export_metadata_json(Sprite("none"), tmp_path / "a")


def test_existing_file_needs_force(tmp_path):
    export_metadata_json(_sprite(), tmp_path / "a.json")
    with pytest.raises(ExportError, match="--force"):
        export_metadata_json(_sprite(), tmp_path / "a.json")
    export_metadata_json(_sprite(), tmp_path / "a.json", overwrite=True)

from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image

from spritesheet.core.sheet import Sheet

ASSETS = Path(__file__).resolve().parents[1] / "assets"


@pytest.fixture
def assets() -> Path:
    return ASSETS


@pytest.fixture
def color_sheet() -> Sheet:
    """A 4x2 sheet of 10x10 cells, each filled with a distinct opaque colour."""
    image = Image.new("RGBA", (40, 20))
    for index in range(8):
        row, col = divmod(index, 4)
        image.paste(
            (index * 30, 255 - index * 30, 100, 255), (col * 10, row * 10, col * 10 + 10, row * 10 + 10)
        )
    return Sheet(image, "colors")


@pytest.fixture
def green_screen_sheet() -> Sheet:
    """A red square on a chroma-green background, no alpha channel."""
    image = Image.new("RGB", (40, 40), (0, 177, 64))
    image.paste((200, 30, 30), (10, 10, 30, 30))
    return Sheet(image, "screen")

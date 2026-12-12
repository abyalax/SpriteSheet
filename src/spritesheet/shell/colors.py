"""Small helpers for parsing colors typed on the command line."""

from __future__ import annotations

from PIL import ImageColor

from spritesheet.shell.errors import SpriteSheetError

type RGB = tuple[int, int, int]
type RGBA = tuple[int, int, int, int]

#: Broadcast chroma-key green (#00B140), the colour the sample sheets were generated on.
CHROMA_GREEN: RGB = (0, 177, 64)
#: Broadcast chroma-key blue (#0047BB).
CHROMA_BLUE: RGB = (0, 71, 187)

_ALIASES: dict[str, RGB] = {
    "green": CHROMA_GREEN,
    "chroma-green": CHROMA_GREEN,
    "greenscreen": CHROMA_GREEN,
    "blue": CHROMA_BLUE,
    "chroma-blue": CHROMA_BLUE,
    "bluescreen": CHROMA_BLUE,
}


def parse_color(text: str) -> RGB:
    """Parse ``#rrggbb``, ``r,g,b`` or a colour name into an RGB triple.

    ``green`` and ``blue`` mean the broadcast chroma-key colours, not the pure CSS ones.
    """
    value = text.strip().lower()
    if value in _ALIASES:
        return _ALIASES[value]
    if "," in value:
        try:
            parts = tuple(int(part) for part in value.split(","))
        except ValueError as error:
            raise SpriteSheetError(f"Invalid color '{text}': expected r,g,b numbers.") from error
        if len(parts) != 3 or any(not 0 <= part <= 255 for part in parts):
            raise SpriteSheetError(f"Invalid color '{text}': expected three values from 0 to 255.")
        return parts  # type: ignore[return-value]
    try:
        red, green, blue = ImageColor.getrgb(value)[:3]
    except ValueError as error:
        raise SpriteSheetError(f"Unknown color '{text}'. Use a name, #rrggbb or r,g,b.") from error
    return red, green, blue


def to_hex(color: RGB) -> str:
    """Format an RGB triple as ``#rrggbb``."""
    return "#{:02x}{:02x}{:02x}".format(*color)

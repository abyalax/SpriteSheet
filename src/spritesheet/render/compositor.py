"""Alpha-blend RGBA frames onto a preview backdrop.

A frame's alpha channel means nothing until something is drawn behind it, so the
preview window always composites onto one of: a checkerboard (the usual stand-in
for "transparent" in image editors), or a solid colour such as chroma green.
"""

from __future__ import annotations

from PIL import Image

from spritesheet.shell.colors import RGB

DEFAULT_CHECKER_SIZE = 8
#: Neutral grey checker, close to what most image editors use.
CHECKER_LIGHT: RGB = (205, 205, 205)
CHECKER_DARK: RGB = (155, 155, 155)


def checkerboard(
    size: tuple[int, int],
    *,
    cell: int = DEFAULT_CHECKER_SIZE,
    light: RGB = CHECKER_LIGHT,
    dark: RGB = CHECKER_DARK,
) -> Image.Image:
    """Build a two-tone checker pattern of the given pixel size.

    Args:
        size: Width and height of the pattern in pixels.
        cell: Side length of one square in pixels.
        light: Colour of the even squares.
        dark: Colour of the odd squares.
    """
    width, height = size
    if cell < 1:
        raise ValueError("cell must be at least 1.")
    tile = Image.new("RGB", (cell * 2, cell * 2), light)
    square = Image.new("RGB", (cell, cell), dark)
    tile.paste(square, (cell, 0))
    tile.paste(square, (0, cell))
    board = Image.new("RGB", (width + cell * 2, height + cell * 2))
    for y in range(0, board.height, cell * 2):
        for x in range(0, board.width, cell * 2):
            board.paste(tile, (x, y))
    return board.crop((0, 0, width, height)).convert("RGBA")


def composite(
    image: Image.Image,
    *,
    background: RGB | None = None,
    checker_cell: int = DEFAULT_CHECKER_SIZE,
) -> Image.Image:
    """Alpha-blend ``image`` onto a backdrop and return a flattened RGBA image.

    Args:
        image: The frame to draw; converted to RGBA first if needed.
        background: A solid colour (for example chroma green), or ``None`` for
            a checkerboard, the usual way to show "this is transparent".
        checker_cell: Square size used when ``background`` is ``None``.
    """
    rgba = image if image.mode == "RGBA" else image.convert("RGBA")
    backdrop = (
        checkerboard(rgba.size, cell=checker_cell)
        if background is None
        else Image.new("RGBA", rgba.size, (*background, 255))
    )
    return Image.alpha_composite(backdrop, rgba)

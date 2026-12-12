"""Animated GIF export.

GIF only supports on/off transparency, not a full alpha channel, so every pixel is
thresholded: alpha 128 or higher stays opaque (blended onto ``matte`` first, in case
it is only partially see-through), anything below becomes fully transparent.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

from PIL import Image

from spritesheet.shell.colors import RGB
from spritesheet.core.sprite import Sprite
from spritesheet.shell.errors import ExportError

#: Alpha values at or above this stay opaque; below it, the pixel is fully see-through.
ALPHA_THRESHOLD = 128
#: Palette index reserved for transparency; frames are quantised to one colour fewer to free it.
_TRANSPARENT_INDEX = 255
_MIN_DELAY_MS = 20


def export_sprite_gif(
    sprite: Sprite,
    path: str | Path,
    *,
    fps: float = 12.0,
    loop: int = 0,
    matte: RGB = (0, 0, 0),
    indices: Iterable[int] | None = None,
    overwrite: bool = False,
) -> Path:
    """Write the chosen frames as one looping, animated GIF and return the final path.

    Args:
        sprite: Sprite whose frames become the animation, in order.
        path: Output file. A ``.gif`` suffix is added when missing.
        fps: Playback speed. GIF timing only has 10ms resolution and most viewers
            ignore anything under 20ms, so the delay is rounded to the nearest 10ms
            and never set lower than that floor.
        loop: Times to repeat the animation; 0 (the default) means forever.
        matte: Colour blended behind translucent pixels before alpha is thresholded.
        indices: Frames to include, in the order given. Defaults to every frame.
        overwrite: Overwrite an existing file.
    """
    if fps <= 0:
        raise ExportError("fps must be greater than 0.")
    chosen = list(range(len(sprite))) if indices is None else list(indices)
    if not chosen:
        raise ExportError(f"Sprite '{sprite.name}' has no frames to export.")
    for index in chosen:
        sprite.check_index(index)

    target = _prepare(path, overwrite)
    delay_ms = max(_MIN_DELAY_MS, round(1000 / fps / 10) * 10)
    pages = [_gif_frame(sprite.frames[index].image, matte) for index in chosen]
    try:
        pages[0].save(
            target,
            format="GIF",
            save_all=True,
            append_images=pages[1:],
            duration=delay_ms,
            loop=loop,
            disposal=2,
            transparency=_TRANSPARENT_INDEX,
        )
    except OSError as error:
        raise ExportError(f"Cannot write '{target}': {error}") from error
    return target


def _gif_frame(image: Image.Image, matte: RGB) -> Image.Image:
    """Flatten one RGBA frame onto ``matte`` and reserve one palette index for transparency."""
    rgba = image if image.mode == "RGBA" else image.convert("RGBA")
    alpha = rgba.getchannel("A")
    transparent_mask = alpha.point(lambda value: 255 if value < ALPHA_THRESHOLD else 0)
    flattened = Image.new("RGB", rgba.size, matte)
    flattened.paste(rgba, mask=alpha)
    # One fewer colour than the full palette, which leaves _TRANSPARENT_INDEX unused.
    palette_image = flattened.convert("P", palette=Image.ADAPTIVE, colors=_TRANSPARENT_INDEX)
    palette_image.paste(_TRANSPARENT_INDEX, mask=transparent_mask)
    return palette_image


def _prepare(path: str | Path, overwrite: bool) -> Path:
    target = Path(path).expanduser()
    if target.suffix.lower() != ".gif":
        target = target.with_name(target.name + ".gif")
    if target.exists() and not overwrite:
        raise ExportError(f"{target} already exists; use --force to overwrite it.")
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        raise ExportError(f"Cannot create folder '{target.parent}': {error}") from error
    return target

"""Put the content of every frame at the same spot, so a played animation does not jitter.

Frames cut from a sheet rarely hold their art at the same place: the cells may not divide
the sheet evenly, the author may have drawn each pose a little off-centre, or auto-detected
cells hug content of slightly different sizes. A player draws every frame at the same
top-left corner, so every such difference shows up as shaking. :func:`align_sprite`
moves the art of each frame onto one common canvas with a fixed anchor, which removes it.

Only transparency can tell art from background, so frames need an alpha channel
(run ``sheet key`` before slicing a sheet with a solid background colour).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from PIL import Image

from spritesheet.core.frame import Box, Frame
from spritesheet.core.sprite import Sprite
from spritesheet.shell.errors import FrameError

type Anchor = Literal["center", "bottom"]
ANCHORS: tuple[Anchor, ...] = ("center", "bottom")

#: Alpha up to this value does not count as art. Skips the faint fringe that colour keying
#: and JPEG noise leave, which would otherwise make the measured edges wobble.
DEFAULT_THRESHOLD = 16


@dataclass(frozen=True)
class Alignment:
    """Result of :func:`align_sprite`.

    ``drift_before`` and ``drift_after`` are how far (in pixels, x then y) the centre of the
    art moves from frame to frame: the number a viewer perceives as shaking.
    """

    sprite: Sprite
    size: tuple[int, int]
    drift_before: tuple[float, float]
    drift_after: tuple[float, float]


def content_box(image: Image.Image, *, threshold: int = DEFAULT_THRESHOLD) -> Box | None:
    """Smallest box holding every pixel with alpha above ``threshold`` (``None`` if there is none)."""
    if not 0 <= threshold <= 254:
        raise FrameError("The alpha threshold must be between 0 and 254.")
    alpha = image.convert("RGBA").getchannel("A")
    if threshold:
        alpha = alpha.point([0] * (threshold + 1) + [255] * (255 - threshold))
    return alpha.getbbox()


def content_drift(sprite: Sprite, *, threshold: int = DEFAULT_THRESHOLD) -> tuple[float, float]:
    """How far the centre of the art moves between frames, as ``(x, y)`` in pixels.

    Positions are measured inside each frame from its top-left corner, which is where a
    player anchors it. Frames with nothing in them are ignored.
    """
    centres = []
    for frame in sprite:
        box = content_box(frame.image, threshold=threshold)
        if box is not None:
            centres.append(((box[0] + box[2]) / 2, (box[1] + box[3]) / 2))
    if not centres:
        return 0.0, 0.0
    xs, ys = zip(*centres, strict=True)
    return max(xs) - min(xs), max(ys) - min(ys)


def align_sprite(
    sprite: Sprite,
    *,
    anchor: Anchor = "center",
    padding: int = 0,
    threshold: int = DEFAULT_THRESHOLD,
) -> Alignment:
    """Return a sprite whose frames share one size and keep their art at the same anchor.

    The canvas is as large as the biggest art plus ``padding`` on every side. Pixels of a
    frame are moved, never resampled, so the art stays sharp; when a size difference is
    odd the art ends up half a pixel off the exact centre.

    Args:
        sprite: The sprite to align.
        anchor: ``center`` puts the middle of every frame's art in the middle of the canvas.
            ``bottom`` centres it horizontally and lines the bottom edges up, which keeps
            a standing character's feet planted.
        padding: Empty pixels to keep around the art.
        threshold: Alpha up to this value counts as empty.

    Raises:
        FrameError: if the sprite has no frames, no frame has transparency or content,
            or an option is invalid.
    """
    if anchor not in ANCHORS:
        raise FrameError(f"Unknown anchor '{anchor}'. Use one of: {', '.join(ANCHORS)}.")
    if padding < 0:
        raise FrameError("padding must not be negative.")
    if not sprite.frames:
        raise FrameError(f"Sprite '{sprite.name}' has no frames.")
    if all(frame.image.getchannel("A").getextrema()[0] == 255 for frame in sprite):
        raise FrameError(
            "The frames have no transparent pixels, so there is no way to tell the art from the "
            "background. Run 'sheet key' on the sheet first, then slice it again."
        )
    boxes = [content_box(frame.image, threshold=threshold) for frame in sprite]
    found = [box for box in boxes if box is not None]
    if not found:
        raise FrameError("Every frame is empty, so there is nothing to align.")

    art_width = max(box[2] - box[0] for box in found)
    art_height = max(box[3] - box[1] for box in found)
    size = (art_width + 2 * padding, art_height + 2 * padding)

    frames: list[Frame] = []
    for frame, box in zip(sprite, boxes, strict=True):
        canvas = Image.new("RGBA", size, (0, 0, 0, 0))
        if box is not None:
            left, top, right, bottom = box
            x = (size[0] - (right - left)) // 2
            y = (size[1] - (bottom - top)) // 2 if anchor == "center" else size[1] - padding - (bottom - top)
            canvas.paste(frame.image, (x - left, y - top))  # moves pixels; nothing is resampled
        # The pixels no longer match one rectangle of the source sheet, so no box is kept.
        frames.append(Frame(canvas, box=None, label=frame.label))

    aligned = Sprite(sprite.name, frames, sprite.source)
    return Alignment(
        aligned,
        size,
        content_drift(sprite, threshold=threshold),
        content_drift(aligned, threshold=threshold),
    )

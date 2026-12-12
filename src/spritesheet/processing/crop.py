"""Trim the fully transparent border around frames."""

from __future__ import annotations

from spritesheet.core.frame import Frame
from spritesheet.core.sprite import Sprite
from spritesheet.shell.errors import FrameError


def auto_crop_frame(frame: Frame, *, padding: int = 0) -> Frame:
    """Return a frame trimmed to the bounding box of its non-transparent pixels.

    A frame that is already fully transparent is returned unchanged (there is no
    bounding box to trim to). When the source frame has a ``box`` (it was cut from a
    sheet), the returned frame's ``box`` is shifted to describe the same region of
    that sheet, so later metadata and atlas export stay accurate.

    Args:
        frame: Frame to trim.
        padding: Transparent pixels to keep around the trimmed content, on every side.
    """
    if padding < 0:
        raise FrameError("padding must not be negative.")
    bbox = frame.image.getchannel("A").getbbox()
    if bbox is None:
        return frame.copy()

    width, height = frame.size
    left, top, right, bottom = bbox
    left = max(0, left - padding)
    top = max(0, top - padding)
    right = min(width, right + padding)
    bottom = min(height, bottom + padding)

    cropped = frame.image.crop((left, top, right, bottom))
    box = None
    if frame.box is not None:
        source_left, source_top, _, _ = frame.box
        box = (source_left + left, source_top + top, source_left + right, source_top + bottom)
    return Frame(cropped, box=box, label=frame.label)


def auto_crop_sprite(sprite: Sprite, *, padding: int = 0) -> Sprite:
    """Return a new sprite with every frame auto-cropped; see :func:`auto_crop_frame`."""
    return Sprite(sprite.name, [auto_crop_frame(frame, padding=padding) for frame in sprite], sprite.source)

"""A single animation frame."""

from __future__ import annotations

from dataclasses import dataclass, replace

from PIL import Image

#: ``(left, top, right, bottom)`` in pixels, right and bottom exclusive (Pillow convention).
type Box = tuple[int, int, int, int]


@dataclass(frozen=True, eq=False)
class Frame:
    """One image of an animation plus where it was cut from.

    Attributes:
        image: RGBA pixels of the frame.
        box: Region of the source sheet this frame was cut from, if known.
        label: Optional human readable name.
    """

    image: Image.Image
    box: Box | None = None
    label: str | None = None

    def __post_init__(self) -> None:
        if self.image.mode != "RGBA":
            object.__setattr__(self, "image", self.image.convert("RGBA"))

    @property
    def size(self) -> tuple[int, int]:
        """Width and height in pixels."""
        return self.image.size

    @property
    def width(self) -> int:
        return self.image.width

    @property
    def height(self) -> int:
        return self.image.height

    @property
    def is_empty(self) -> bool:
        """True when every pixel is fully transparent."""
        return self.image.getchannel("A").getbbox() is None

    def copy(self) -> Frame:
        """Return a frame with its own pixel buffer."""
        return replace(self, image=self.image.copy())

    def with_image(self, image: Image.Image) -> Frame:
        """Return a frame with different pixels but the same metadata."""
        return replace(self, image=image)

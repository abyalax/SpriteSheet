"""A sprite sheet: the source image that frames are cut from."""

from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
from PIL import Image, UnidentifiedImageError

from spritesheet.shell.colors import RGB
from spritesheet.shell.errors import SheetError

SUPPORTED_EXTENSIONS = frozenset({".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp", ".tga", ".tif", ".tiff"})


@dataclass(eq=False)
class Sheet:
    """An RGBA image together with its name and origin.

    Whatever the file format is, the pixels are always held as RGBA so later
    steps (slicing, merging, exporting) never have to care about the mode.
    """

    image: Image.Image
    name: str
    source: Path | None = None

    def __post_init__(self) -> None:
        if self.image.mode != "RGBA":
            self.image = self.image.convert("RGBA")

    # -- construction -------------------------------------------------------------------------

    @classmethod
    def load(cls, path: str | Path, name: str | None = None) -> Sheet:
        """Read an image file into a sheet."""
        file = Path(path).expanduser()
        if not file.is_file():
            raise SheetError(f"File not found: {file}")
        if file.suffix.lower() not in SUPPORTED_EXTENSIONS:
            allowed = ", ".join(sorted(SUPPORTED_EXTENSIONS))
            raise SheetError(f"Unsupported file type '{file.suffix}'. Supported: {allowed}")
        try:
            with Image.open(file) as opened:
                opened.load()
                image = opened.convert("RGBA")
        except (UnidentifiedImageError, OSError) as error:
            raise SheetError(f"Cannot read image '{file}': {error}") from error
        return cls(image=image, name=name or file.stem, source=file.resolve())

    # -- properties ---------------------------------------------------------------------------

    @property
    def size(self) -> tuple[int, int]:
        return self.image.size

    @property
    def width(self) -> int:
        return self.image.width

    @property
    def height(self) -> int:
        return self.image.height

    @property
    def has_alpha(self) -> bool:
        """True when at least one pixel is not fully opaque."""
        lowest, _ = self.image.getchannel("A").getextrema()
        return lowest < 255

    def guess_background(self, *, patch: int = 6, tolerance: int = 14) -> RGB | None:
        """Return the background colour if the four corners agree on one solid colour.

        Returns ``None`` for sheets that already have transparency or whose corners differ.
        """
        if self.has_alpha:
            return None
        data = np.asarray(self.image.convert("RGB"), dtype=np.int16)
        h, w = data.shape[:2]
        p = max(1, min(patch, h, w))
        corners = np.stack(
            [
                data[:p, :p].reshape(-1, 3).mean(axis=0),
                data[:p, w - p :].reshape(-1, 3).mean(axis=0),
                data[h - p :, :p].reshape(-1, 3).mean(axis=0),
                data[h - p :, w - p :].reshape(-1, 3).mean(axis=0),
            ]
        )
        if (corners.max(axis=0) - corners.min(axis=0)).max() > tolerance:
            return None
        red, green, blue = (round(v) for v in np.median(corners, axis=0))
        return red, green, blue

    # -- transformations ----------------------------------------------------------------------

    def chroma_key(
        self,
        color: RGB | None = None,
        *,
        tolerance: float = 30.0,
        softness: float = 25.0,
        unmix: bool = True,
    ) -> Sheet:
        """Return a copy where pixels close to ``color`` become transparent.

        The distance is measured on the chroma plane (Cb/Cr) only, so shadows and
        highlights of the screen are keyed out as well as its flat colour.

        Args:
            color: Colour to remove. ``None`` detects it from the sheet corners.
            tolerance: Chroma distance that is removed completely (0-180).
            softness: Width of the soft edge above ``tolerance`` that is partly transparent.
            unmix: Remove the screen colour that leaks into semi-transparent edge pixels.
        """
        if color is None:
            color = self.guess_background()
            if color is None:
                raise SheetError(
                    "Cannot detect a solid background colour; pass one explicitly "
                    "(for example --color green or --color #00b140)."
                )
        if tolerance < 0 or softness < 0:
            raise SheetError("tolerance and softness must not be negative.")

        data = np.asarray(self.image, dtype=np.float32)
        rgb, alpha = data[..., :3], data[..., 3]
        key = np.asarray(color, dtype=np.float32)

        distance = np.linalg.norm(_chroma(rgb) - _chroma(key), axis=-1)
        matte = np.clip((distance - tolerance) / max(softness, 1e-6), 0.0, 1.0)

        if unmix:
            edge = ((matte > 0.0) & (matte < 1.0))[..., None]
            m = matte[..., None]
            recovered = (rgb - (1.0 - m) * key) / np.maximum(m, 1e-3)
            rgb = np.where(edge, np.clip(recovered, 0.0, 255.0), rgb)

        result = np.empty_like(data)
        result[..., :3] = rgb
        result[..., 3] = alpha * matte
        image = Image.fromarray(np.rint(result).astype(np.uint8), "RGBA")
        return replace(self, image=image)

    def copy(self) -> Sheet:
        return replace(self, image=self.image.copy())


def _chroma(rgb: np.ndarray) -> np.ndarray:
    """Project RGB values (last axis of 3) onto the Cb/Cr plane of YCbCr."""
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    cb = -0.168736 * r - 0.331264 * g + 0.5 * b
    cr = 0.5 * r - 0.418688 * g - 0.081312 * b
    return np.stack([cb, cr], axis=-1)

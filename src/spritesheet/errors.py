"""Exceptions raised by the spritesheet library.

All of them derive from :class:`SpriteSheetError`, so the CLI can catch one type
and show a friendly message instead of a traceback.
"""

from __future__ import annotations


class SpriteSheetError(Exception):
    """Base class for every error raised on purpose by this package."""


class SheetError(SpriteSheetError):
    """A sprite sheet could not be loaded or transformed."""


class SliceError(SpriteSheetError):
    """The requested grid does not fit the sheet."""


class FrameError(SpriteSheetError):
    """A frame selection or frame operation is invalid."""


class MergeError(SpriteSheetError):
    """Sprites could not be merged into one sheet."""


class ExportError(SpriteSheetError):
    """A file could not be written."""

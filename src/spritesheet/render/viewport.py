"""Zoom and pan bookkeeping for the preview window.

:class:`Viewport` only does the arithmetic that maps content pixels (the frame
being previewed) to screen pixels (the window). It has no dependency on a GUI
toolkit so the math can be unit tested without opening a window.
"""

from __future__ import annotations

from dataclasses import dataclass

from spritesheet.shell.errors import SpriteSheetError


@dataclass
class Viewport:
    """How a piece of content of ``content_size`` is placed inside a view of ``view_size``.

    ``zoom`` scales content pixels to screen pixels; ``offset_x``/``offset_y`` is where
    the content's top-left corner sits on screen, in screen pixels.
    """

    content_size: tuple[int, int]
    view_size: tuple[int, int]
    zoom: float = 1.0
    min_zoom: float = 0.05
    max_zoom: float = 32.0
    offset_x: float = 0.0
    offset_y: float = 0.0

    def __post_init__(self) -> None:
        if self.min_zoom <= 0 or self.max_zoom <= 0 or self.min_zoom > self.max_zoom:
            raise SpriteSheetError("min_zoom and max_zoom must be positive, with min_zoom <= max_zoom.")
        self.zoom = self._clamp(self.zoom)

    def _clamp(self, zoom: float) -> float:
        return max(self.min_zoom, min(self.max_zoom, zoom))

    def fit(self) -> None:
        """Zoom to fit the content inside the view and center it."""
        content_w, content_h = self.content_size
        view_w, view_h = self.view_size
        if content_w <= 0 or content_h <= 0:
            raise SpriteSheetError("content_size must be positive.")
        self.zoom = self._clamp(min(view_w / content_w, view_h / content_h))
        self.center()

    def center(self) -> None:
        """Center the content in the view at the current zoom, without changing it."""
        content_w, content_h = self.content_size
        view_w, view_h = self.view_size
        self.offset_x = (view_w - content_w * self.zoom) / 2
        self.offset_y = (view_h - content_h * self.zoom) / 2

    def zoom_at(self, factor: float, anchor: tuple[float, float]) -> None:
        """Multiply the zoom by ``factor``, keeping the content point under ``anchor`` fixed.

        ``anchor`` is a screen position, for example the mouse cursor during a scroll.
        """
        if factor <= 0:
            raise SpriteSheetError("factor must be greater than 0.")
        anchor_x, anchor_y = anchor
        old_zoom = self.zoom
        new_zoom = self._clamp(old_zoom * factor)
        if new_zoom == old_zoom:
            return
        content_x, content_y = self.to_content(anchor)
        self.zoom = new_zoom
        self.offset_x = anchor_x - content_x * new_zoom
        self.offset_y = anchor_y - content_y * new_zoom

    def pan(self, dx: float, dy: float) -> None:
        """Slide the content by ``dx``, ``dy`` screen pixels."""
        self.offset_x += dx
        self.offset_y += dy

    def to_content(self, screen: tuple[float, float]) -> tuple[float, float]:
        """Convert a screen position to the content pixel underneath it."""
        screen_x, screen_y = screen
        return (screen_x - self.offset_x) / self.zoom, (screen_y - self.offset_y) / self.zoom

    def to_screen(self, content: tuple[float, float]) -> tuple[float, float]:
        """Convert a content pixel to its current screen position."""
        content_x, content_y = content
        return content_x * self.zoom + self.offset_x, content_y * self.zoom + self.offset_y

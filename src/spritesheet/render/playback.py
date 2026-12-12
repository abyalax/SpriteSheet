"""Advance through a sprite's frames at a target rate.

:class:`Playback` only tracks state (which frame is showing, whether it is playing,
how much time is left before the next frame). It draws nothing and knows nothing
about any GUI toolkit, so a host loop - Tk's ``after``, a game loop, or a test - can
drive it with whatever elapsed time it measures.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from spritesheet.core.frame import Frame
from spritesheet.core.sprite import Sprite
from spritesheet.shell.errors import SpriteSheetError


@dataclass
class Playback:
    """Playback head over one sprite's frames.

    Attributes:
        sprite: The frames being played.
        fps: Frames shown per second. Must be greater than 0.
        loop: Start over from frame 0 after the last frame; otherwise playback
            stops and holds on the last frame.
    """

    sprite: Sprite
    fps: float = 12.0
    loop: bool = True
    playing: bool = True
    index: int = 0
    _elapsed: float = field(default=0.0, repr=False, compare=False)

    def __post_init__(self) -> None:
        if not self.sprite.frames:
            raise SpriteSheetError(f"Sprite '{self.sprite.name}' has no frames to play.")
        if self.fps <= 0:
            raise SpriteSheetError("fps must be greater than 0.")
        self.sprite.check_index(self.index)

    @property
    def frame_duration(self) -> float:
        """Seconds each frame is shown for at the current fps."""
        return 1.0 / self.fps

    @property
    def frame(self) -> Frame:
        """The frame currently showing."""
        return self.sprite.frames[self.index]

    @property
    def frame_count(self) -> int:
        return len(self.sprite.frames)

    def set_fps(self, fps: float) -> None:
        """Change the playback speed; takes effect on the next :meth:`advance`."""
        if fps <= 0:
            raise SpriteSheetError("fps must be greater than 0.")
        self.fps = fps

    def toggle(self) -> None:
        """Flip between playing and paused."""
        self.playing = not self.playing

    def seek(self, index: int) -> None:
        """Jump straight to ``index`` and reset the time left on the current frame."""
        self.sprite.check_index(index)
        self.index = index
        self._elapsed = 0.0

    def step(self, forward: bool = True) -> None:
        """Move exactly one frame and pause; for a frame-by-frame scrub control."""
        self.playing = False
        self.index = (self.index + (1 if forward else -1)) % self.frame_count
        self._elapsed = 0.0

    def advance(self, dt: float) -> bool:
        """Move playback forward by ``dt`` seconds of wall-clock time.

        Returns:
            True if the visible frame changed (the caller should redraw).
        """
        if dt < 0:
            raise SpriteSheetError("dt must not be negative.")
        if not self.playing:
            return False
        self._elapsed += dt
        changed = False
        while self._elapsed >= self.frame_duration:
            self._elapsed -= self.frame_duration
            changed = True
            if self.index + 1 < self.frame_count:
                self.index += 1
            elif self.loop:
                self.index = 0
            else:
                self.playing = False
                self._elapsed = 0.0
                break
        return changed

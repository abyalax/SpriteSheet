"""An ordered collection of frames, usually one animation."""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass, field

from spritesheet.core.frame import Frame
from spritesheet.shell.errors import FrameError


@dataclass(eq=False)
class Sprite:
    """A named, ordered list of frames.

    Operations that change the frame list return a new :class:`Sprite`, so callers
    decide whether to keep the original.
    """

    name: str
    frames: list[Frame] = field(default_factory=list)
    source: str | None = None

    def __len__(self) -> int:
        return len(self.frames)

    def __iter__(self) -> Iterator[Frame]:
        return iter(self.frames)

    def __getitem__(self, index: int) -> Frame:
        self.check_index(index)
        return self.frames[index]

    def check_index(self, index: int) -> None:
        """Raise :class:`FrameError` unless ``index`` points at a frame."""
        if not 0 <= index < len(self.frames):
            raise FrameError(
                f"Frame {index} does not exist in '{self.name}' (valid: 0-{len(self.frames) - 1})."
                if self.frames
                else f"Sprite '{self.name}' has no frames."
            )

    def select(self, indices: Iterable[int], *, name: str | None = None) -> Sprite:
        """Return a new sprite holding the chosen frames, in the order given."""
        chosen = list(indices)
        for index in chosen:
            self.check_index(index)
        return Sprite(name or self.name, [self.frames[i] for i in chosen], self.source)

    def without(self, indices: Iterable[int]) -> Sprite:
        """Return a new sprite with the given frames removed."""
        dropped = set(indices)
        for index in dropped:
            self.check_index(index)
        kept = [frame for i, frame in enumerate(self.frames) if i not in dropped]
        return Sprite(self.name, kept, self.source)

    def reordered(self, order: Sequence[int]) -> Sprite:
        """Return a new sprite whose frames follow ``order``, which must be a permutation."""
        if sorted(order) != list(range(len(self.frames))):
            raise FrameError(f"Order must list every frame exactly once (0-{len(self.frames) - 1}).")
        return Sprite(self.name, [self.frames[i] for i in order], self.source)

"""Parsers for argument shapes shared by several commands."""

from __future__ import annotations

from spritesheet.shell.errors import FrameError


def parse_selection(spec: str, count: int) -> list[int]:
    """Turn ``"all"`` or ``"0,2,4-6"`` into a sorted list of unique frame indices.

    Raises:
        FrameError: if the text is malformed or an index is outside ``0..count-1``.
    """
    if count == 0:
        raise FrameError("The sprite has no frames.")
    text = spec.strip().lower()
    if text == "all":
        return list(range(count))
    indices: set[int] = set()
    for part in text.split(","):
        part = part.strip()
        if not part:
            continue
        low_text, dash, high_text = part.partition("-")
        try:
            low = int(low_text)
            high = int(high_text) if dash else low
        except ValueError:
            raise FrameError(f"Cannot read '{part}' in the selection. Use all, 3, 0,2 or 1-4.") from None
        if low > high:
            raise FrameError(f"Range '{part}' is backwards.")
        indices.update(range(low, high + 1))
    if not indices:
        raise FrameError("The selection is empty. Use all, 3, 0,2 or 1-4.")
    bad = sorted(i for i in indices if not 0 <= i < count)
    if bad:
        raise FrameError(f"Frame {bad[0]} does not exist (valid: 0-{count - 1}).")
    return sorted(indices)


def parse_order(spec: str, count: int) -> list[int]:
    """Read a new frame order: ``reverse`` or an explicit list such as ``2,0,1``."""
    text = spec.strip().lower()
    if text == "reverse":
        return list(range(count - 1, -1, -1))
    try:
        order = [int(part) for part in text.split(",") if part.strip()]
    except ValueError:
        raise FrameError(f"Cannot read order '{spec}'. Use reverse or a list like 2,0,1.") from None
    return order

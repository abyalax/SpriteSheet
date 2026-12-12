"""PNG export, always with a full alpha channel."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

from spritesheet.core.sheet import Sheet
from spritesheet.core.sprite import Sprite
from spritesheet.shell.errors import ExportError

DEFAULT_FRAME_PATTERN = "{name}_{index:03d}.png"


def export_sheet_png(sheet: Sheet, path: str | Path, *, overwrite: bool = False) -> Path:
    """Write the sheet as an RGBA PNG and return the final path.

    A ``.png`` suffix is added when ``path`` has none.
    """
    target = _prepare(path, overwrite)
    _save(sheet.image, target)
    return target


def export_frames_png(
    sprite: Sprite,
    directory: str | Path,
    *,
    indices: Iterable[int] | None = None,
    pattern: str = DEFAULT_FRAME_PATTERN,
    overwrite: bool = False,
) -> list[Path]:
    """Write each chosen frame as its own RGBA PNG inside ``directory``.

    ``pattern`` may use ``{name}`` (the sprite name) and ``{index}`` (the frame number,
    for example ``{index:03d}``).
    """
    chosen = list(range(len(sprite))) if indices is None else list(indices)
    if not chosen:
        raise ExportError(f"Sprite '{sprite.name}' has no frames to export.")
    for index in chosen:
        sprite.check_index(index)

    folder = Path(directory).expanduser()
    targets: list[Path] = []
    for index in chosen:
        try:
            filename = pattern.format(name=sprite.name, index=index)
        except (KeyError, IndexError, ValueError) as error:
            raise ExportError(f"Invalid pattern '{pattern}': use {{name}} and {{index}} only.") from error
        targets.append(_prepare(folder / filename, overwrite=True))
    if len(set(targets)) != len(targets):
        raise ExportError("The pattern produces the same file name for several frames; add {index}.")
    if not overwrite:
        clashes = [target for target in targets if target.exists()]
        if clashes:
            raise ExportError(f"{clashes[0]} already exists (and {len(clashes) - 1} more); use --force.")

    for index, target in zip(chosen, targets, strict=True):
        _save(sprite.frames[index].image, target)
    return targets


def _prepare(path: str | Path, overwrite: bool) -> Path:
    target = Path(path).expanduser()
    if target.suffix.lower() != ".png":
        target = target.with_name(target.name + ".png")
    if target.exists() and not overwrite:
        raise ExportError(f"{target} already exists; use --force to overwrite it.")
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        raise ExportError(f"Cannot create folder '{target.parent}': {error}") from error
    return target


def _save(image, target: Path) -> None:
    try:
        image.save(target, format="PNG", optimize=True)
    except OSError as error:
        raise ExportError(f"Cannot write '{target}': {error}") from error

"""State shared by all commands during one run of the shell."""

from __future__ import annotations

from dataclasses import dataclass, field
from difflib import get_close_matches

from spritesheet.core.sheet import Sheet
from spritesheet.core.sprite import Sprite
from spritesheet.shell.errors import SpriteSheetError


@dataclass
class Session:
    """Everything the user has loaded or created so far.

    Sheets and sprites live in separate namespaces. Creating one with a name that is
    already taken replaces it, which makes re-running a command with new options natural.
    """

    sheets: dict[str, Sheet] = field(default_factory=dict)
    sprites: dict[str, Sprite] = field(default_factory=dict)
    active_sheet: str | None = None
    active_sprite: str | None = None

    # -- sheets -------------------------------------------------------------------------------

    def put_sheet(self, sheet: Sheet, *, activate: bool = True) -> bool:
        """Store a sheet under its own name; return True if it replaced another one."""
        replaced = sheet.name in self.sheets
        self.sheets[sheet.name] = sheet
        if activate:
            self.active_sheet = sheet.name
        return replaced

    def get_sheet(self, name: str | None = None) -> Sheet:
        """Return the named sheet, or the active one when ``name`` is omitted."""
        if name is None:
            if self.active_sheet is None:
                raise SpriteSheetError("No sheet loaded yet. Start with: sheet load <file>")
            name = self.active_sheet
        return _lookup(self.sheets, name, "sheet")

    def drop_sheet(self, name: str) -> None:
        _lookup(self.sheets, name, "sheet")
        del self.sheets[name]
        if self.active_sheet == name:
            self.active_sheet = next(iter(self.sheets), None)

    # -- sprites ------------------------------------------------------------------------------

    def put_sprite(self, sprite: Sprite, *, activate: bool = True) -> bool:
        """Store a sprite under its own name; return True if it replaced another one."""
        replaced = sprite.name in self.sprites
        self.sprites[sprite.name] = sprite
        if activate:
            self.active_sprite = sprite.name
        return replaced

    def get_sprite(self, name: str | None = None) -> Sprite:
        """Return the named sprite, or the active one when ``name`` is omitted."""
        if name is None:
            if self.active_sprite is None:
                raise SpriteSheetError("No sprite yet. Cut a sheet first: slice grid --rows R --cols C")
            name = self.active_sprite
        return _lookup(self.sprites, name, "sprite")

    def drop_sprite(self, name: str) -> None:
        _lookup(self.sprites, name, "sprite")
        del self.sprites[name]
        if self.active_sprite == name:
            self.active_sprite = next(iter(self.sprites), None)

    def rename_sprite(self, old: str, new: str) -> None:
        sprite = _lookup(self.sprites, old, "sprite")
        del self.sprites[old]
        sprite.name = new
        self.sprites[new] = sprite
        if self.active_sprite == old:
            self.active_sprite = new


def _lookup[T](items: dict[str, T], name: str, kind: str) -> T:
    try:
        return items[name]
    except KeyError:
        close = get_close_matches(name, items, n=1)
        suggestion = f" Did you mean '{close[0]}'?" if close else ""
        known = f" Available: {', '.join(items)}." if items else f" No {kind}s exist yet."
        raise SpriteSheetError(f"Unknown {kind} '{name}'.{suggestion}{known}") from None

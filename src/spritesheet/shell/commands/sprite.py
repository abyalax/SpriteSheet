"""``sprite``: manage the named frame collections."""

from __future__ import annotations

import argparse

from spritesheet.shell import ui
from spritesheet.shell.registry import Registry, ShellParser
from spritesheet.shell.session import Session


def register(registry: Registry) -> None:
    group = registry.group("sprite", "List, switch, rename and remove sprites")

    @group.add("list", "List sprites")
    def list_sprites(session: Session, args: argparse.Namespace) -> None:
        if not session.sprites:
            ui.info("No sprites yet.")
            ui.hint("slice grid --rows R --cols C")
            return
        rows = [
            ("*" if name == session.active_sprite else " ", name, len(sprite), sprite.source or "-")
            for name, sprite in session.sprites.items()
        ]
        ui.table(("", "name", "frames", "from sheet"), rows)

    @group.add(
        "use",
        "Make a sprite the active one",
        configure=lambda p: p.add_argument("name", completion="sprite", help="Sprite name."),
    )
    def use(session: Session, args: argparse.Namespace) -> None:
        session.get_sprite(args.name)
        session.active_sprite = args.name
        ui.success(f"Active sprite is now '{args.name}'.")

    def configure_rename(p: ShellParser) -> None:
        p.add_argument("old", completion="sprite", help="Current name.")
        p.add_argument("new", help="New name.")

    @group.add("rename", "Rename a sprite", configure=configure_rename)
    def rename(session: Session, args: argparse.Namespace) -> None:
        session.get_sprite(args.old)
        session.rename_sprite(args.old, args.new)
        ui.success(f"Renamed '{args.old}' to '{args.new}'.")

    @group.add(
        "drop",
        "Remove a sprite from the session",
        configure=lambda p: p.add_argument("name", completion="sprite", help="Sprite name."),
    )
    def drop(session: Session, args: argparse.Namespace) -> None:
        session.drop_sprite(args.name)
        ui.success(f"Removed '{args.name}'.")

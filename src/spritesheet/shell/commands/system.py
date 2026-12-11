"""Shell housekeeping commands: help, status, clear, exit."""

from __future__ import annotations

import argparse
import os

from spritesheet.shell import ui
from spritesheet.shell.registry import CommandError, ExitShell, Registry, ShellParser, split_line
from spritesheet.shell.session import Session


def register(registry: Registry) -> None:
    @registry.add(
        "help",
        "Show commands, or details for one: help slice grid",
        configure=lambda p: p.add_argument("topic", nargs="*", help="Command words, e.g. 'slice grid'."),
    )
    def help_command(session: Session, args: argparse.Namespace) -> None:
        words = split_line(" ".join(args.topic))
        node, rest = registry.resolve(words)
        if rest:
            raise CommandError(f"No help for '{' '.join(args.topic)}'.")
        if node.handler is None or node.is_group:
            registry.show_group(node)
            if not node.name:
                ui.info("\nQuick start:")
                ui.info("  sheet load assets/Idle.jpeg      load an image")
                ui.info("  sheet key                        remove a green screen background")
                ui.info("  slice grid --rows 1 --cols 6     cut it into frames")
                ui.info("  export png out/idle.png          save with transparency")
                ui.info("\nTip: add -h to any command for its options, e.g. slice grid -h")
            return
        parser: ShellParser = node.build_parser()
        parser.print_help()

    @registry.add("status", "Show loaded sheets and sprites")
    def status(session: Session, args: argparse.Namespace) -> None:
        if not session.sheets and not session.sprites:
            ui.info("Nothing loaded yet.")
            ui.hint("sheet load <image>")
            return
        ui.heading("Sheets")
        rows = [
            (
                "*" if name == session.active_sheet else " ",
                name,
                f"{sheet.width}x{sheet.height}",
                "yes" if sheet.has_alpha else "no",
            )
            for name, sheet in session.sheets.items()
        ]
        ui.table(("", "name", "size", "alpha"), rows or [("", "-", "", "")])
        ui.heading("\nSprites")
        rows = [
            ("*" if name == session.active_sprite else " ", name, len(sprite), sprite.source or "-")
            for name, sprite in session.sprites.items()
        ]
        ui.table(("", "name", "frames", "from"), rows or [("", "-", "", "")])

    @registry.add("clear", "Clear the screen", aliases=("cls",))
    def clear(session: Session, args: argparse.Namespace) -> None:
        os.system("cls" if os.name == "nt" else "clear")

    @registry.add("exit", "Leave the shell", aliases=("quit", "q"))
    def exit_shell(session: Session, args: argparse.Namespace) -> None:
        raise ExitShell

"""Command-line entry point.

Running ``spritesheet`` with no arguments opens the interactive shell, where every
operation is a ``main-command sub-command`` pair (for example ``slice grid``).
For automation the same commands can be run non-interactively with ``-c`` or ``--script``.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Iterable, Sequence
from pathlib import Path

from spritesheet import __version__
from spritesheet.shell import ui
from spritesheet.shell.commands import build_registry
from spritesheet.shell.registry import ExitShell, Registry
from spritesheet.shell.repl import run_shell
from spritesheet.shell.session import Session


def build_parser() -> argparse.ArgumentParser:
    """Build the parser for the launcher itself (not for shell commands)."""
    parser = argparse.ArgumentParser(
        prog="spritesheet",
        description="Interactive tool for slicing, merging and exporting sprite sheets.",
        epilog="With no options the interactive shell starts. Type 'help' inside it.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument(
        "-c",
        "--command",
        action="append",
        default=[],
        metavar="CMD",
        help="Run a shell command and exit. Repeat the option to run several in order.",
    )
    parser.add_argument(
        "--script",
        type=Path,
        metavar="FILE",
        help="Run the commands in FILE (one per line, '#' starts a comment) and exit.",
    )
    return parser


def run_batch(registry: Registry, session: Session, lines: Iterable[str]) -> int:
    """Run commands one after another, stopping at the first failure."""
    for line in lines:
        text = line.strip()
        if not text or text.startswith("#"):
            continue
        print(f"{ui.style('>', 'dim')} {text}")
        try:
            ok = registry.run(session, text)
        except ExitShell:
            return 0
        if not ok:
            return 1
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Start the shell, or run the commands given with ``-c`` / ``--script``."""
    args = build_parser().parse_args(argv)
    registry = build_registry()
    session = Session()

    if args.script or args.command:
        lines: list[str] = []
        if args.script:
            try:
                lines.extend(args.script.read_text(encoding="utf-8").splitlines())
            except OSError as error:
                ui.error(f"Cannot read script '{args.script}': {error}")
                return 2
        lines.extend(args.command)
        return run_batch(registry, session, lines)

    return run_shell(registry, session)


if __name__ == "__main__":
    sys.exit(main())

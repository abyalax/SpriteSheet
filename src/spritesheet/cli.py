"""Command-line entry points for the LSTM Autoencoder research project."""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from pathlib import Path

from spritesheet.config import Config


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line argument parser."""
    parser = argparse.ArgumentParser(
        prog="spritesheet",
        description="Tools for some project",
    )
    subparsers = parser.add_subparsers(  # noqa: F841
        dest="command",
        required=True,
    )
    return parser


def _add_some_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--project-root",
        type=Path,
        default=Path.cwd(),
        help="Project root containing data/raw/.",
    )


def _run_something(
    project_root: Path, dataset: str, nrows: int | None
) -> int:
    """Execute dataset exploration."""
    config = Config(
        project_root=project_root,
        dataset_name=dataset,
        row_limit=nrows,
    )
    explorers = {
        "financial_fraud_detection": "ClassSomeAction",
    }
    explorer = explorers.get(dataset.lower())
    if explorer is None:
        return 0
    explorer(config=config).run()
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Execute the selected CLI command."""
    parser = build_parser()
    arguments = parser.parse_args(argv)

    project_root = arguments.project_root.resolve()

    commands = {
        "some-action": lambda: _run_something(
            project_root, arguments.dataset, arguments.nrows
        ),
    }

    try:
        handler = commands.get(arguments.command)

        if handler is None:
            parser.error(f"Unknown command: {arguments.command}")

        return handler()

    except (OSError, ValueError) as error:
        parser.error(str(error))

    return 2

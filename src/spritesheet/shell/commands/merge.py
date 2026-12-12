"""``merge``: combine sprites into one new sheet."""

from __future__ import annotations

import argparse

from spritesheet.shell.colors import parse_color
from spritesheet.processing.merger import ALIGNMENTS, merge_sprites
from spritesheet.shell import ui
from spritesheet.shell.registry import Registry, ShellParser
from spritesheet.shell.session import Session


def register(registry: Registry) -> None:
    group = registry.group("merge", "Combine sprites into a single sheet")

    def configure_sprites(p: ShellParser) -> None:
        p.add_argument("sprites", nargs="+", completion="sprite", help="Sprites to merge, in order.")
        p.add_argument("--name", default="merged", help="Name of the new sheet and sprite. Default: merged.")
        p.add_argument(
            "--columns",
            type=int,
            help="Cells per row. Default: square-ish, or the longest sprite with --row-per-sprite.",
        )
        p.add_argument(
            "--padding", type=int, default=0, help="Pixels between cells and around the border. Default 0."
        )
        p.add_argument(
            "--align",
            choices=ALIGNMENTS,
            default="center",
            help="Where a small frame sits in its cell. Default: center.",
        )
        p.add_argument(
            "--background",
            default="transparent",
            help="Sheet fill: transparent, a colour name, #rrggbb or r,g,b.",
        )
        p.add_argument("--row-per-sprite", action="store_true", help="Start each sprite on a fresh row.")

    @group.add("sprites", "Pack the frames of several sprites onto one sheet", configure=configure_sprites)
    def sprites(session: Session, args: argparse.Namespace) -> None:
        chosen = [session.get_sprite(name) for name in args.sprites]
        background = (
            (0, 0, 0, 0) if args.background.lower() == "transparent" else (*parse_color(args.background), 255)
        )
        result = merge_sprites(
            chosen,
            name=args.name,
            columns=args.columns,
            padding=args.padding,
            align=args.align,
            background=background,
            row_per_sprite=args.row_per_sprite,
        )
        replaced_sheet = session.put_sheet(result.sheet)
        session.put_sprite(result.sprite)
        suffix = " (replaced the existing sheet)" if replaced_sheet else ""
        ui.success(
            f"Merged {len(chosen)} sprite(s) into '{args.name}': {len(result.sprite)} frames on a "
            f"{result.sheet.width}x{result.sheet.height}px sheet{suffix}"
        )
        ui.hint(f"export png {args.name}.png")

"""``atlas``: tightly pack sprites onto one texture atlas sheet."""

from __future__ import annotations

import argparse

from spritesheet.shell.colors import parse_color
from spritesheet.processing.atlas import pack_atlas
from spritesheet.shell import ui
from spritesheet.shell.registry import Registry, ShellParser
from spritesheet.shell.session import Session


def register(registry: Registry) -> None:
    group = registry.group("atlas", "Tightly pack sprites onto a texture atlas sheet")

    def configure_pack(p: ShellParser) -> None:
        p.add_argument("sprites", nargs="+", completion="sprite", help="Sprites to pack.")
        p.add_argument("--name", default="atlas", help="Name of the new sheet and sprite. Default: atlas.")
        p.add_argument("--padding", type=int, default=1, help="Pixels kept between frames. Default 1.")
        p.add_argument(
            "--max-width", type=int, help="Sheet width to pack into. Default: a square-ish estimate."
        )
        p.add_argument("--trim", action="store_true", help="Auto-crop each frame's transparent border first.")
        p.add_argument(
            "--background",
            default="transparent",
            help="Sheet fill: transparent, a colour name, #rrggbb or r,g,b.",
        )

    @group.add(
        "pack", "Pack frames onto one sheet with a tight (non-uniform) layout", configure=configure_pack
    )
    def pack(session: Session, args: argparse.Namespace) -> None:
        chosen = [session.get_sprite(name) for name in args.sprites]
        background = (
            (0, 0, 0, 0) if args.background.lower() == "transparent" else (*parse_color(args.background), 255)
        )
        result = pack_atlas(
            chosen,
            name=args.name,
            padding=args.padding,
            max_width=args.max_width,
            trim=args.trim,
            background=background,
        )
        replaced_sheet = session.put_sheet(result.sheet)
        session.put_sprite(result.sprite)
        suffix = " (replaced the existing sheet)" if replaced_sheet else ""
        ui.success(
            f"Packed {len(chosen)} sprite(s) into '{args.name}': {len(result.sprite)} frames on a "
            f"{result.sheet.width}x{result.sheet.height}px atlas{suffix}"
        )
        ui.hint(f"export atlas {args.name}")

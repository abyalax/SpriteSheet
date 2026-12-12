"""``sheet``: import, inspect and prepare sprite sheets."""

from __future__ import annotations

import argparse

from spritesheet.shell.colors import parse_color, to_hex
from spritesheet.core.sheet import Sheet
from spritesheet.shell import ui
from spritesheet.shell.registry import Registry, ShellParser
from spritesheet.shell.session import Session


def register(registry: Registry) -> None:
    sheet = registry.group("sheet", "Load, inspect and clean up sprite sheets")

    # -- load ---------------------------------------------------------------------------------

    def configure_load(p: ShellParser) -> None:
        p.add_argument("path", completion="path", help="Image file (png, jpg, gif, webp, bmp, ...).")
        p.add_argument("--name", help="Name to use in the shell. Defaults to the file name.")

    @sheet.add("load", "Import an image as the active sheet", configure=configure_load)
    def load(session: Session, args: argparse.Namespace) -> None:
        loaded = Sheet.load(args.path, name=args.name)
        replaced = session.put_sheet(loaded)
        suffix = " (replaced the sheet with that name)" if replaced else ""
        ui.success(
            f"Loaded '{loaded.name}': {loaded.width}x{loaded.height}px, "
            f"{'with' if loaded.has_alpha else 'no'} transparency{suffix}"
        )
        background = loaded.guess_background()
        if background is not None:
            ui.info(f"The corners share one solid colour ({to_hex(background)}), probably a background.")
            ui.hint("sheet key", "slice grid --rows R --cols C")
        else:
            ui.hint("slice grid --rows R --cols C")

    # -- info / list / use / drop -------------------------------------------------------------

    def configure_name(p: ShellParser) -> None:
        p.add_argument(
            "name", nargs="?", completion="sheet", help="Sheet name. Defaults to the active sheet."
        )

    @sheet.add("info", "Show size, origin and transparency of a sheet", configure=configure_name)
    def info(session: Session, args: argparse.Namespace) -> None:
        current = session.get_sheet(args.name)
        background = current.guess_background()
        ui.table(
            ("property", "value"),
            [
                ("name", current.name),
                ("source", current.source or "-"),
                ("size", f"{current.width}x{current.height}px"),
                ("transparency", "yes" if current.has_alpha else "no"),
                ("solid background", to_hex(background) if background else "-"),
            ],
        )

    @sheet.add("list", "List loaded sheets")
    def list_sheets(session: Session, args: argparse.Namespace) -> None:
        if not session.sheets:
            ui.info("No sheets loaded.")
            ui.hint("sheet load <image>")
            return
        rows = [
            ("*" if name == session.active_sheet else " ", name, f"{s.width}x{s.height}")
            for name, s in session.sheets.items()
        ]
        ui.table(("", "name", "size"), rows)

    @sheet.add(
        "use",
        "Make another loaded sheet the active one",
        configure=lambda p: p.add_argument("name", completion="sheet", help="Sheet name."),
    )
    def use(session: Session, args: argparse.Namespace) -> None:
        session.get_sheet(args.name)
        session.active_sheet = args.name
        ui.success(f"Active sheet is now '{args.name}'.")

    @sheet.add(
        "drop",
        "Unload a sheet",
        configure=lambda p: p.add_argument("name", completion="sheet", help="Sheet name."),
    )
    def drop(session: Session, args: argparse.Namespace) -> None:
        session.drop_sheet(args.name)
        ui.success(f"Unloaded '{args.name}'.")

    # -- key ----------------------------------------------------------------------------------

    def configure_key(p: ShellParser) -> None:
        p.add_argument(
            "--color",
            default="auto",
            help="Colour to remove: auto, green, blue, #rrggbb or r,g,b. Default: auto (corners).",
        )
        p.add_argument(
            "--tolerance", type=float, default=30.0, help="Chroma distance removed completely. Default 30."
        )
        p.add_argument("--softness", type=float, default=25.0, help="Width of the soft edge. Default 25.")
        p.add_argument(
            "--no-unmix", action="store_true", help="Keep screen colour that bleeds into edge pixels."
        )
        p.add_argument("--sheet", completion="sheet", help="Sheet to key. Defaults to the active sheet.")
        p.add_argument("--name", help="Store the result under a new name instead of replacing the sheet.")

    @sheet.add("key", "Turn a solid (green screen) background transparent", configure=configure_key)
    def key(session: Session, args: argparse.Namespace) -> None:
        source = session.get_sheet(args.sheet)
        color = None if args.color == "auto" else parse_color(args.color)
        used = color or source.guess_background()
        keyed = source.chroma_key(
            color, tolerance=args.tolerance, softness=args.softness, unmix=not args.no_unmix
        )
        keyed.name = args.name or source.name
        session.put_sheet(keyed)
        ui.success(f"Keyed out {to_hex(used) if used else 'the background'} from '{keyed.name}'.")
        stale = [s.name for s in session.sprites.values() if s.source == keyed.name]
        if stale:
            ui.warn(f"Sprites cut earlier are unchanged: {', '.join(stale)}. Slice again to update.")
        ui.hint("slice grid --rows R --cols C", "export png <file>")

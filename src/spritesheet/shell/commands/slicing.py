"""``slice``: cut the active sheet into frames."""

from __future__ import annotations

import argparse

from spritesheet.shell.colors import parse_color
from spritesheet.processing.slicer import detect_grid, resolve_grid, slice_detected, slice_sheet
from spritesheet.shell import ui
from spritesheet.shell.registry import Registry, ShellParser
from spritesheet.shell.session import Session


def register(registry: Registry) -> None:
    group = registry.group("slice", "Cut a sheet into frames")

    def configure_grid(p: ShellParser) -> None:
        p.add_argument("--rows", type=int, help="Number of rows.")
        p.add_argument("--cols", type=int, help="Number of columns.")
        p.add_argument("--cell-w", type=int, dest="cell_w", help="Cell width in px (instead of --cols).")
        p.add_argument("--cell-h", type=int, dest="cell_h", help="Cell height in px (instead of --rows).")
        p.add_argument("--margin", type=int, default=0, help="Border around the grid in px. Default 0.")
        p.add_argument("--spacing", type=int, default=0, help="Gap between cells in px. Default 0.")
        p.add_argument("--skip-empty", action="store_true", help="Drop cells that are fully transparent.")
        p.add_argument("--sheet", completion="sheet", help="Sheet to cut. Defaults to the active sheet.")
        p.add_argument("--name", help="Name for the new sprite. Defaults to the sheet name.")

    @group.add("grid", "Cut the active sheet along a regular grid", configure=configure_grid)
    def grid(session: Session, args: argparse.Namespace) -> None:
        sheet = session.get_sheet(args.sheet)
        spec = resolve_grid(
            sheet.size,
            rows=args.rows,
            cols=args.cols,
            cell_width=args.cell_w,
            cell_height=args.cell_h,
            margin=args.margin,
            spacing=args.spacing,
        )
        sprite = slice_sheet(sheet, spec, name=args.name, skip_empty=args.skip_empty)
        replaced = session.put_sprite(sprite)
        suffix = " (replaced the sprite with that name)" if replaced else ""
        ui.success(
            f"Cut '{sheet.name}' into {len(sprite)} frames "
            f"({spec.rows}x{spec.cols} grid, {spec.cell_width}x{spec.cell_height}px each){suffix}"
        )
        if not sheet.has_alpha and sheet.guess_background() is not None:
            ui.warn("The sheet has a solid background. Exported frames will not be transparent yet.")
            ui.hint("sheet key", "frame list", "export frames <folder>")
        else:
            ui.hint("frame list", "export frames <folder>")

    def configure_auto(p: ShellParser) -> None:
        p.add_argument(
            "--color",
            default="auto",
            help="Gutter colour: auto, green, blue, #rrggbb or r,g,b. Default: auto (corners, or alpha).",
        )
        p.add_argument(
            "--tolerance",
            type=int,
            default=20,
            help="Largest per-channel difference still 'empty'. Default 20.",
        )
        p.add_argument("--skip-empty", action="store_true", help="Drop cells that are fully transparent.")
        p.add_argument("--sheet", completion="sheet", help="Sheet to cut. Defaults to the active sheet.")
        p.add_argument("--name", help="Name for the new sprite. Defaults to the sheet name.")

    @group.add(
        "auto", "Detect a grid from gutters (empty rows/columns) and cut along it", configure=configure_auto
    )
    def auto(session: Session, args: argparse.Namespace) -> None:
        sheet = session.get_sheet(args.sheet)
        color = None if args.color == "auto" else parse_color(args.color)
        detected = detect_grid(sheet, background=color, tolerance=args.tolerance)
        sprite = slice_detected(sheet, detected, name=args.name, skip_empty=args.skip_empty)
        replaced = session.put_sprite(sprite)
        suffix = " (replaced the sprite with that name)" if replaced else ""
        ui.success(
            f"Detected a {detected.rows}x{detected.cols} grid in '{sheet.name}' and cut "
            f"{len(sprite)} frame(s){suffix}"
        )
        ui.hint("frame list", "export frames <folder>")

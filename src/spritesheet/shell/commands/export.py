"""``export``: write sheets and frames to disk."""

from __future__ import annotations

import argparse

from spritesheet.exporters.png import DEFAULT_FRAME_PATTERN, export_frames_png, export_sheet_png
from spritesheet.shell import ui
from spritesheet.shell.args import parse_selection
from spritesheet.shell.registry import Registry, ShellParser
from spritesheet.shell.session import Session


def register(registry: Registry) -> None:
    group = registry.group("export", "Save sheets and frames to files")

    def configure_png(p: ShellParser) -> None:
        p.add_argument("path", completion="path", help="Output file. '.png' is added if missing.")
        p.add_argument("--sheet", completion="sheet", help="Sheet to save. Defaults to the active sheet.")
        p.add_argument("--force", action="store_true", help="Overwrite an existing file.")

    @group.add("png", "Save a sheet as a PNG with alpha channel", configure=configure_png)
    def png(session: Session, args: argparse.Namespace) -> None:
        sheet = session.get_sheet(args.sheet)
        target = export_sheet_png(sheet, args.path, overwrite=args.force)
        ui.success(f"Wrote {target} ({sheet.width}x{sheet.height}px)")
        if not sheet.has_alpha and sheet.guess_background() is not None:
            ui.warn("This PNG has no transparent pixels; the solid background is still there.")
            ui.hint("sheet key")

    def configure_frames(p: ShellParser) -> None:
        p.add_argument("directory", completion="dir", help="Folder to write into (created if missing).")
        p.add_argument(
            "--sprite", completion="sprite", help="Sprite to export. Defaults to the active sprite."
        )
        p.add_argument("--select", default="all", help="Frames to write: all, 3, 0,2 or 1-4. Default: all.")
        p.add_argument(
            "--pattern",
            default=DEFAULT_FRAME_PATTERN,
            help="File name pattern. Default: {name}_{index:03d}.png",
        )
        p.add_argument("--force", action="store_true", help="Overwrite existing files.")

    @group.add("frames", "Save each frame as its own PNG", configure=configure_frames)
    def frames(session: Session, args: argparse.Namespace) -> None:
        sprite = session.get_sprite(args.sprite)
        indices = parse_selection(args.select, len(sprite))
        written = export_frames_png(
            sprite, args.directory, indices=indices, pattern=args.pattern, overwrite=args.force
        )
        ui.success(f"Wrote {len(written)} frame(s) to {written[0].parent}")

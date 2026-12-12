"""``export``: write sheets, frames, GIFs and metadata to disk."""

from __future__ import annotations

import argparse
from pathlib import Path

from spritesheet.shell.colors import parse_color
from spritesheet.exporters.gif import export_sprite_gif
from spritesheet.exporters.metadata import export_metadata_json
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

    def configure_gif(p: ShellParser) -> None:
        p.add_argument("path", completion="path", help="Output file. '.gif' is added if missing.")
        p.add_argument(
            "--sprite", completion="sprite", help="Sprite to export. Defaults to the active sprite."
        )
        p.add_argument(
            "--fps", type=float, default=12.0, help="Playback speed in frames per second. Default 12."
        )
        p.add_argument("--loop", type=int, default=0, help="Times to repeat; 0 means forever. Default 0.")
        p.add_argument(
            "--matte", default="0,0,0", help="Colour blended behind translucent pixels. Default black."
        )
        p.add_argument("--select", default="all", help="Frames to include: all, 3, 0,2 or 1-4. Default: all.")
        p.add_argument("--force", action="store_true", help="Overwrite an existing file.")

    @group.add("gif", "Save an animated, looping GIF", configure=configure_gif)
    def gif(session: Session, args: argparse.Namespace) -> None:
        sprite = session.get_sprite(args.sprite)
        indices = parse_selection(args.select, len(sprite))
        target = export_sprite_gif(
            sprite,
            args.path,
            fps=args.fps,
            loop=args.loop,
            matte=parse_color(args.matte),
            indices=indices,
            overwrite=args.force,
        )
        ui.success(f"Wrote {target} ({len(indices)} frame(s) at {args.fps}fps)")

    def configure_json(p: ShellParser) -> None:
        p.add_argument("path", completion="path", help="Output file. '.json' is added if missing.")
        p.add_argument(
            "--sprite", completion="sprite", help="Sprite to describe. Defaults to the active sprite."
        )
        p.add_argument(
            "--sheet",
            completion="sheet",
            help="Sheet for the image/size fields. Defaults to the sprite's own source sheet.",
        )
        p.add_argument("--image", help="Overrides the 'image' field. Defaults to the sheet's name plus .png.")
        p.add_argument(
            "--select", default="all", help="Frames to describe: all, 3, 0,2 or 1-4. Default: all."
        )
        p.add_argument("--force", action="store_true", help="Overwrite an existing file.")

    @group.add("json", "Save a JSON sidecar describing where each frame sits", configure=configure_json)
    def json_metadata(session: Session, args: argparse.Namespace) -> None:
        sprite = session.get_sprite(args.sprite)
        indices = parse_selection(args.select, len(sprite))
        sheet_name = args.sheet or sprite.source
        sheet = session.sheets.get(sheet_name) if sheet_name else None
        target = export_metadata_json(
            sprite, args.path, sheet=sheet, image_name=args.image, indices=indices, overwrite=args.force
        )
        ui.success(f"Wrote {target} describing {len(indices)} frame(s)")

    def configure_atlas(p: ShellParser) -> None:
        p.add_argument("path", completion="path", help="Output base name; writes <path>.png and <path>.json.")
        p.add_argument("--sheet", completion="sheet", help="Sheet to save. Defaults to the active sheet.")
        p.add_argument(
            "--sprite",
            completion="sprite",
            help="Sprite describing the frames. Defaults to the active sprite.",
        )
        p.add_argument("--force", action="store_true", help="Overwrite existing files.")

    @group.add("atlas", "Save a sheet and a matching JSON sidecar together", configure=configure_atlas)
    def atlas_export(session: Session, args: argparse.Namespace) -> None:
        sheet = session.get_sheet(args.sheet)
        sprite = session.get_sprite(args.sprite)
        base = Path(args.path).expanduser().with_suffix("")
        png_path = export_sheet_png(sheet, base.with_suffix(".png"), overwrite=args.force)
        json_path = export_metadata_json(
            sprite, base.with_suffix(".json"), sheet=sheet, image_name=png_path.name, overwrite=args.force
        )
        ui.success(f"Wrote {png_path} and {json_path}")

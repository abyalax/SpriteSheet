"""``render``: preview a sheet or play back a sprite's frames in a window."""

from __future__ import annotations

import argparse

from spritesheet.core.frame import Frame
from spritesheet.core.sprite import Sprite
from spritesheet.shell import ui
from spritesheet.shell.registry import Registry, ShellParser
from spritesheet.shell.session import Session

_BACKGROUND_HELP = (
    "Backdrop: checkerboard, green, blue, white, black, a colour name, #rrggbb or r,g,b. "
    "Default: checkerboard."
)


def register(registry: Registry) -> None:
    group = registry.group("render", "Preview a sheet or play a sprite's frames in a window")

    def configure_show(p: ShellParser) -> None:
        p.add_argument("--sheet", completion="sheet", help="Sheet to preview. Defaults to the active sheet.")
        p.add_argument("--background", default="checkerboard", help=_BACKGROUND_HELP)

    @group.add("show", "Open a window with the whole sheet as one still image", configure=configure_show)
    def show(session: Session, args: argparse.Namespace) -> None:
        sheet = session.get_sheet(args.sheet)
        from spritesheet.render.window import PreviewWindow  # deferred: tkinter is optional

        still = Sprite(sheet.name, [Frame(sheet.image)])
        ui.info(f"Opening a preview window for '{sheet.name}' ({sheet.width}x{sheet.height}px)...")
        PreviewWindow(still, fps=1, background=args.background).run()

    def configure_play(p: ShellParser) -> None:
        p.add_argument("--sprite", completion="sprite", help="Sprite to play. Defaults to the active sprite.")
        p.add_argument(
            "--fps", type=float, default=12.0, help="Playback speed in frames per second. Default 12."
        )
        p.add_argument("--background", default="checkerboard", help=_BACKGROUND_HELP)

    @group.add("play", "Open a window and animate a sprite's frames", configure=configure_play)
    def play(session: Session, args: argparse.Namespace) -> None:
        sprite = session.get_sprite(args.sprite)
        from spritesheet.render.window import PreviewWindow  # deferred: tkinter is optional

        ui.info(f"Opening a preview window for '{sprite.name}' ({len(sprite)} frames)...")
        ui.info("Space: play/pause   drag: pan   scroll: zoom   Fit button: reset the view")
        PreviewWindow(sprite, fps=args.fps, background=args.background).run()

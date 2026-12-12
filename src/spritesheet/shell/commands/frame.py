"""``frame``: inspect, pick, crop and reorder the frames of a sprite."""

from __future__ import annotations

import argparse

from spritesheet.core.sprite import Sprite
from spritesheet.errors import FrameError
from spritesheet.processing.crop import auto_crop_frame
from spritesheet.shell import ui
from spritesheet.shell.args import parse_order, parse_selection
from spritesheet.shell.registry import Registry, ShellParser
from spritesheet.shell.session import Session


def _sprite_option(p: ShellParser) -> None:
    p.add_argument("--sprite", completion="sprite", help="Sprite to use. Defaults to the active sprite.")


def register(registry: Registry) -> None:
    group = registry.group("frame", "Inspect, extract, remove and reorder frames")

    @group.add("list", "List the frames of a sprite", configure=_sprite_option)
    def list_frames(session: Session, args: argparse.Namespace) -> None:
        sprite = session.get_sprite(args.sprite)
        ui.heading(f"{sprite.name}: {len(sprite)} frames")
        rows = [
            (
                index,
                f"{frame.width}x{frame.height}",
                "x".join(map(str, frame.box)) if frame.box else "-",
                "yes" if frame.is_empty else "",
            )
            for index, frame in enumerate(sprite)
        ]
        ui.table(("#", "size", "box (l x t x r x b)", "empty"), rows)

    def configure_info(p: ShellParser) -> None:
        p.add_argument("index", type=int, help="Frame number, starting at 0.")
        _sprite_option(p)

    @group.add("info", "Show details of one frame", configure=configure_info)
    def info(session: Session, args: argparse.Namespace) -> None:
        sprite = session.get_sprite(args.sprite)
        frame = sprite[args.index]
        ui.table(
            ("property", "value"),
            [
                ("sprite", sprite.name),
                ("index", args.index),
                ("size", f"{frame.width}x{frame.height}px"),
                ("source box", frame.box or "-"),
                ("empty", "yes" if frame.is_empty else "no"),
            ],
        )

    def configure_extract(p: ShellParser) -> None:
        p.add_argument("selection", help="Frames to pick: all, 3, 0,2 or 1-4.")
        p.add_argument("--name", required=True, help="Name for the new sprite.")
        _sprite_option(p)

    @group.add("extract", "Copy chosen frames into a new sprite", configure=configure_extract)
    def extract(session: Session, args: argparse.Namespace) -> None:
        sprite = session.get_sprite(args.sprite)
        indices = parse_selection(args.selection, len(sprite))
        picked = sprite.select(indices, name=args.name)
        session.put_sprite(picked)
        ui.success(f"Created '{picked.name}' with {len(picked)} frames from '{sprite.name}'.")
        ui.hint("frame list", "merge sprites " + picked.name)

    def configure_remove(p: ShellParser) -> None:
        p.add_argument("selection", help="Frames to remove: 3, 0,2 or 1-4.")
        _sprite_option(p)

    @group.add("remove", "Delete frames from a sprite", configure=configure_remove)
    def remove(session: Session, args: argparse.Namespace) -> None:
        sprite = session.get_sprite(args.sprite)
        indices = parse_selection(args.selection, len(sprite))
        if len(indices) == len(sprite):
            raise FrameError("That would remove every frame; use 'sprite drop' to delete the sprite instead.")
        session.sprites[sprite.name] = sprite.without(indices)
        ui.success(f"Removed {len(indices)} frame(s); {len(session.sprites[sprite.name])} left.")

    def configure_crop(p: ShellParser) -> None:
        p.add_argument("selection", nargs="?", default="all", help="Frames to crop: all, 3, 0,2 or 1-4.")
        p.add_argument("--padding", type=int, default=0, help="Transparent border to keep in px. Default 0.")
        _sprite_option(p)

    @group.add("crop", "Trim the transparent border around frames", configure=configure_crop)
    def crop(session: Session, args: argparse.Namespace) -> None:
        sprite = session.get_sprite(args.sprite)
        indices = parse_selection(args.selection, len(sprite))
        frames = list(sprite.frames)
        for index in indices:
            frames[index] = auto_crop_frame(frames[index], padding=args.padding)
        session.sprites[sprite.name] = Sprite(sprite.name, frames, sprite.source)
        ui.success(f"Cropped {len(indices)} frame(s) in '{sprite.name}'.")

    def configure_reorder(p: ShellParser) -> None:
        p.add_argument("order", help="New order: reverse, or every frame once like 2,0,1.")
        _sprite_option(p)

    @group.add("reorder", "Change the order of the frames", configure=configure_reorder)
    def reorder(session: Session, args: argparse.Namespace) -> None:
        sprite = session.get_sprite(args.sprite)
        order = parse_order(args.order, len(sprite))
        session.sprites[sprite.name] = sprite.reordered(order)
        ui.success(f"Reordered '{sprite.name}'.")

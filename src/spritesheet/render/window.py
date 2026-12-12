"""A small Tk window that previews a sprite: playback, zoom, pan and backdrop choice.

Importing this module never fails. Tk and Pillow's ``ImageTk`` are optional at
runtime (some Python installs ship without Tk support), so the failure is deferred
until :class:`PreviewWindow` is actually constructed, with a message that says how
to fix it instead of a bare traceback.
"""

from __future__ import annotations

import time

from PIL import Image

from spritesheet.shell.colors import RGB, parse_color
from spritesheet.core.sprite import Sprite
from spritesheet.shell.errors import SpriteSheetError
from spritesheet.render.compositor import composite
from spritesheet.render.playback import Playback
from spritesheet.render.viewport import Viewport

try:
    import tkinter as tk
except ModuleNotFoundError:  # pragma: no cover - depends on the Python install
    tk = None  # type: ignore[assignment]

try:
    from PIL import ImageTk
except ModuleNotFoundError:  # pragma: no cover - depends on the Pillow build
    ImageTk = None  # type: ignore[assignment]

#: Quick choices offered as radio buttons; any colour parsed by :func:`parse_color` also works.
BACKGROUND_PRESETS = ("checkerboard", "green", "blue", "white", "black")

_UI_TICK_MS = 16  # ~60Hz redraw, independent of the sprite's playback fps
_WINDOW_SIZE = (720, 560)
_TOOLBAR_HEIGHT = 40


def _require_gui() -> None:
    if tk is None or ImageTk is None:
        raise SpriteSheetError(
            "The preview window needs Tk support, which this Python install does not have. "
            "Install it (for example 'sudo apt install python3-tk' on Debian/Ubuntu; the "
            "python.org installers for Windows and macOS already include it) and try again."
        )


class PreviewWindow:
    """Plays ``sprite`` in a window with play/pause, an FPS slider, zoom and pan."""

    def __init__(self, sprite: Sprite, *, fps: float = 12.0, background: str = "checkerboard") -> None:
        _require_gui()
        self.playback = Playback(sprite, fps=fps)
        self.background = background

        try:
            self._root = tk.Tk()
        except tk.TclError as error:
            raise SpriteSheetError(
                f"Cannot open a preview window: {error}. This usually means there is no display "
                "(for example an SSH session without X forwarding, or a headless server)."
            ) from error
        self._root.title(f"spritesheet - {sprite.name}")
        self._root.geometry(f"{_WINDOW_SIZE[0]}x{_WINDOW_SIZE[1]}")

        self._canvas = tk.Canvas(self._root, bg="#303030", highlightthickness=0)
        self._canvas.pack(fill=tk.BOTH, expand=True)
        self._photo = None  # kept alive so Tk does not garbage collect the image
        self._image_id = self._canvas.create_image(0, 0, anchor=tk.NW)
        self._drag_origin: tuple[int, int] | None = None

        view_h = _WINDOW_SIZE[1] - _TOOLBAR_HEIGHT
        self.viewport = Viewport(content_size=self.playback.frame.size, view_size=(_WINDOW_SIZE[0], view_h))

        self._build_controls()
        self._bind_events()
        self._last_tick = time.monotonic()

    # -- layout -------------------------------------------------------------------------------

    def _build_controls(self) -> None:
        bar = tk.Frame(self._root, height=_TOOLBAR_HEIGHT)
        bar.pack(fill=tk.X, side=tk.TOP)

        self._play_button = tk.Button(bar, text="Pause", width=6, command=self._on_toggle)
        self._play_button.pack(side=tk.LEFT, padx=4, pady=4)
        tk.Button(bar, text="<", width=2, command=lambda: self._on_step(False)).pack(side=tk.LEFT)
        tk.Button(bar, text=">", width=2, command=lambda: self._on_step(True)).pack(side=tk.LEFT)

        tk.Label(bar, text="FPS").pack(side=tk.LEFT, padx=(12, 2))
        self._fps_scale = tk.Scale(
            bar, from_=1, to=60, orient=tk.HORIZONTAL, length=140, showvalue=True, command=self._on_fps
        )
        self._fps_scale.set(self.playback.fps)
        self._fps_scale.pack(side=tk.LEFT)

        tk.Label(bar, text="Background").pack(side=tk.LEFT, padx=(12, 2))
        self._background_var = tk.StringVar(value=self.background)
        for name in BACKGROUND_PRESETS:
            tk.Radiobutton(
                bar, text=name, variable=self._background_var, value=name, command=self._on_background
            ).pack(side=tk.LEFT)

        tk.Button(bar, text="Fit", command=self._on_fit).pack(side=tk.LEFT, padx=(12, 4))

    def _bind_events(self) -> None:
        self._root.bind("<space>", lambda _event: self._on_toggle())
        self._canvas.bind("<ButtonPress-1>", self._on_pan_start)
        self._canvas.bind("<B1-Motion>", self._on_pan_move)
        self._canvas.bind("<ButtonRelease-1>", self._on_pan_end)
        self._canvas.bind("<MouseWheel>", self._on_wheel)  # Windows and macOS
        self._canvas.bind("<Button-4>", lambda event: self._on_zoom(event, 1.1))  # Linux scroll up
        self._canvas.bind("<Button-5>", lambda event: self._on_zoom(event, 1 / 1.1))  # Linux scroll down
        self._canvas.bind("<Configure>", self._on_resize)

    # -- control callbacks ----------------------------------------------------------------------

    def _on_toggle(self) -> None:
        self.playback.toggle()
        self._play_button.config(text="Pause" if self.playback.playing else "Play")

    def _on_step(self, forward: bool) -> None:
        self.playback.step(forward)
        self._play_button.config(text="Play")

    def _on_fps(self, value: str) -> None:
        self.playback.set_fps(float(value))

    def _on_background(self) -> None:
        self.background = self._background_var.get()

    def _on_fit(self) -> None:
        self.viewport.content_size = self.playback.frame.size
        self.viewport.fit()

    def _on_resize(self, event: object) -> None:
        self.viewport.view_size = (event.width, event.height)  # type: ignore[attr-defined]

    def _on_pan_start(self, event: object) -> None:
        self._drag_origin = (event.x, event.y)  # type: ignore[attr-defined]

    def _on_pan_move(self, event: object) -> None:
        if self._drag_origin is None:
            return
        last_x, last_y = self._drag_origin
        self.viewport.pan(event.x - last_x, event.y - last_y)  # type: ignore[attr-defined]
        self._drag_origin = (event.x, event.y)  # type: ignore[attr-defined]

    def _on_pan_end(self, event: object) -> None:
        self._drag_origin = None

    def _on_wheel(self, event: object) -> None:
        self._on_zoom(event, 1.1 if event.delta > 0 else 1 / 1.1)  # type: ignore[attr-defined]

    def _on_zoom(self, event: object, factor: float) -> None:
        self.viewport.zoom_at(factor, (event.x, event.y))  # type: ignore[attr-defined]

    # -- rendering ------------------------------------------------------------------------------

    def _background_color(self) -> RGB | None:
        if self.background == "checkerboard":
            return None
        return parse_color(self.background)

    def _redraw(self) -> None:
        frame = self.playback.frame
        self.viewport.content_size = frame.size
        composed = composite(frame.image, background=self._background_color())
        width = max(1, round(composed.width * self.viewport.zoom))
        height = max(1, round(composed.height * self.viewport.zoom))
        resample = Image.NEAREST if self.viewport.zoom >= 1 else Image.BOX
        scaled = composed.resize((width, height), resample)
        self._photo = ImageTk.PhotoImage(scaled)
        self._canvas.itemconfig(self._image_id, image=self._photo)
        self._canvas.coords(self._image_id, self.viewport.offset_x, self.viewport.offset_y)

    def _on_tick(self) -> None:
        now = time.monotonic()
        dt = now - self._last_tick
        self._last_tick = now
        self.playback.advance(dt)
        self._redraw()
        self._root.after(_UI_TICK_MS, self._on_tick)

    # -- lifecycle --------------------------------------------------------------------------------

    def run(self) -> None:
        """Fit the view to the first frame and block until the window is closed."""
        self.viewport.fit()
        self._last_tick = time.monotonic()
        self._on_tick()
        self._root.mainloop()

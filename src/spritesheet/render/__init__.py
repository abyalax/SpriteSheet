"""Preview rendering: compositing, playback timing, viewport math and the Tk window.

Everything in this package except :mod:`spritesheet.render.window` has no dependency on
a display or a GUI toolkit, so it can be unit tested anywhere. ``window`` imports
``tkinter`` lazily and only raises if the preview window is actually opened, which
keeps the rest of the shell usable on machines without Tk support.
"""

from spritesheet.render.compositor import checkerboard, composite
from spritesheet.render.playback import Playback
from spritesheet.render.viewport import Viewport

__all__ = ["Playback", "Viewport", "checkerboard", "composite"]

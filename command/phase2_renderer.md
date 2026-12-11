# Phase 2 - Renderer

Everything here opens a small Tk window, so it needs a Python install with Tk support
(bundled by the python.org installers for Windows and macOS; on Debian/Ubuntu install it
with `sudo apt install python3-tk`) and a display (a normal desktop session, or an SSH
session with X forwarding).

## 1. Preview a sheet

```text
sheet load assets/Idle.jpeg
sheet key
render show
```

Opens a window with the whole sheet as one still image, alpha-blended onto a checkerboard
backdrop by default - the same convention most image editors use for "this is transparent".

## 2. Play back a sprite's frames

```text
slice grid --rows 1 --cols 6 --name idle
render play --sprite idle --fps 12
```

The window plays the frames in a loop at the chosen rate. Controls:

| Action | How |
| --- | --- |
| Play / pause | Space bar, or the Pause/Play button |
| Step one frame | `<` / `>` buttons (also pauses) |
| Change speed | The FPS slider, 1-60 |
| Zoom | Mouse wheel (zooms toward the cursor) |
| Pan | Click and drag |
| Reset the view | Fit button |

## 3. Backdrop

```text
render play --sprite idle --background green
render play --sprite idle --background "#0047bb"
```

`--background` accepts `checkerboard` (default), the quick choices shown as radio buttons
in the window (`green`, `blue`, `white`, `black`), a colour name, `#rrggbb` or `r,g,b`. The
radio buttons in the window switch it live; `green` and `blue` are the same broadcast
chroma colours `sheet key` understands, so a sprite that still has its green screen can be
previewed exactly as it will look once keyed.

## Notes for scripting

`render show` and `render play` block until the window is closed, so they are meant for
interactive use rather than `--script` batches. The compositing, playback timing and
zoom/pan math live in `spritesheet.render` without any Tk dependency, so they are covered
by the test suite even on machines without a display.

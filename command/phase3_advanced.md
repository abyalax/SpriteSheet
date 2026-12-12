# Phase 3 - Advanced

## 1. Automatic grid detection

```text
sheet load assets/Idle.jpeg
sheet key
slice auto --name idle
```

`slice auto` looks for rows and columns that are entirely empty (fully transparent, or
close to the background colour for sheets with no alpha yet) and cuts along them. Unlike
`slice grid`, cells do not all have to be the same size - each row and column keeps the
tight extent of whatever content is actually there, which is usually a better fit than a
nominal fixed-size cell. It needs at least one empty pixel of margin or spacing between
frames; sheets where the art touches edge to edge still need `slice grid` with explicit
`--rows`/`--cols`.

```text
slice auto --color green --tolerance 30 --skip-empty
```

`--color` picks what counts as empty (`auto` by default: alpha, or the detected corner
colour); `--tolerance` is the largest per-channel difference still treated as empty;
`--skip-empty` drops any cell that turns out fully transparent.

## 2. Auto crop

```text
frame crop --sprite idle
frame crop 0,2-4 --sprite idle --padding 2
```

Trims the transparent border around each selected frame down to its content's bounding
box (optionally keeping a few pixels of padding). Useful after a plain grid slice, to
remove the empty margin uniform cells inevitably leave around smaller art.

Each frame is trimmed on its own, so frames can end up with different sizes and the art
loses its common position. For an animation, follow it with `frame align` (below), or use
`frame align` instead of `frame crop`.

### Aligning off-centre frames (smooth playback)

Frames often hold their art at different places: cells that do not divide the sheet
evenly, poses drawn a little off-centre, or auto-detected cells of slightly different
sizes. A player draws every frame from the same top-left corner, so each difference shows
up as shaking. `frame align` moves the art of every frame onto one common canvas:

```text
sheet load assets/Idle.jpeg
sheet key                          # alignment needs real transparency
slice auto --name idle             # or: slice grid --rows 1 --cols 6
frame align --sprite idle          # replace the sprite with the aligned one
frame align --sprite idle --anchor bottom --padding 2 --name idle_steady
render play --sprite idle_steady
```

The command prints how far the art moved from frame to frame before and after, for
example `95px across, 0px down -> 0.5px across, 0px down`.

* `--anchor center` (default) puts the middle of every frame's art in the middle of the
  canvas. `--anchor bottom` centres it sideways and lines the bottom edges up, which keeps
  a standing character's feet planted.
* The canvas is as large as the biggest art plus `--padding`. Pixels are moved, never
  resampled, so pixel art stays sharp; when sizes differ by an odd number of pixels the art
  is half a pixel off the exact middle.
* `--threshold` (default 16) is the alpha up to which a pixel counts as empty, so the faint
  fringe left by colour keying does not shift the measured edges.
* The sheet needs an alpha channel, otherwise there is no way to tell art from background;
  `frame align` stops with a hint to run `sheet key` first.
* Centring removes motion of the whole body inside the frame (a bob or a sway). That is
  what you want when the offset is an artefact of the sheet, but not for a deliberate
  jump or walk cycle: use `--anchor bottom` for those, or skip alignment.
* Aligned frames no longer match a single rectangle of the source sheet, so their `box`
  is cleared (`export json` then reports them from 0,0).

## 3. GIF export

```text
export gif preview.gif --sprite idle --fps 10 --loop 0
```

Writes a looping, animated GIF. GIF only supports on/off transparency, so translucent
pixels are first blended onto `--matte` (black by default) and then thresholded: alpha
128 or higher stays opaque, anything below is fully see-through.

## 4. JSON metadata

```text
export json idle.json --sprite idle --sheet Idle
```

Writes a small, engine-agnostic sidecar describing where each frame sits:

```json
{
  "image": "Idle.png",
  "size": {"w": 2688, "h": 539},
  "frameCount": 6,
  "frames": [{"index": 0, "label": null, "x": 115, "y": 51, "w": 323, "h": 455}]
}
```

`--sheet` defaults to the sprite's own source sheet when it is still loaded; omit it to
leave the `image`/`size` fields out entirely.

## 5. Texture atlas export

```text
atlas pack idle talking --name atlas1 --trim
export atlas atlas1
```

`atlas pack` combines the frames of several sprites onto one sheet with a tight,
non-uniform layout (a simple shelf packer: tallest frames first, wrapping to a new row
when the next frame would not fit) - unlike `merge`, which lays sprites out on a regular
grid of equally sized cells and wastes space on anything smaller than the biggest frame.
`--trim` auto-crops every frame first for an even tighter pack.

`export atlas <path>` then writes `<path>.png` and `<path>.json` together in one step -
the sheet and its matching metadata, ready for a game engine to load as one texture atlas.

# Phase 1 - Core

All commands are typed in the interactive shell (`uv run spritesheet`) or passed with `-c`.

## 1. Import an image

```text
sheet load assets/Talking.jpeg
```

Reads png, jpg, gif, webp, bmp, tga or tiff and keeps the pixels as RGBA. If the four corners share
one solid colour the shell tells you, because that usually means a green screen.

```text
sheet info          # size, source, transparency, detected background
sheet list
sheet use <name>
```

## 2. Remove a solid background (optional)

JPEG files cannot carry transparency, so a green screen has to be keyed out before PNG export
can be transparent:

```text
sheet key                         # colour detected from the corners
sheet key --color green           # broadcast chroma green (#00b140)
sheet key --color "#01ae3c" --tolerance 40 --softness 30
sheet key --name Talking_keyed    # keep the original, store the result under a new name
```

`--tolerance` is the chroma distance that becomes fully transparent, `--softness` the width of the
semi-transparent edge above it. Edge pixels are un-mixed so they do not keep a green halo.

## 3. Cut into frames

```text
slice grid --rows 2 --cols 6
slice grid --cell-w 448 --cell-h 501        # by cell size instead of count
slice grid --rows 1 --cols 6 --margin 4 --spacing 2 --skip-empty --name idle
```

Running `slice grid` again with the same name replaces the earlier sprite.

## 4. Work with frames

```text
frame list
frame info 3
frame extract 0-2 --name intro     # copy chosen frames into a new sprite
frame remove 5                     # delete frames from the active sprite
frame reorder reverse              # or: frame reorder 2,0,1
sprite list / use / rename / drop
```

Selections are `all`, `3`, `0,2` or `1-4`. Frame numbers start at 0.

## 5. Merge sprites

```text
merge sprites idle talking --row-per-sprite --columns 6 --padding 4 --name combined
merge sprites idle --background green --align bottom-center
```

The result becomes the active sheet and sprite, so it can be exported straight away.

## 6. Export

```text
export png data/processed/combined.png        # sheet with alpha channel
export frames data/processed/idle --select 0-3 --pattern "{name}_{index:02d}.png"
```

Existing files are never overwritten unless `--force` is given.

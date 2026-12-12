# SpriteSheet

Interactive command-line tool for slicing, cleaning, merging and exporting sprite sheets.

Everything happens inside one shell: start `spritesheet`, then type `main-command sub-command`
(for example `slice grid`). The shell suggests commands, sub commands, flags, file paths and
the names of your loaded sheets while you type.

## Installation

Install [uv](https://docs.astral.sh/uv/), the Python package and project manager used by this repository.

```Shell
uv sync
```

The Python version is pinned in `.python-version`.

## Usage

```Shell
uv run spritesheet          # open the interactive shell
uv run python -m spritesheet
```

Inside the shell:

```text
spritesheet> sheet load assets/Idle.jpeg
spritesheet [Idle]> sheet key                      # green screen -> transparent
spritesheet [Idle]> slice grid --rows 1 --cols 6   # cut into 6 frames
spritesheet [Idle]> export png data/processed/idle.png
```

Press `Tab` for suggestions, add `-h` to any command for its options, type `help` for the command
list and `exit` to leave. Mistyped commands get a "did you mean" hint.

### Phase 1 commands

| Command | Sub commands |
| --- | --- |
| `sheet` | `load`, `info`, `list`, `use`, `key`, `drop` |
| `slice` | `grid` |
| `sprite` | `list`, `use`, `rename`, `drop` |
| `frame` | `list`, `info`, `extract`, `remove`, `reorder` |
| `merge` | `sprites` |
| `export` | `png`, `frames` |
| (shell) | `help`, `status`, `clear`, `exit` |

See [`command/phase1_core.md`](command/phase1_core.md) for a walkthrough.

### Phase 2 commands

| Command | Sub commands |
| --- | --- |
| `render` | `show`, `play` |

Opens a Tk window to preview a sheet or play a sprite's frames with a checkerboard or
solid-colour (for example green screen) backdrop, an FPS slider, and zoom/pan. Needs a
Python install with Tk support and a display. See
[`command/phase2_renderer.md`](command/phase2_renderer.md) for a walkthrough.

### Phase 3 commands

| Command | Sub commands |
| --- | --- |
| `slice` | `grid`, `auto` |
| `frame` | `list`, `info`, `extract`, `remove`, `crop`, `align`, `reorder` |
| `atlas` | `pack` |
| `export` | `png`, `frames`, `gif`, `json`, `atlas` |

`slice auto` finds a grid from empty rows/columns instead of fixed cell sizes;
`frame crop` trims a frame's transparent border; `frame align` centres the art of every
frame on one canvas so the animation does not jitter; `atlas pack` tightly packs sprites
onto one sheet (unlike the uniform-grid `merge`); `export gif`/`export json`/`export
atlas` add animated GIF export, a JSON metadata sidecar, and a combined PNG+JSON atlas
export. See [`command/phase3_advanced.md`](command/phase3_advanced.md) for a walkthrough.

### Running without the interactive prompt

The same commands can be scripted:

```Shell
uv run spritesheet -c "sheet load assets/Idle.jpeg" -c "sheet key" -c "slice grid --rows 1 --cols 6" -c "export frames data/processed/idle"
uv run spritesheet --script examples/phase1_walkthrough.txt
```

Execution stops at the first failing command and the exit code is `1`.

## Development

Run the test suite and the code-style checks:

```Shell
uv run pytest
uv run ruff check .
uv run ruff format .
```

## Layout

```text
src/spritesheet/
├── core/         Sheet, Sprite, Frame
├── processing/   slicer (grid + auto-detect), merger, crop, atlas (tight packing)
├── exporters/    png, gif, metadata (JSON)
├── render/       checkerboard/colour compositor, playback timing, zoom/pan, the Tk window
├── shell/        command registry, completer, prompt loop, command definitions
└── cli.py        entry point
```

_Last Updated 12 December 2026_

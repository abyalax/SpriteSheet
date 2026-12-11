"""SpriteSheet: slice, merge, preview and export sprite sheets from an interactive CLI."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("spritesheet")
except PackageNotFoundError:  # running from a source checkout that is not installed
    __version__ = "0.0.0"

__all__ = ["__version__"]

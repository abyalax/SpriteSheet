"""Command definitions. Each module exposes ``register(registry)``."""

from spritesheet.shell.commands import atlas, export, frame, merge, render, sheet, slicing, sprite, system
from spritesheet.shell.registry import Registry

_MODULES = (system, sheet, slicing, sprite, frame, merge, atlas, render, export)


def build_registry() -> Registry:
    """Create the full command tree used by the shell."""
    registry = Registry()
    for module in _MODULES:
        module.register(registry)
    return registry

"""The interactive prompt loop."""

from __future__ import annotations

import sys
from pathlib import Path

from prompt_toolkit import PromptSession
from prompt_toolkit.application import get_app
from prompt_toolkit.auto_suggest import AutoSuggestFromHistory
from prompt_toolkit.history import FileHistory, History, InMemoryHistory
from prompt_toolkit.styles import Style

from spritesheet import __version__
from spritesheet.shell import ui
from spritesheet.shell.completer import ShellCompleter, usage_hint
from spritesheet.shell.registry import ExitShell, Registry
from spritesheet.shell.session import Session

HISTORY_FILE = Path.home() / ".spritesheet_history"

_STYLE = Style.from_dict(
    {
        "prompt": "bold ansicyan",
        "context": "ansibrightblack",
        "bottom-toolbar": "noreverse bg:default fg:ansibrightblack",
    }
)


def banner() -> str:
    return (
        f"spritesheet {__version__} - interactive shell\n"
        "Type a command and press Tab for suggestions. 'help' lists commands, 'exit' quits.\n"
        "Start with:  sheet load <image>"
    )


def run_shell(registry: Registry, session: Session) -> int:
    """Read commands until the user exits. Returns the process exit code."""
    print(banner())
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        return _run_plain(registry, session)

    prompt = PromptSession(
        message=lambda: _prompt_message(session),
        completer=ShellCompleter(registry, session),
        auto_suggest=AutoSuggestFromHistory(),
        history=_history(),
        complete_while_typing=True,
        bottom_toolbar=lambda: usage_hint(registry, get_app().current_buffer.text),
        style=_STYLE,
    )
    while True:
        try:
            line = prompt.prompt()
        except KeyboardInterrupt:
            continue
        except EOFError:
            break
        try:
            registry.run(session, line)
        except ExitShell:
            break
    return 0


def _run_plain(registry: Registry, session: Session) -> int:
    """Fallback for piped input, where prompt_toolkit cannot draw a prompt."""
    for line in sys.stdin:
        try:
            registry.run(session, line)
        except ExitShell:
            break
    return 0


def _prompt_message(session: Session) -> list[tuple[str, str]]:
    context = ""
    if session.active_sheet or session.active_sprite:
        parts = [part for part in (session.active_sheet, session.active_sprite) if part]
        context = " [" + " / ".join(dict.fromkeys(parts)) + "]"
    return [("class:prompt", "spritesheet"), ("class:context", context), ("class:prompt", "> ")]


def _history() -> History:
    try:
        HISTORY_FILE.touch(exist_ok=True)
        return FileHistory(str(HISTORY_FILE))
    except OSError:
        ui.warn("Command history is disabled (cannot write ~/.spritesheet_history).")
        return InMemoryHistory()

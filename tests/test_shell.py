from __future__ import annotations

import pytest
from prompt_toolkit.completion import CompleteEvent
from prompt_toolkit.document import Document

from spritesheet.cli import main, run_batch
from spritesheet.shell.commands import build_registry
from spritesheet.shell.completer import ShellCompleter, split_for_completion, usage_hint
from spritesheet.shell.registry import CommandError, ExitShell, split_line
from spritesheet.shell.session import Session


@pytest.fixture
def registry():
    return build_registry()


@pytest.fixture
def session():
    return Session()


def complete(registry, session, text):
    completer = ShellCompleter(registry, session)
    return [c.text for c in completer.get_completions(Document(text), CompleteEvent())]


def test_split_line_keeps_windows_backslashes_and_quotes():
    assert split_line(r"sheet load C:\art\hero.png") == ["sheet", "load", r"C:\art\hero.png"]
    assert split_line('sheet load "my folder/a b.png" --name x') == [
        "sheet",
        "load",
        "my folder/a b.png",
        "--name",
        "x",
    ]
    assert split_line("frame list # comment") == ["frame", "list"]


def test_split_for_completion():
    assert split_for_completion("slice gr") == (["slice"], "gr")
    assert split_for_completion("slice ") == (["slice"], "")
    assert split_for_completion("") == ([], "")


def test_unknown_command_suggests_close_match(registry, session):
    with pytest.raises(CommandError, match="Did you mean: slice"):
        registry.execute(session, "slise grid")
    with pytest.raises(CommandError, match="Did you mean: slice grid"):
        registry.execute(session, "slice gird")


def test_bad_flag_is_a_command_error_not_a_system_exit(registry, session):
    with pytest.raises(CommandError, match="usage: slice grid"):
        registry.execute(session, "slice grid --bogus")


def test_exit_raises(registry, session):
    with pytest.raises(ExitShell):
        registry.execute(session, "exit")


def test_group_without_subcommand_lists_options(registry, session, capsys):
    registry.execute(session, "slice")
    assert "slice grid" in capsys.readouterr().out


def test_help_flag_prints_usage(registry, session, capsys):
    registry.execute(session, "slice grid -h")
    assert "--rows" in capsys.readouterr().out


def test_completes_main_commands_and_subcommands(registry, session):
    assert {"sheet", "slice", "sprite"} <= set(complete(registry, session, "s"))
    assert complete(registry, session, "slice ") == ["grid", "auto"]
    assert set(complete(registry, session, "export ")) == {"png", "frames", "gif", "json", "atlas"}


def test_completes_flags_and_skips_used_ones(registry, session):
    flags = complete(registry, session, "slice grid --r")
    assert flags == ["--rows"]
    assert "--rows" not in complete(registry, session, "slice grid --rows 2 --")


def test_completes_choices_and_names(registry, session):
    assert "bottom-center" in complete(registry, session, "merge sprites a --align ")
    session.sheets["hero"] = object()  # type: ignore[assignment]
    assert complete(registry, session, "sheet use h") == ["hero"]


def test_completes_file_paths(registry, session, tmp_path, monkeypatch):
    (tmp_path / "walk.png").write_bytes(b"")
    monkeypatch.chdir(tmp_path)
    # prompt_toolkit completions insert only the missing tail of the word being typed
    assert complete(registry, session, "sheet load w") == ["alk.png"]


def test_usage_hint_follows_the_command_being_typed(registry):
    assert "slice: Cut a sheet" in usage_hint(registry, "sli")
    assert "grid" in usage_hint(registry, "slice ")
    assert "Unknown" in usage_hint(registry, "zzz")
    assert "--rows" in usage_hint(registry, "slice grid --rows 2")


def test_full_workflow_through_the_shell(registry, session, assets, tmp_path, capsys):
    lines = [
        f"sheet load {assets / 'Idle.jpeg'}",
        "sheet key",
        "slice grid --rows 1 --cols 6",
        "frame remove 5",
        "frame reorder reverse",
        f"export frames {tmp_path / 'frames'}",
        f"export png {tmp_path / 'idle'}",
    ]
    assert run_batch(registry, session, lines) == 0
    assert len(session.get_sprite()) == 5
    assert sorted(p.name for p in (tmp_path / "frames").iterdir()) == [f"Idle_{i:03d}.png" for i in range(5)]
    assert (tmp_path / "idle.png").exists()


def test_batch_stops_at_first_failure(registry, session, tmp_path):
    lines = ["sheet load missing.png", f"export png {tmp_path / 'never'}"]
    assert run_batch(registry, session, lines) == 1
    assert not (tmp_path / "never.png").exists()


def test_cli_main_runs_commands_and_returns_exit_code(assets, capsys):
    assert main(["-c", f"sheet load {assets / 'Idle.jpeg'}", "-c", "sheet info"]) == 0
    assert main(["-c", "slice grid --rows 1 --cols 1"]) == 1


def test_script_file_ignores_comments(assets, tmp_path):
    script = tmp_path / "demo.txt"
    script.write_text(f"# demo\n\nsheet load {assets / 'Idle.jpeg'}\nslice grid --rows 1 --cols 6\n")
    assert main(["--script", str(script)]) == 0


def test_re_slicing_replaces_the_sprite(registry, session, assets):
    run_batch(
        registry,
        session,
        [
            f"sheet load {assets / 'Idle.jpeg'}",
            "slice grid --rows 1 --cols 6",
            "slice grid --rows 1 --cols 3",
        ],
    )
    assert len(session.sprites) == 1
    assert len(session.get_sprite()) == 3

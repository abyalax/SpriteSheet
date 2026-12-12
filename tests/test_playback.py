import pytest

from spritesheet.core.frame import Frame
from spritesheet.core.sprite import Sprite
from spritesheet.shell.errors import SpriteSheetError
from spritesheet.render.playback import Playback


def _sprite(count: int = 4) -> Sprite:
    from PIL import Image

    return Sprite("anim", [Frame(Image.new("RGBA", (4, 4), (i * 10, 0, 0, 255))) for i in range(count)])


def test_requires_at_least_one_frame():
    with pytest.raises(SpriteSheetError, match="no frames"):
        Playback(Sprite("empty", []))


def test_requires_positive_fps():
    with pytest.raises(SpriteSheetError, match="fps"):
        Playback(_sprite(), fps=0)


def test_frame_duration_matches_fps():
    playback = Playback(_sprite(), fps=10.0)
    assert playback.frame_duration == pytest.approx(0.1)


def test_advance_moves_to_next_frame_after_one_duration():
    playback = Playback(_sprite(4), fps=10.0)
    assert playback.index == 0
    changed = playback.advance(0.1)
    assert changed
    assert playback.index == 1


def test_advance_accumulates_partial_time():
    playback = Playback(_sprite(4), fps=10.0)
    assert not playback.advance(0.05)
    assert playback.index == 0
    assert playback.advance(0.05)
    assert playback.index == 1


def test_advance_can_skip_several_frames_in_one_call():
    playback = Playback(_sprite(4), fps=10.0)
    playback.advance(0.35)
    assert playback.index == 3


def test_advance_loops_back_to_start():
    playback = Playback(_sprite(2), fps=10.0, loop=True)
    playback.advance(0.25)  # one full lap plus a bit
    assert playback.index == 0


def test_advance_stops_on_last_frame_without_loop():
    playback = Playback(_sprite(2), fps=10.0, loop=False)
    playback.advance(0.25)
    assert playback.index == 1
    assert not playback.playing


def test_advance_does_nothing_while_paused():
    playback = Playback(_sprite(4), fps=10.0, playing=False)
    playback.advance(1.0)
    assert playback.index == 0


def test_advance_rejects_negative_dt():
    playback = Playback(_sprite())
    with pytest.raises(SpriteSheetError, match="dt"):
        playback.advance(-0.1)


def test_toggle_flips_playing():
    playback = Playback(_sprite())
    assert playback.playing
    playback.toggle()
    assert not playback.playing
    playback.toggle()
    assert playback.playing


def test_seek_jumps_and_resets_elapsed():
    playback = Playback(_sprite(4), fps=10.0)
    playback.advance(0.05)
    playback.seek(3)
    assert playback.index == 3
    # The partial time before the seek must not carry over.
    assert not playback.advance(0.05)
    assert playback.index == 3


def test_seek_rejects_out_of_range_index():
    playback = Playback(_sprite(4))
    with pytest.raises(SpriteSheetError):
        playback.seek(9)


def test_step_moves_one_frame_and_pauses():
    playback = Playback(_sprite(4), fps=10.0)
    playback.step(True)
    assert playback.index == 1
    assert not playback.playing


def test_step_wraps_backward_from_zero():
    playback = Playback(_sprite(4))
    playback.step(False)
    assert playback.index == 3


def test_set_fps_changes_frame_duration():
    playback = Playback(_sprite(), fps=10.0)
    playback.set_fps(25.0)
    assert playback.frame_duration == pytest.approx(0.04)


def test_set_fps_rejects_non_positive():
    playback = Playback(_sprite())
    with pytest.raises(SpriteSheetError):
        playback.set_fps(0)


def test_frame_property_returns_current_frame():
    sprite = _sprite(2)
    playback = Playback(sprite)
    assert playback.frame is sprite.frames[0]
    playback.step(True)
    assert playback.frame is sprite.frames[1]


def test_frame_count():
    assert Playback(_sprite(5)).frame_count == 5

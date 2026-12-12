import pytest
from PIL import Image

from spritesheet.core.frame import Frame
from spritesheet.core.sprite import Sprite
from spritesheet.shell.errors import FrameError
from spritesheet.processing.align import align_sprite, content_box, content_drift
from spritesheet.shell.commands import build_registry
from spritesheet.shell.session import Session

RED = (255, 0, 0, 255)
BLUE = (0, 0, 255, 255)


def _frame(art_at, art_size=(4, 6), size=(20, 20), color=RED, label=None, box=None) -> Frame:
    """A transparent frame with one opaque rectangle whose top-left corner is ``art_at``."""
    image = Image.new("RGBA", size, (0, 0, 0, 0))
    left, top = art_at
    image.paste(color, (left, top, left + art_size[0], top + art_size[1]))
    return Frame(image, label=label, box=box)


def _off_centre_sprite() -> Sprite:
    """The same art drawn at a different place in every frame (the 'not centred' case)."""
    return Sprite("walk", [_frame((2, 3)), _frame((9, 5)), _frame((14, 1))], source="sheet")


# -- measuring ---------------------------------------------------------------------------------


def test_content_box_ignores_faint_pixels_above_the_threshold():
    image = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
    image.paste(RED, (4, 4, 6, 6))
    image.putpixel((0, 0), (255, 255, 255, 10))
    assert content_box(image, threshold=16) == (4, 4, 6, 6)
    assert content_box(image, threshold=0) == (0, 0, 6, 6)
    assert content_box(Image.new("RGBA", (3, 3), (0, 0, 0, 0))) is None


def test_content_box_rejects_a_bad_threshold():
    with pytest.raises(FrameError, match="threshold"):
        content_box(Image.new("RGBA", (2, 2)), threshold=255)


def test_drift_is_how_far_the_art_centre_moves_between_frames():
    assert content_drift(_off_centre_sprite()) == (12, 4)
    assert content_drift(Sprite("same", [_frame((2, 3)), _frame((2, 3))])) == (0, 0)
    assert content_drift(Sprite("empty", [Frame(Image.new("RGBA", (4, 4)))])) == (0, 0)


# -- aligning ----------------------------------------------------------------------------------


def test_center_puts_the_art_at_the_same_place_in_every_frame():
    result = align_sprite(_off_centre_sprite())
    assert result.size == (4, 6)  # exactly the size of the art
    assert result.drift_before == (12, 4)
    assert result.drift_after == (0, 0)
    for frame in result.sprite:
        assert frame.size == (4, 6)
        assert content_box(frame.image) == (0, 0, 4, 6)


def test_padding_adds_a_border_around_the_art():
    result = align_sprite(_off_centre_sprite(), padding=3)
    assert result.size == (10, 12)
    assert all(content_box(frame.image) == (3, 3, 7, 9) for frame in result.sprite)


def test_the_art_is_moved_not_changed():
    image = Image.new("RGBA", (12, 12), (0, 0, 0, 0))
    image.putpixel((5, 6), RED)
    image.putpixel((6, 6), BLUE)
    image.putpixel((5, 7), (10, 20, 30, 128))
    result = align_sprite(Sprite("one", [Frame(image)]))
    moved = result.sprite[0].image
    assert moved.size == (2, 2)
    assert (moved.getpixel((0, 0)), moved.getpixel((1, 0)), moved.getpixel((0, 1))) == (
        RED,
        BLUE,
        (10, 20, 30, 128),
    )


def test_frames_with_different_art_sizes_share_the_biggest_canvas_and_stay_centred():
    sprite = Sprite("s", [_frame((1, 1), (4, 4)), _frame((10, 10), (8, 6))])
    result = align_sprite(sprite)
    assert result.size == (8, 6)
    assert content_box(result.sprite[0].image) == (2, 1, 6, 5)
    assert content_box(result.sprite[1].image) == (0, 0, 8, 6)


def test_bottom_anchor_lines_the_bottoms_up_and_centres_sideways():
    sprite = Sprite("jump", [_frame((3, 2), (4, 4)), _frame((12, 8), (6, 8))])
    result = align_sprite(sprite, anchor="bottom", padding=1)
    assert result.size == (8, 10)
    first, second = (content_box(frame.image) for frame in result.sprite)
    assert first == (2, 5, 6, 9)  # smaller art sits on the common bottom line (y=9)
    assert second == (1, 1, 7, 9)
    assert first[3] == second[3]


def test_an_empty_frame_becomes_an_empty_frame_of_the_common_size():
    sprite = Sprite("gap", [_frame((2, 2)), Frame(Image.new("RGBA", (20, 20), (0, 0, 0, 0)))])
    result = align_sprite(sprite)
    assert result.sprite[1].size == result.size
    assert result.sprite[1].is_empty


def test_labels_and_names_survive_and_the_source_sprite_is_untouched():
    sprite = Sprite("walk", [_frame((2, 3), label="a", box=(0, 0, 20, 20)), _frame((9, 5))], source="sheet")
    result = align_sprite(sprite)
    assert (result.sprite.name, result.sprite.source) == ("walk", "sheet")
    assert result.sprite[0].label == "a"
    assert result.sprite[0].box is None  # no longer one rectangle of the source sheet
    assert sprite[0].size == (20, 20) and sprite[0].box == (0, 0, 20, 20)


def test_faint_fringe_does_not_move_the_art():
    one, two = _frame((3, 3)), _frame((3, 3))
    two.image.putpixel((19, 19), (255, 255, 255, 5))  # a nearly invisible speck far away
    result = align_sprite(Sprite("s", [one, two]))
    assert result.size == (4, 6)
    assert result.drift_after == (0, 0)


# -- errors ------------------------------------------------------------------------------------


def test_frames_without_transparency_are_refused_with_a_hint():
    opaque = Frame(Image.new("RGBA", (5, 5), RED))
    with pytest.raises(FrameError, match="sheet key"):
        align_sprite(Sprite("s", [opaque]))


def test_a_sprite_with_only_empty_frames_cannot_be_aligned():
    with pytest.raises(FrameError, match="empty"):
        align_sprite(Sprite("s", [Frame(Image.new("RGBA", (5, 5), (0, 0, 0, 0)))]))


@pytest.mark.parametrize(
    ("options", "message"),
    [({"anchor": "left"}, "anchor"), ({"padding": -1}, "padding"), ({"threshold": 300}, "threshold")],
)
def test_bad_options_are_rejected(options, message):
    with pytest.raises(FrameError, match=message):
        align_sprite(_off_centre_sprite(), **options)


def test_a_sprite_without_frames_is_rejected():
    with pytest.raises(FrameError, match="no frames"):
        align_sprite(Sprite("none", []))


# -- the shell command -------------------------------------------------------------------------


@pytest.fixture
def shell():
    session = Session()
    session.put_sprite(_off_centre_sprite())
    return build_registry(), session


def test_frame_align_replaces_the_sprite_and_reports_the_drift(shell, capsys):
    registry, session = shell
    registry.execute(session, "frame align")
    assert {frame.size for frame in session.get_sprite("walk")} == {(4, 6)}
    out = capsys.readouterr().out
    assert "4x6px canvas" in out
    assert "12px across, 4px down" in out
    assert "0px across, 0px down" in out


def test_frame_align_can_store_a_new_sprite_and_keep_the_original(shell):
    registry, session = shell
    registry.execute(session, "frame align --name steady --anchor bottom --padding 2")
    assert session.get_sprite("steady")[0].size == (8, 10)
    assert session.get_sprite("walk")[0].size == (20, 20)


def test_frame_align_needs_a_keyed_sheet_and_then_works(green_screen_sheet):
    registry, session = build_registry(), Session()
    session.put_sheet(green_screen_sheet)
    registry.execute(session, "slice grid --rows 2 --cols 2 --name raw")
    with pytest.raises(FrameError, match="sheet key"):
        registry.execute(session, "frame align --sprite raw")

    registry.execute(session, "sheet key")
    registry.execute(session, "slice grid --rows 2 --cols 2 --name keyed")
    registry.execute(session, "frame align --sprite keyed")
    frames = session.get_sprite("keyed").frames
    assert len({frame.size for frame in frames}) == 1
    assert frames[0].size == (10, 10)  # each quarter of the 20x20 red square

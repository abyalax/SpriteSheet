import pytest
from PIL import Image

from spritesheet.core.frame import Frame
from spritesheet.core.sprite import Sprite
from spritesheet.shell.errors import FrameError
from spritesheet.shell.args import parse_order, parse_selection


@pytest.fixture
def sprite():
    return Sprite("s", [Frame(Image.new("RGBA", (1, 1), (i, 0, 0, 255)), label=str(i)) for i in range(5)])


def labels(sprite):
    return [frame.label for frame in sprite]


def test_select_keeps_given_order(sprite):
    assert labels(sprite.select([3, 1], name="x")) == ["3", "1"]


def test_without_and_reordered_return_new_sprites(sprite):
    assert labels(sprite.without([0, 4])) == ["1", "2", "3"]
    assert labels(sprite.reordered([4, 3, 2, 1, 0])) == ["4", "3", "2", "1", "0"]
    assert len(sprite) == 5


def test_bad_index_and_bad_order(sprite):
    with pytest.raises(FrameError):
        sprite[9]
    with pytest.raises(FrameError):
        sprite.reordered([0, 1, 2])


def test_parse_selection():
    assert parse_selection("all", 4) == [0, 1, 2, 3]
    assert parse_selection("0, 2-3", 5) == [0, 2, 3]
    assert parse_selection("3,3,1", 5) == [1, 3]


@pytest.mark.parametrize("text", ["", "a", "4", "3-1", "1-9"])
def test_parse_selection_rejects_bad_input(text):
    with pytest.raises(FrameError):
        parse_selection(text, 4)


def test_parse_order():
    assert parse_order("reverse", 3) == [2, 1, 0]
    assert parse_order("1, 0, 2", 3) == [1, 0, 2]
    with pytest.raises(FrameError):
        parse_order("x", 3)

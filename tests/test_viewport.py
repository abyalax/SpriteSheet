import pytest

from spritesheet.shell.errors import SpriteSheetError
from spritesheet.render.viewport import Viewport


def test_rejects_bad_zoom_bounds():
    with pytest.raises(SpriteSheetError):
        Viewport(content_size=(10, 10), view_size=(100, 100), min_zoom=2.0, max_zoom=1.0)


def test_initial_zoom_is_clamped():
    viewport = Viewport(content_size=(10, 10), view_size=(100, 100), zoom=100.0, max_zoom=4.0)
    assert viewport.zoom == 4.0


def test_fit_scales_to_the_smaller_axis():
    # Content is wider than tall relative to the view, so height is the limiting axis.
    viewport = Viewport(content_size=(200, 100), view_size=(100, 40))
    viewport.fit()
    assert viewport.zoom == pytest.approx(0.4)


def test_fit_centers_the_content():
    # A square view fits a square content exactly, filling it with zero offset.
    viewport = Viewport(content_size=(50, 50), view_size=(100, 100))
    viewport.fit()
    assert viewport.zoom == pytest.approx(2.0)
    assert viewport.offset_x == pytest.approx(0.0)
    assert viewport.offset_y == pytest.approx(0.0)


def test_center_adds_letterboxing_when_content_does_not_fill_the_view():
    viewport = Viewport(content_size=(50, 50), view_size=(100, 100), zoom=1.0)
    viewport.center()
    assert viewport.offset_x == pytest.approx(25.0)
    assert viewport.offset_y == pytest.approx(25.0)


def test_fit_rejects_empty_content():
    viewport = Viewport(content_size=(0, 10), view_size=(100, 100))
    with pytest.raises(SpriteSheetError):
        viewport.fit()


def test_center_does_not_change_zoom():
    viewport = Viewport(content_size=(50, 50), view_size=(100, 100), zoom=2.0)
    viewport.center()
    assert viewport.zoom == pytest.approx(2.0)
    assert viewport.offset_x == pytest.approx(0.0)
    assert viewport.offset_y == pytest.approx(0.0)


def test_pan_moves_the_offset():
    viewport = Viewport(content_size=(50, 50), view_size=(100, 100))
    viewport.pan(10, -5)
    assert (viewport.offset_x, viewport.offset_y) == (10, -5)
    viewport.pan(-3, 3)
    assert (viewport.offset_x, viewport.offset_y) == (7, -2)


def test_to_content_and_to_screen_round_trip():
    viewport = Viewport(content_size=(50, 50), view_size=(100, 100), zoom=2.0, offset_x=10, offset_y=20)
    content = viewport.to_content((30, 40))
    assert content == pytest.approx((10.0, 10.0))
    assert viewport.to_screen(content) == pytest.approx((30.0, 40.0))


def test_zoom_at_keeps_the_anchor_point_fixed():
    viewport = Viewport(content_size=(100, 100), view_size=(200, 200), zoom=1.0)
    anchor = (50.0, 50.0)
    before = viewport.to_content(anchor)
    viewport.zoom_at(2.0, anchor)
    after = viewport.to_content(anchor)
    assert after == pytest.approx(before)
    assert viewport.zoom == pytest.approx(2.0)


def test_zoom_at_is_clamped_and_can_be_a_no_op():
    viewport = Viewport(content_size=(100, 100), view_size=(200, 200), zoom=1.0, max_zoom=1.0)
    viewport.zoom_at(5.0, (0, 0))
    assert viewport.zoom == pytest.approx(1.0)


def test_zoom_at_rejects_non_positive_factor():
    viewport = Viewport(content_size=(100, 100), view_size=(200, 200))
    with pytest.raises(SpriteSheetError):
        viewport.zoom_at(0, (0, 0))

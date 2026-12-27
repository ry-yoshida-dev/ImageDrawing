import numpy as np
import pytest

from image_drawing import StrokeAlignment
from image_drawing.backends.stroke_outline_builder import StrokeOutlineBuilder
from image_drawing.layout import BoxOutlineBuilder
from image_drawing.raster import AlphaCompositor, PixelRegion, PixelRounder, PixelTransform


def test_pixel_rounder_rounds_halves_up() -> None:
    values = np.array([-1.5, -0.5, 0.49, 0.5, 1.5, 2.5])
    assert PixelRounder.round(values).tolist() == [-1, 0, 0, 1, 2, 3]


def test_pixel_region_bounds_union_and_clip() -> None:
    bounds = PixelRegion.bounds_array(np.array([[2.2, 3.0]]), np.array([[5.5, 7.9]]))
    region = PixelRegion(1, 2, 8, 10)
    assert PixelRegion.enclosing(bounds) == region
    assert region.union(PixelRegion(0, 5, 3, 20)) == PixelRegion(0, 2, 8, 20)
    assert PixelRegion(-5, -5, 3, 4).clipped(width=2, height=10) == PixelRegion(0, 0, 2, 4)
    assert PixelRegion(20, 20, 30, 30).clipped(width=10, height=10).is_empty
    assert PixelRegion(1, 2, 4, 8).slices == (slice(2, 8), slice(1, 4))


def test_pixel_transform_keeps_pixel_centers() -> None:
    transform = PixelTransform(offset_x=10, offset_y=20, scale=4)
    np.testing.assert_allclose(transform.points(np.array([[10.0, 20.0], [11.0, 20.0]])), [[1.5, 1.5], [5.5, 1.5]])
    assert transform.rectangles(np.array([[10, 20, 11, 20]], dtype=np.int64)).tolist() == [[0, 0, 7, 3]]
    with pytest.raises(ValueError, match="scale"):
        PixelTransform(offset_x=0, offset_y=0, scale=0)


def test_box_outline_bands_cover_ring_without_overlap() -> None:
    rectangles, indices = BoxOutlineBuilder.bands(
        np.array([[10, 10, 20, 15]], dtype=np.int64), np.array([2], dtype=np.int64), StrokeAlignment.INSIDE
    )
    assert indices.tolist() == [0, 0, 0, 0]
    covered = np.zeros((30, 30), dtype=np.int64)
    for x0, y0, x1, y1 in rectangles.tolist():
        covered[y0 : y1 + 1, x0 : x1 + 1] += 1
    assert int(covered.max()) == 1
    assert int(covered.sum()) == 11 * 6 - 7 * 2
    with pytest.raises(ValueError, match="thickness"):
        BoxOutlineBuilder.bands(np.zeros((1, 4), dtype=np.int64), np.array([0], dtype=np.int64), StrokeAlignment.CENTER)


def test_alpha_compositor_clips_masks_at_borders() -> None:
    target = np.zeros((4, 4, 3), dtype=np.uint8)
    alpha = np.full((3, 3), 255, dtype=np.uint8)
    AlphaCompositor.composite_color(target, alpha, np.array([10, 20, 30], dtype=np.uint8), x=-1, y=2)
    assert target[:, :, 0].tolist() == [[0, 0, 0, 0], [0, 0, 0, 0], [10, 10, 0, 0], [10, 10, 0, 0]]
    AlphaCompositor.composite_color(target, alpha, np.array([1, 1, 1], dtype=np.uint8), x=10, y=10)


def test_capsule_outline_is_closed_around_segment() -> None:
    outline = StrokeOutlineBuilder.capsules(np.array([[0.0, 0.0]]), np.array([[10.0, 0.0]]), np.array([2.0]))
    assert outline.shape[0] == 1
    np.testing.assert_allclose(outline[0, :, 0].min(), -2.0)
    np.testing.assert_allclose(outline[0, :, 0].max(), 12.0)
    np.testing.assert_allclose(np.abs(outline[0, :, 1]).max(), 2.0)


def test_pixel_region_intersection() -> None:
    assert PixelRegion(0, 0, 5, 5).intersects(PixelRegion(4, 4, 8, 8))
    assert not PixelRegion(0, 0, 5, 5).intersects(PixelRegion(5, 0, 8, 5))

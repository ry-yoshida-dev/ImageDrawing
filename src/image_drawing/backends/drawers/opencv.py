from collections.abc import Sequence
from dataclasses import dataclass
from typing import assert_never, override

import cv2
import numpy as np
from array_type import Float64Array, Int32Array, Int64Array, UInt8Array

from ...primitives import (
    DiscPrimitive,
    PolygonPrimitive,
    PolylinePrimitive,
    Primitive,
    RectanglePrimitive,
    RingPrimitive,
    SegmentPrimitive,
)
from ...raster import AlphaCompositor, PixelGrid, PixelRegion, PixelTransform, TileGrid
from ..drawer import Drawer
from ..opencv_line_type import OpenCVLineType
from ..stroke_outline import StrokeOutline

type _Ink = tuple[int, int, int]

_SHIFT: int = 4
"""Fractional bits of the fixed-point coordinates passed to OpenCV, for sub-pixel accuracy."""

_MINIMUM_POLYGON_RADIUS: float = 0.05
"""Smallest outline radius of a disc filled as a polygon, in pixels."""


@dataclass(frozen=True)
class OpenCVDrawer(Drawer):
    """
    Backend drawing with OpenCV, anti-aliased natively.

    Shapes are drawn with sub-pixel coordinates. OpenCV widens thick lines and circles beyond their nominal
    thickness, so strokes thicker than one pixel are filled as polygons sized to the exact width instead. Opaque
    calls draw straight into the target; translucent ones draw on a copy of the blocks of pixels the shapes touch
    and mix only those blocks back.

    Attributes
    ----------
    line_type : OpenCVLineType
        Edge rendering; ``ANTIALIASED`` matches the supersampled Pillow backend.
    block_size : int
        Side in pixels of the blocks a translucent call copies and mixes as a whole; smaller blocks follow sparse
        shapes more closely at a higher cost per block. It never changes the result.

    Raises
    ------
    ValueError
        If ``block_size`` is not positive.
    """

    line_type: OpenCVLineType = OpenCVLineType.ANTIALIASED
    block_size: int = 32

    def __post_init__(self) -> None:
        if self.block_size < 1:
            raise ValueError(f"block_size must be positive. got {self.block_size}")

    @override
    def _draw(self, target: UInt8Array, primitives: Sequence[Primitive], region: PixelRegion, opacity: float) -> None:
        if opacity == 1.0:
            self._draw_layer(target, primitives, PixelTransform(offset_x=0, offset_y=0))
            return
        # Only the blocks the shapes touch are copied and mixed back; drawing never reaches the other blocks.
        grid: TileGrid = TileGrid(width=region.width, height=region.height, tile_size=self.block_size)
        offset: Int64Array = np.array([region.x_start, region.y_start] * 2, dtype=np.int64)
        item_regions: Int64Array = np.concatenate([primitive.item_regions() for primitive in primitives]) - offset
        blocks: list[PixelRegion] = grid.regions(grid.tiles_of_regions(item_regions))
        view: UInt8Array = target[region.slices]
        layer: UInt8Array = np.empty((region.height, region.width, 3), dtype=np.uint8)
        for block in blocks:
            layer[block.slices] = view[block.slices]
        self._draw_layer(layer, primitives, PixelTransform(offset_x=region.x_start, offset_y=region.y_start))
        for block in blocks:
            AlphaCompositor.blend(view[block.slices], layer[block.slices], opacity)

    def _draw_layer(self, layer: UInt8Array, primitives: Sequence[Primitive], transform: PixelTransform) -> None:
        for primitive in primitives:
            match primitive:
                case DiscPrimitive():
                    self._draw_discs(layer, primitive, transform)
                case RingPrimitive():
                    self._draw_rings(layer, primitive, transform)
                case SegmentPrimitive():
                    self._draw_segments(layer, primitive, transform)
                case PolylinePrimitive():
                    self._draw_polylines(layer, primitive, transform)
                case PolygonPrimitive():
                    self._draw_polygons(layer, primitive, transform)
                case RectanglePrimitive():
                    self._draw_rectangles(layer, primitive, transform)
                case _:
                    assert_never(primitive)

    @staticmethod
    def _inks(colors: UInt8Array) -> list[_Ink]:
        return [(int(first), int(second), int(third)) for first, second, third in colors.tolist()]

    @staticmethod
    def _fixed(points: Float64Array) -> Int32Array:
        return PixelGrid.round(points * (1 << _SHIFT)).astype(np.int32)

    def _draw_discs(self, layer: UInt8Array, primitive: DiscPrimitive, transform: PixelTransform) -> None:
        centers: Float64Array = transform.points(primitive.centers)
        fixed_centers: list[list[int]] = self._fixed(centers).tolist()
        fixed_radii: list[int] = self._fixed(primitive.radii).tolist()
        # Below one pixel OpenCV's circles nearly vanish, so small discs are filled as polygons; the floor keeps a
        # radius-0 disc at about one pixel of coverage.
        polygon_radii: list[float] = np.maximum(
            primitive.radii + 0.5 - self.line_type.fill_overreach, _MINIMUM_POLYGON_RADIUS
        ).tolist()
        is_small: list[bool] = (primitive.radii < 1.0).tolist()
        for index, ink in enumerate(self._inks(primitive.colors)):
            if is_small[index]:
                outline: Int32Array = self._fixed(StrokeOutline.circle(centers[index], polygon_radii[index]))
                cv2.fillConvexPoly(layer, outline, ink, self.line_type.flag, _SHIFT)
            else:
                x, y = fixed_centers[index]
                cv2.circle(layer, (x, y), fixed_radii[index], ink, cv2.FILLED, self.line_type.flag, _SHIFT)

    def _draw_rings(self, layer: UInt8Array, primitive: RingPrimitive, transform: PixelTransform) -> None:
        overreach: float = self.line_type.fill_overreach
        centers: Float64Array = transform.points(primitive.centers)
        for center, radius, thickness, ink in zip(
            centers,
            primitive.radii.tolist(),
            primitive.thicknesses.tolist(),
            self._inks(primitive.colors),
            strict=True,
        ):
            if thickness == 1:
                fixed_center: list[int] = self._fixed(center).tolist()
                cv2.circle(
                    layer,
                    (fixed_center[0], fixed_center[1]),
                    round(radius * (1 << _SHIFT)),
                    ink,
                    1,
                    self.line_type.flag,
                    _SHIFT,
                )
                continue
            outer_radius: float = radius + thickness / 2.0 - overreach
            inner_radius: float = radius - thickness / 2.0 + overreach
            contours: list[Int32Array] = [self._fixed(StrokeOutline.circle(center, outer_radius))]
            if inner_radius > 0.0:
                contours.append(self._fixed(StrokeOutline.circle(center, inner_radius)))
            cv2.fillPoly(layer, contours, ink, self.line_type.flag, _SHIFT)

    def _draw_capsules(
        self, layer: UInt8Array, starts: Float64Array, ends: Float64Array, thicknesses: Int64Array, inks: list[_Ink]
    ) -> None:
        is_thin: list[bool] = (thicknesses == 1).tolist()
        fixed_starts: list[list[int]] = self._fixed(starts).tolist()
        fixed_ends: list[list[int]] = self._fixed(ends).tolist()
        half_widths: Float64Array = np.maximum(thicknesses / 2.0 - self.line_type.fill_overreach, 0.0)
        outlines: Int32Array = self._fixed(StrokeOutline.capsules(starts, ends, half_widths))
        for index, ink in enumerate(inks):
            if is_thin[index]:
                start: list[int] = fixed_starts[index]
                end: list[int] = fixed_ends[index]
                cv2.line(layer, (start[0], start[1]), (end[0], end[1]), ink, 1, self.line_type.flag, _SHIFT)
            else:
                cv2.fillConvexPoly(layer, outlines[index], ink, self.line_type.flag, _SHIFT)

    def _draw_segments(self, layer: UInt8Array, primitive: SegmentPrimitive, transform: PixelTransform) -> None:
        self._draw_capsules(
            layer,
            transform.points(primitive.starts),
            transform.points(primitive.ends),
            primitive.thicknesses,
            self._inks(primitive.colors),
        )

    def _draw_polylines(self, layer: UInt8Array, primitive: PolylinePrimitive, transform: PixelTransform) -> None:
        starts, ends, polyline_indices = primitive.segments()
        self._draw_capsules(
            layer,
            transform.points(starts),
            transform.points(ends),
            primitive.thicknesses[polyline_indices],
            self._inks(primitive.colors[polyline_indices]),
        )

    def _draw_polygons(self, layer: UInt8Array, primitive: PolygonPrimitive, transform: PixelTransform) -> None:
        for vertices, ink in zip(primitive.vertices, self._inks(primitive.colors), strict=True):
            cv2.fillPoly(layer, [self._fixed(transform.points(vertices))], ink, self.line_type.flag, _SHIFT)

    def _draw_rectangles(self, layer: UInt8Array, primitive: RectanglePrimitive, transform: PixelTransform) -> None:
        height: int = layer.shape[0]
        width: int = layer.shape[1]
        rectangles: Int64Array = transform.rectangles(primitive.rectangles)
        # Rectangles are clipped to the layer on both ends, as negative slice bounds would count from the far edge.
        clipped: Int64Array = np.clip(rectangles + np.array([0, 0, 1, 1]), 0, np.array([width, height] * 2))
        for (x_start, y_start, x_stop, y_stop), color in zip(clipped.tolist(), primitive.colors, strict=True):
            layer[y_start:y_stop, x_start:x_stop] = color

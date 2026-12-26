from collections.abc import Sequence
from dataclasses import dataclass
from typing import assert_never, override

import numpy as np
from array_type import Float32Array, Float64Array, Int64Array, UInt8Array
from PIL import Image, ImageDraw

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
from ..stroke_outline import StrokeOutline

type _Ink = tuple[int, int, int, int]


@dataclass(frozen=True)
class PillowDrawer(Drawer):
    """
    Backend drawing with Pillow's ``ImageDraw``, anti-aliased by supersampling.

    Pillow draws hard edges, so each call draws its shapes on a transparent layer ``supersampling`` times larger
    than the pixels they touch, averages every block of layer pixels back to one pixel, and composites the result
    over the target. Only the shapes are supersampled; the image itself is never resampled, and rectangles, which
    cover whole pixels, are never supersampled. Large areas are drawn tile by tile, so a layer never exceeds
    ``4 * (tile_size * supersampling) ** 2`` bytes; tiles no shape touches are skipped, and within a tile only
    the blocks of ``block_size`` pixels that a shape touches are averaged and composited.

    Attributes
    ----------
    supersampling : int
        Layer pixels per image pixel along each axis; 1 draws hard edges, 4 gives 17 coverage levels per edge pixel.
        Time and memory grow with its square.
    tile_size : int
        Side in image pixels of the largest area drawn on one layer.
    block_size : int
        Side in image pixels of the blocks of a tile averaged and composited as a whole; smaller blocks follow
        sparse shapes more closely at a higher cost per block. It never changes the result.

    Raises
    ------
    ValueError
        If ``supersampling`` is not in ``[1, 16]``, or ``tile_size`` or ``block_size`` is not positive.
    """

    supersampling: int = 4
    tile_size: int = 512
    block_size: int = 64

    def __post_init__(self) -> None:
        if not 1 <= self.supersampling <= 16:
            raise ValueError(f"supersampling must be in [1, 16]. got {self.supersampling}")
        if self.tile_size < 1 or self.block_size < 1:
            raise ValueError(f"tile_size and block_size must be positive. got {self.tile_size}, {self.block_size}")

    @override
    def _draw(self, target: UInt8Array, primitives: Sequence[Primitive], region: PixelRegion, opacity: float) -> None:
        # Rectangles cover whole pixels, so supersampling them would only cost time.
        is_pixel_exact: bool = all(isinstance(primitive, RectanglePrimitive) for primitive in primitives)
        scale: int = 1 if is_pixel_exact else self.supersampling
        primitive_regions: list[PixelRegion | None] = [primitive.region() for primitive in primitives]
        item_regions: Int64Array = np.concatenate([primitive.item_regions() for primitive in primitives])
        for y_start in range(region.y_start, region.y_stop, self.tile_size):
            for x_start in range(region.x_start, region.x_stop, self.tile_size):
                tile: PixelRegion = PixelRegion(
                    x_start=x_start,
                    y_start=y_start,
                    x_stop=min(x_start + self.tile_size, region.x_stop),
                    y_stop=min(y_start + self.tile_size, region.y_stop),
                )
                # Shapes only cover pixels inside their own regions, so blocks no region reaches stay untouched.
                grid: TileGrid = TileGrid(width=tile.width, height=tile.height, tile_size=self.block_size)
                offset: Int64Array = np.array([tile.x_start, tile.y_start] * 2, dtype=np.int64)
                blocks: list[PixelRegion] = grid.regions(grid.tiles_of_regions(item_regions - offset))
                touching: list[Primitive] = [
                    primitive
                    for primitive, primitive_region in zip(primitives, primitive_regions, strict=True)
                    if primitive_region is not None and primitive_region.intersects(tile)
                ]
                if touching and blocks:
                    self._draw_tile(target, touching, tile, blocks, scale, opacity)

    def _draw_tile(
        self,
        target: UInt8Array,
        primitives: Sequence[Primitive],
        tile: PixelRegion,
        blocks: list[PixelRegion],
        scale: int,
        opacity: float,
    ) -> None:
        # Only the part of the tile holding blocks gets a layer. Coordinates are mapped as for the whole tile and
        # shifted by whole layer pixels after rounding, so every shape lands on exactly the same pixels.
        extent: PixelRegion = blocks[0]
        for block in blocks[1:]:
            extent = extent.union(block)
        origin: Int64Array = np.array([extent.x_start * scale, extent.y_start * scale], dtype=np.int64)
        # The layer is premultiplied ("RGBa"); shapes are opaque, so drawing on it needs no conversion, and it can be
        # box-averaged without first premultiplying.
        layer: Image.Image = Image.new("RGBa", (extent.width * scale, extent.height * scale), (0, 0, 0, 0))
        draw: ImageDraw.ImageDraw = ImageDraw.Draw(layer)
        transform: PixelTransform = PixelTransform(offset_x=tile.x_start, offset_y=tile.y_start, scale=scale)
        for primitive in primitives:
            match primitive:
                case DiscPrimitive():
                    self._draw_discs(draw, primitive, transform, origin)
                case RingPrimitive():
                    self._draw_rings(draw, primitive, transform, origin)
                case SegmentPrimitive():
                    self._draw_segments(draw, primitive, transform, origin)
                case PolylinePrimitive():
                    self._draw_polylines(draw, primitive, transform, origin)
                case PolygonPrimitive():
                    self._draw_polygons(draw, primitive, transform, origin)
                case RectanglePrimitive():
                    self._draw_rectangles(draw, primitive, transform, origin)
                case _:
                    assert_never(primitive)
        tile_target: UInt8Array = target[tile.slices]
        for block in blocks:
            # Blocks start on multiples of the scale, so averaging a block gives the same pixels as averaging all.
            box: tuple[int, int, int, int] = (
                (block.x_start - extent.x_start) * scale,
                (block.y_start - extent.y_start) * scale,
                (block.x_stop - extent.x_start) * scale,
                (block.y_stop - extent.y_start) * scale,
            )
            reduced: Image.Image = layer.crop(box) if scale == 1 else layer.reduce(scale, box)
            pixels: UInt8Array = np.asarray(reduced.convert("RGBA"), dtype=np.uint8)
            coverage: Float32Array = (pixels[:, :, 3] / 255.0).astype(np.float32)
            AlphaCompositor.composite_layer(
                tile_target[block.slices], np.ascontiguousarray(pixels[:, :, :3]), coverage, opacity
            )

    @staticmethod
    def _inks(colors: UInt8Array) -> list[_Ink]:
        return [(int(red), int(green), int(blue), 255) for red, green, blue in colors.tolist()]

    @staticmethod
    def _fill_discs(
        draw: ImageDraw.ImageDraw, centers: Float64Array, radii: Float64Array, inks: list[_Ink], origin: Int64Array
    ) -> None:
        """
        Fill discs given in layer pixels, where radius ``R`` reaches the layer pixel centers within ``R``.

        ``origin`` is the layer pixel at the top-left corner of the drawn image, subtracted after rounding.
        """
        lower: Int64Array = PixelGrid.round(centers - radii[:, np.newaxis]) - origin
        upper: Int64Array = PixelGrid.round(centers + radii[:, np.newaxis]) - origin
        for (x_min, y_min), (x_max, y_max), ink in zip(lower.tolist(), upper.tolist(), inks, strict=True):
            if x_max - x_min < 2 or y_max - y_min < 2:
                # Pillow draws nothing for one-pixel ellipses, and a two-pixel one is its full square anyway.
                draw.rectangle((x_min, y_min, x_max, y_max), fill=ink)
            else:
                draw.ellipse((x_min, y_min, x_max, y_max), fill=ink)

    @staticmethod
    def _fill_capsules(
        draw: ImageDraw.ImageDraw,
        starts: Float64Array,
        ends: Float64Array,
        widths: Int64Array,
        inks: list[_Ink],
        origin: Int64Array,
    ) -> None:
        """
        Stroke segments given in layer pixels with round caps, each ``width`` layer pixels wide.

        ``origin`` is the layer pixel at the top-left corner of the drawn image, subtracted after rounding.
        """
        # A filled polygon covers the layer pixels whose centers lie on or inside it, half a pixel beyond its edge.
        outlines: Int64Array = PixelGrid.round(StrokeOutline.capsules(starts, ends, widths / 2.0 - 0.5)) - origin
        is_hairline: list[bool] = (widths == 1).tolist()
        rounded_starts: list[list[int]] = (PixelGrid.round(starts) - origin).tolist()
        rounded_ends: list[list[int]] = (PixelGrid.round(ends) - origin).tolist()
        for index, ink in enumerate(inks):
            if is_hairline[index]:
                start: list[int] = rounded_starts[index]
                end: list[int] = rounded_ends[index]
                draw.line((start[0], start[1], end[0], end[1]), fill=ink, width=1)
            else:
                draw.polygon([(x, y) for x, y in outlines[index].tolist()], fill=ink)

    def _draw_discs(
        self, draw: ImageDraw.ImageDraw, primitive: DiscPrimitive, transform: PixelTransform, origin: Int64Array
    ) -> None:
        scale: int = transform.scale
        radii: Float64Array = (primitive.radii + 0.5) * scale - 0.5
        self._fill_discs(draw, transform.points(primitive.centers), radii, self._inks(primitive.colors), origin)

    def _draw_rings(
        self, draw: ImageDraw.ImageDraw, primitive: RingPrimitive, transform: PixelTransform, origin: Int64Array
    ) -> None:
        scale: int = transform.scale
        centers: Float64Array = transform.points(primitive.centers)
        outer_radii: Float64Array = (primitive.radii + primitive.thicknesses / 2.0) * scale - 0.5
        lower: Int64Array = PixelGrid.round(centers - outer_radii[:, np.newaxis]) - origin
        upper: Int64Array = PixelGrid.round(centers + outer_radii[:, np.newaxis]) - origin
        widths: list[int] = (primitive.thicknesses * scale).tolist()
        for (x_min, y_min), (x_max, y_max), width, ink in zip(
            lower.tolist(), upper.tolist(), widths, self._inks(primitive.colors), strict=True
        ):
            if x_max - x_min < 2 or y_max - y_min < 2:
                draw.rectangle((x_min, y_min, x_max, y_max), fill=ink)
            else:
                draw.ellipse((x_min, y_min, x_max, y_max), outline=ink, width=width)

    def _draw_segments(
        self, draw: ImageDraw.ImageDraw, primitive: SegmentPrimitive, transform: PixelTransform, origin: Int64Array
    ) -> None:
        self._fill_capsules(
            draw,
            transform.points(primitive.starts),
            transform.points(primitive.ends),
            primitive.thicknesses * transform.scale,
            self._inks(primitive.colors),
            origin,
        )

    def _draw_polylines(
        self, draw: ImageDraw.ImageDraw, primitive: PolylinePrimitive, transform: PixelTransform, origin: Int64Array
    ) -> None:
        starts, ends, polyline_indices = primitive.segments()
        self._fill_capsules(
            draw,
            transform.points(starts),
            transform.points(ends),
            primitive.thicknesses[polyline_indices] * transform.scale,
            self._inks(primitive.colors[polyline_indices]),
            origin,
        )

    def _draw_polygons(
        self, draw: ImageDraw.ImageDraw, primitive: PolygonPrimitive, transform: PixelTransform, origin: Int64Array
    ) -> None:
        scale: int = transform.scale
        for vertices, ink in zip(primitive.vertices, self._inks(primitive.colors), strict=True):
            points: Float64Array = transform.points(vertices)
            draw.polygon([(x, y) for x, y in (PixelGrid.round(points) - origin).tolist()], fill=ink)
            # A one-pixel stroke along the edges reaches the half pixel beyond them that the boundary pixels cover.
            self._fill_capsules(
                draw,
                points,
                np.roll(points, -1, axis=0),
                np.full(len(points), scale, dtype=np.int64),
                [ink] * len(points),
                origin,
            )

    def _draw_rectangles(
        self, draw: ImageDraw.ImageDraw, primitive: RectanglePrimitive, transform: PixelTransform, origin: Int64Array
    ) -> None:
        rectangles: Int64Array = transform.rectangles(primitive.rectangles) - np.concatenate([origin, origin])
        for (x_min, y_min, x_max, y_max), ink in zip(rectangles.tolist(), self._inks(primitive.colors), strict=True):
            draw.rectangle((x_min, y_min, x_max, y_max), fill=ink)

from collections.abc import Sequence
from dataclasses import dataclass
from typing import assert_never, override

import numpy as np
from array_type import Float32Array, Float64Array, Int64Array, UInt8Array
from PIL import Image, ImageDraw

from ...raster import AlphaCompositor, PixelRegion, PixelRounder, PixelTransform, TileGrid
from ...shapes import (
    DiscBatch,
    PolygonBatch,
    PolylineBatch,
    RectangleBatch,
    RingBatch,
    SegmentBatch,
    ShapeBatch,
)
from ..drawer import Drawer
from ..stroke_outline_builder import StrokeOutlineBuilder

type _Ink = tuple[int, int, int, int]

_TILE_SIZE: int = 512
"""Side in image pixels of the largest area drawn on one layer, which bounds the memory a layer takes."""

_BLOCK_SIZE: int = 64
"""
Side in image pixels of the blocks of a tile averaged and composited as a whole.

Smaller blocks follow sparse shapes more closely at a higher cost per block; the result is always the same.
"""


@dataclass(frozen=True)
class PillowDrawer(Drawer):
    """
    Backend drawing with Pillow's ``ImageDraw``, anti-aliased by supersampling.

    Pillow draws hard edges, so each call draws its shapes on a transparent layer ``supersampling`` times larger
    than the pixels they touch, averages every block of layer pixels back to one pixel, and composites the result
    over the target. Only the shapes are supersampled; the image itself is never resampled, and rectangles, which
    cover whole pixels, are never supersampled. Large areas are drawn tile by tile, so the memory a layer
    takes does not grow with the image; tiles no shape touches are skipped, and within a tile only the blocks of
    pixels that a shape touches are averaged and composited.

    Attributes
    ----------
    supersampling : int
        Layer pixels per image pixel along each axis; 1 draws hard edges, 4 gives 17 coverage levels per edge pixel.
        Time and memory grow with its square.

    Raises
    ------
    ValueError
        If ``supersampling`` is not in ``[1, 16]``.
    """

    supersampling: int = 4

    def __post_init__(self) -> None:
        if not 1 <= self.supersampling <= 16:
            raise ValueError(f"supersampling must be in [1, 16]. got {self.supersampling}")

    @override
    def _draw(self, target: UInt8Array, batches: Sequence[ShapeBatch], region: PixelRegion, opacity: float) -> None:
        # Rectangles cover whole pixels, so supersampling them would only cost time.
        is_pixel_exact: bool = all(isinstance(batch, RectangleBatch) for batch in batches)
        scale: int = 1 if is_pixel_exact else self.supersampling
        batch_regions: list[PixelRegion | None] = [batch.region() for batch in batches]
        item_regions: Int64Array = np.concatenate([batch.item_regions() for batch in batches])
        for y_start in range(region.y_start, region.y_stop, _TILE_SIZE):
            for x_start in range(region.x_start, region.x_stop, _TILE_SIZE):
                tile: PixelRegion = PixelRegion(
                    x_start=x_start,
                    y_start=y_start,
                    x_stop=min(x_start + _TILE_SIZE, region.x_stop),
                    y_stop=min(y_start + _TILE_SIZE, region.y_stop),
                )
                # Shapes only cover pixels inside their own regions, so blocks no region reaches stay untouched.
                grid: TileGrid = TileGrid(width=tile.width, height=tile.height, tile_size=_BLOCK_SIZE)
                offset: Int64Array = np.array([tile.x_start, tile.y_start] * 2, dtype=np.int64)
                blocks: list[PixelRegion] = grid.regions(grid.tiles_of_regions(item_regions - offset))
                touching: list[ShapeBatch] = [
                    batch
                    for batch, batch_region in zip(batches, batch_regions, strict=True)
                    if batch_region is not None and batch_region.intersects(tile)
                ]
                if touching and blocks:
                    self._draw_tile(target, touching, tile, blocks, scale, opacity)

    def _draw_tile(
        self,
        target: UInt8Array,
        batches: Sequence[ShapeBatch],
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
        for batch in batches:
            match batch:
                case DiscBatch():
                    self._draw_discs(draw, batch, transform, origin)
                case RingBatch():
                    self._draw_rings(draw, batch, transform, origin)
                case SegmentBatch():
                    self._draw_segments(draw, batch, transform, origin)
                case PolylineBatch():
                    self._draw_polylines(draw, batch, transform, origin)
                case PolygonBatch():
                    self._draw_polygons(draw, batch, transform, origin)
                case RectangleBatch():
                    self._draw_rectangles(draw, batch, transform, origin)
                case _:
                    assert_never(batch)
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
        lower: Int64Array = PixelRounder.round(centers - radii[:, np.newaxis]) - origin
        upper: Int64Array = PixelRounder.round(centers + radii[:, np.newaxis]) - origin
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
        outlines: Int64Array = (
            PixelRounder.round(StrokeOutlineBuilder.capsules(starts, ends, widths / 2.0 - 0.5)) - origin
        )
        is_hairline: list[bool] = (widths == 1).tolist()
        rounded_starts: list[list[int]] = (PixelRounder.round(starts) - origin).tolist()
        rounded_ends: list[list[int]] = (PixelRounder.round(ends) - origin).tolist()
        for index, ink in enumerate(inks):
            if is_hairline[index]:
                start: list[int] = rounded_starts[index]
                end: list[int] = rounded_ends[index]
                draw.line((start[0], start[1], end[0], end[1]), fill=ink, width=1)
            else:
                draw.polygon([(x, y) for x, y in outlines[index].tolist()], fill=ink)

    def _draw_discs(
        self, draw: ImageDraw.ImageDraw, batch: DiscBatch, transform: PixelTransform, origin: Int64Array
    ) -> None:
        scale: int = transform.scale
        radii: Float64Array = (batch.radii + 0.5) * scale - 0.5
        self._fill_discs(draw, transform.points(batch.centers), radii, self._inks(batch.colors), origin)

    def _draw_rings(
        self, draw: ImageDraw.ImageDraw, batch: RingBatch, transform: PixelTransform, origin: Int64Array
    ) -> None:
        scale: int = transform.scale
        centers: Float64Array = transform.points(batch.centers)
        outer_radii: Float64Array = (batch.radii + batch.thicknesses / 2.0) * scale - 0.5
        lower: Int64Array = PixelRounder.round(centers - outer_radii[:, np.newaxis]) - origin
        upper: Int64Array = PixelRounder.round(centers + outer_radii[:, np.newaxis]) - origin
        widths: list[int] = (batch.thicknesses * scale).tolist()
        for (x_min, y_min), (x_max, y_max), width, ink in zip(
            lower.tolist(), upper.tolist(), widths, self._inks(batch.colors), strict=True
        ):
            if x_max - x_min < 2 or y_max - y_min < 2:
                draw.rectangle((x_min, y_min, x_max, y_max), fill=ink)
            else:
                draw.ellipse((x_min, y_min, x_max, y_max), outline=ink, width=width)

    def _draw_segments(
        self, draw: ImageDraw.ImageDraw, batch: SegmentBatch, transform: PixelTransform, origin: Int64Array
    ) -> None:
        self._fill_capsules(
            draw,
            transform.points(batch.starts),
            transform.points(batch.ends),
            batch.thicknesses * transform.scale,
            self._inks(batch.colors),
            origin,
        )

    def _draw_polylines(
        self, draw: ImageDraw.ImageDraw, batch: PolylineBatch, transform: PixelTransform, origin: Int64Array
    ) -> None:
        starts, ends, polyline_indices = batch.segments()
        self._fill_capsules(
            draw,
            transform.points(starts),
            transform.points(ends),
            batch.thicknesses[polyline_indices] * transform.scale,
            self._inks(batch.colors[polyline_indices]),
            origin,
        )

    def _draw_polygons(
        self, draw: ImageDraw.ImageDraw, batch: PolygonBatch, transform: PixelTransform, origin: Int64Array
    ) -> None:
        scale: int = transform.scale
        for vertices, ink in zip(batch.vertices, self._inks(batch.colors), strict=True):
            points: Float64Array = transform.points(vertices)
            draw.polygon([(x, y) for x, y in (PixelRounder.round(points) - origin).tolist()], fill=ink)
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
        self, draw: ImageDraw.ImageDraw, batch: RectangleBatch, transform: PixelTransform, origin: Int64Array
    ) -> None:
        rectangles: Int64Array = transform.rectangles(batch.rectangles) - np.concatenate([origin, origin])
        for (x_min, y_min, x_max, y_max), ink in zip(rectangles.tolist(), self._inks(batch.colors), strict=True):
            draw.rectangle((x_min, y_min, x_max, y_max), fill=ink)

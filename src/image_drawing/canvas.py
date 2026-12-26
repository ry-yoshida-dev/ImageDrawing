from __future__ import annotations

from collections.abc import Generator, Sequence
from contextlib import contextmanager
from typing import Self, overload

import numpy as np
import numpy.typing as npt
from array_type import BoolArray, Float64Array, Int64Array, UInt8Array
from PIL import Image

from .backends import Drawer, PillowDrawer
from .images import ArrayImageAdapter, ChannelOrder, ImageAdapter, PILImageAdapter
from .inputs import ColorInput, CoordinateInput
from .layout import BoxOutline, LabelLayout
from .primitives import (
    DiscPrimitive,
    PolygonPrimitive,
    PolylinePrimitive,
    Primitive,
    RectanglePrimitive,
    RingPrimitive,
    SegmentPrimitive,
)
from .raster import AlphaCompositor, MaskContours, PixelGrid
from .styles import BoxStyle, LabelStyle, LineStyle, MaskStyle, PointStyle, PolygonStyle
from .text import TextBitmap
from .types import Colors


class Canvas[ImageT]:
    """
    Drawing surface over one image, rendered back to the kind of image it was opened from.

    Every ``draw_*`` method takes batched items with one style, optionally overridden per item, and returns the
    canvas so calls can be chained. Coordinates are in pixels with integer values at pixel centers; items with a
    NaN coordinate are skipped, which suits missing keypoints. Each call is one layer: overlapping items of one call
    replace each other and the call's opacity is applied once. The geometry rules shared by all backends are listed
    in :class:`~image_drawing.backends.Drawer`.

    Open canvases with :meth:`open`. The caller's image is never modified unless the canvas was opened with
    ``is_in_place``; then :meth:`render` writes the drawing into it.
    """

    def __init__(self, adapter: ImageAdapter[ImageT], drawer: Drawer) -> None:
        """
        Create a canvas over an adapted image.

        Parameters
        ----------
        adapter : ImageAdapter[ImageT]
            The caller's image and how to render back to it.
        drawer : Drawer
            Backend rasterizing the shapes.
        """
        self._adapter: ImageAdapter[ImageT] = adapter
        self._drawer: Drawer = drawer
        self._buffer: UInt8Array = adapter.open_buffer()
        self._channel_order: ChannelOrder = adapter.buffer_channel_order

    @overload
    @classmethod
    def open(
        cls,
        image: Image.Image,
        *,
        channel_order: None = None,
        drawer: Drawer | None = None,
        is_in_place: bool = False,
    ) -> Canvas[Image.Image]: ...

    @overload
    @classmethod
    def open(
        cls,
        image: UInt8Array,
        *,
        channel_order: ChannelOrder,
        drawer: Drawer | None = None,
        is_in_place: bool = False,
    ) -> Canvas[UInt8Array]: ...

    @classmethod
    def open(
        cls,
        image: Image.Image | UInt8Array,
        *,
        channel_order: ChannelOrder | None = None,
        drawer: Drawer | None = None,
        is_in_place: bool = False,
    ) -> Canvas[Image.Image] | Canvas[UInt8Array]:
        """
        Open a canvas over a PIL image or a NumPy array.

        Parameters
        ----------
        image : PIL.Image.Image | UInt8Array
            PIL image in mode ``RGB``, or ``uint8`` array of shape (H, W, 3).
        channel_order : ChannelOrder | None, optional
            Channel order of an array image; required for arrays and not accepted for PIL images, which are RGB.
        drawer : Drawer | None, optional
            Backend; None uses ``PillowDrawer()``.
        is_in_place : bool, optional
            Whether :meth:`render` writes the drawing into ``image`` instead of returning a new image.

        Returns
        -------
        Canvas[PIL.Image.Image] | Canvas[UInt8Array]
            Canvas rendering to the kind of ``image``.

        Raises
        ------
        TypeError
            If ``image`` is neither a PIL image nor a ``uint8`` array.
        ValueError
            If ``channel_order`` is missing for an array or given for a PIL image, or the image is not RGB with
            three channels.
        """
        backend: Drawer = PillowDrawer() if drawer is None else drawer
        if isinstance(image, Image.Image):
            if channel_order is not None:
                raise ValueError("channel_order applies to array images only; PIL images are RGB.")
            return Canvas(PILImageAdapter(image=image, is_in_place=is_in_place), backend)
        if channel_order is None:
            raise ValueError("channel_order is required for array images.")
        return Canvas(ArrayImageAdapter(image=image, channel_order=channel_order, is_in_place=is_in_place), backend)

    @property
    def width(self) -> int:
        """
        Image width in pixels.
        """
        return int(self._buffer.shape[1])

    @property
    def height(self) -> int:
        """
        Image height in pixels.
        """
        return int(self._buffer.shape[0])

    @property
    def drawer(self) -> Drawer:
        """
        Backend rasterizing the shapes.
        """
        return self._drawer

    def render(self) -> ImageT:
        """
        Return the drawing so far, as the kind of image the canvas was opened from.

        The canvas stays usable; later drawing does not change an image returned earlier unless the canvas draws in
        place.

        Returns
        -------
        ImageT
            The caller's image holding the drawing when opened in place, otherwise a new image.
        """
        return self._adapter.render(self._buffer)

    def draw_points(
        self,
        points: npt.ArrayLike,
        style: PointStyle = PointStyle(),
        *,
        colors: Colors | None = None,
        radii: npt.ArrayLike | None = None,
    ) -> Self:
        """
        Draw point markers.

        Parameters
        ----------
        points : numpy.typing.ArrayLike
            Centers as (x, y), shape (N, 2); points with NaN are skipped.
        style : PointStyle, optional
            Marker appearance.
        colors : Colors | None, optional
            Color of each point, overriding ``style.color``.
        radii : numpy.typing.ArrayLike | None, optional
            Radius of each point in pixels, shape (N,), overriding ``style.radius``.

        Returns
        -------
        Self
            This canvas.

        Raises
        ------
        TypeError
            If ``colors`` is an array whose dtype is not ``uint8``.
        ValueError
            If a shape is wrong, a coordinate is infinite or a radius is negative.
        """
        centers: Float64Array = CoordinateInput.points(points, "points")
        count: int = len(centers)
        item_colors: UInt8Array = ColorInput.per_item(colors, style.color, count, self._channel_order)
        item_radii: Float64Array = CoordinateInput.radii(radii, style.radius, count)
        is_kept: BoolArray = CoordinateInput.is_complete(centers)
        centers, item_colors, item_radii = centers[is_kept], item_colors[is_kept], item_radii[is_kept]
        kept_count: int = len(centers)
        primitives: list[Primitive] = []
        if style.is_filled:
            primitives.append(DiscPrimitive(centers=centers, radii=item_radii, colors=item_colors))
        else:
            primitives.append(
                RingPrimitive(
                    centers=centers,
                    radii=item_radii,
                    thicknesses=np.full(kept_count, style.thickness, dtype=np.int64),
                    colors=item_colors,
                )
            )
        if style.border_color is not None:
            # The border's outer edge meets the marker's outer edge, half a pixel beyond its radius.
            primitives.append(
                RingPrimitive(
                    centers=centers,
                    radii=np.maximum(item_radii + 0.5 - style.border_thickness / 2.0, 0.0),
                    thicknesses=np.full(kept_count, style.border_thickness, dtype=np.int64),
                    colors=np.tile(ColorInput.single(style.border_color, self._channel_order), (kept_count, 1)),
                )
            )
        self._drawer.draw(self._buffer, primitives, style.opacity)
        return self

    def draw_segments(
        self,
        starts: npt.ArrayLike,
        ends: npt.ArrayLike,
        style: LineStyle = LineStyle(),
        *,
        colors: Colors | None = None,
        thicknesses: npt.ArrayLike | None = None,
    ) -> Self:
        """
        Draw independent line segments, such as the edges of a skeleton.

        Parameters
        ----------
        starts : numpy.typing.ArrayLike
            First endpoints as (x, y), shape (N, 2).
        ends : numpy.typing.ArrayLike
            Second endpoints as (x, y), shape (N, 2); segments with a NaN endpoint are skipped.
        style : LineStyle, optional
            Stroke appearance.
        colors : Colors | None, optional
            Color of each segment, overriding ``style.color``.
        thicknesses : numpy.typing.ArrayLike | None, optional
            Integer width of each segment in pixels, shape (N,), overriding ``style.thickness``.

        Returns
        -------
        Self
            This canvas.

        Raises
        ------
        TypeError
            If ``colors`` is an array whose dtype is not ``uint8`` or ``thicknesses`` are not integers.
        ValueError
            If a shape is wrong, the endpoint counts differ, a coordinate is infinite or a thickness is not
            positive.
        """
        start_points: Float64Array = CoordinateInput.points(starts, "starts")
        end_points: Float64Array = CoordinateInput.points(ends, "ends")
        if len(start_points) != len(end_points):
            raise ValueError(f"starts and ends must have the same length. got {len(start_points)}, {len(end_points)}")
        count: int = len(start_points)
        item_colors: UInt8Array = ColorInput.per_item(colors, style.color, count, self._channel_order)
        item_thicknesses: Int64Array = CoordinateInput.thicknesses(thicknesses, style.thickness, count)
        is_kept: BoolArray = CoordinateInput.is_complete(start_points, end_points)
        primitive: SegmentPrimitive = SegmentPrimitive(
            starts=start_points[is_kept],
            ends=end_points[is_kept],
            thicknesses=item_thicknesses[is_kept],
            colors=item_colors[is_kept],
        )
        self._drawer.draw(self._buffer, [primitive], style.opacity)
        return self

    def draw_polylines(
        self,
        polylines: Sequence[npt.ArrayLike],
        style: LineStyle = LineStyle(),
        *,
        is_closed: bool = False,
        colors: Colors | None = None,
        thicknesses: npt.ArrayLike | None = None,
    ) -> Self:
        """
        Draw polylines, such as trajectories or contours.

        Parameters
        ----------
        polylines : Sequence[numpy.typing.ArrayLike]
            Vertices of each polyline as (x, y), each of shape (K, 2); vertices with NaN are left out, and a
            polyline left without vertices is skipped.
        style : LineStyle, optional
            Stroke appearance.
        is_closed : bool, optional
            Whether each polyline also joins its last vertex to its first.
        colors : Colors | None, optional
            Color of each polyline, overriding ``style.color``.
        thicknesses : numpy.typing.ArrayLike | None, optional
            Integer width of each polyline in pixels, shape (N,), overriding ``style.thickness``.

        Returns
        -------
        Self
            This canvas.

        Raises
        ------
        TypeError
            If ``colors`` is an array whose dtype is not ``uint8`` or ``thicknesses`` are not integers.
        ValueError
            If a shape is wrong, a coordinate is infinite or a thickness is not positive.
        """
        vertices: list[Float64Array] = [
            CoordinateInput.points(polyline, f"polylines[{index}]") for index, polyline in enumerate(polylines)
        ]
        count: int = len(vertices)
        item_colors: UInt8Array = ColorInput.per_item(colors, style.color, count, self._channel_order)
        item_thicknesses: Int64Array = CoordinateInput.thicknesses(thicknesses, style.thickness, count)
        kept_vertices: list[Float64Array] = [polyline[CoordinateInput.is_complete(polyline)] for polyline in vertices]
        is_kept: BoolArray = np.array([len(polyline) > 0 for polyline in kept_vertices], dtype=np.bool_).reshape(-1)
        primitive: PolylinePrimitive = PolylinePrimitive(
            vertices=tuple(polyline for polyline in kept_vertices if len(polyline) > 0),
            thicknesses=item_thicknesses[is_kept],
            colors=item_colors[is_kept],
            is_closed=is_closed,
        )
        self._drawer.draw(self._buffer, [primitive], style.opacity)
        return self

    def draw_boxes(
        self,
        boxes: npt.ArrayLike,
        style: BoxStyle = BoxStyle(),
        *,
        colors: Colors | None = None,
    ) -> Self:
        """
        Draw axis-aligned boxes with an optional translucent fill.

        Box edges are rounded to the nearest pixel and both are inclusive: the box (2, 3, 5, 7) spans columns 2 to 5
        and rows 3 to 7. Boxes look identical in every backend.

        Parameters
        ----------
        boxes : numpy.typing.ArrayLike
            Boxes as (x_min, y_min, x_max, y_max), shape (N, 4); boxes with NaN are skipped. Pass the ``value`` of
            a ``geometry.Boxes2D_XYXY`` directly.
        style : BoxStyle, optional
            Box appearance.
        colors : Colors | None, optional
            Color of each box, overriding ``style.color``.

        Returns
        -------
        Self
            This canvas.

        Raises
        ------
        TypeError
            If ``colors`` is an array whose dtype is not ``uint8``.
        ValueError
            If the shape is wrong, a coordinate is infinite or a box has a minimum above its maximum.
        """
        values: Float64Array = CoordinateInput.rows(boxes, 4, "boxes")
        item_colors: UInt8Array = ColorInput.per_item(colors, style.color, len(values), self._channel_order)
        is_kept: BoolArray = CoordinateInput.is_complete(values)
        values, item_colors = values[is_kept], item_colors[is_kept]
        if bool((values[:, 2] < values[:, 0]).any()) or bool((values[:, 3] < values[:, 1]).any()):
            raise ValueError("every box must have x_min <= x_max and y_min <= y_max.")
        pixels: Int64Array = PixelGrid.round(values)
        if style.fill_opacity > 0.0:
            fill_colors: UInt8Array = (
                item_colors
                if style.fill_color is None
                else np.tile(ColorInput.single(style.fill_color, self._channel_order), (len(pixels), 1))
            )
            self._drawer.draw(
                self._buffer, [RectanglePrimitive(rectangles=pixels, colors=fill_colors)], style.fill_opacity
            )
        if style.thickness > 0:
            bands, box_indices = BoxOutline.bands(pixels, style.thickness, style.alignment)
            self._drawer.draw(
                self._buffer, [RectanglePrimitive(rectangles=bands, colors=item_colors[box_indices])], style.opacity
            )
        return self

    def draw_polygons(
        self,
        polygons: Sequence[npt.ArrayLike],
        style: PolygonStyle = PolygonStyle(),
        *,
        colors: Colors | None = None,
    ) -> Self:
        """
        Draw simple polygons with an optional translucent fill and outline.

        Parameters
        ----------
        polygons : Sequence[numpy.typing.ArrayLike]
            Vertices of each polygon as (x, y), each of shape (K, 2); vertices with NaN are left out, and a polygon
            left with fewer than three vertices is skipped.
        style : PolygonStyle, optional
            Polygon appearance.
        colors : Colors | None, optional
            Color of each polygon, overriding ``style.color``.

        Returns
        -------
        Self
            This canvas.

        Raises
        ------
        TypeError
            If ``colors`` is an array whose dtype is not ``uint8``.
        ValueError
            If a shape is wrong or a coordinate is infinite.
        """
        vertices: list[Float64Array] = [
            CoordinateInput.points(polygon, f"polygons[{index}]") for index, polygon in enumerate(polygons)
        ]
        item_colors: UInt8Array = ColorInput.per_item(colors, style.color, len(vertices), self._channel_order)
        kept_vertices: list[Float64Array] = [polygon[CoordinateInput.is_complete(polygon)] for polygon in vertices]
        is_kept: BoolArray = np.array([len(polygon) >= 3 for polygon in kept_vertices], dtype=np.bool_).reshape(-1)
        shapes: tuple[Float64Array, ...] = tuple(polygon for polygon in kept_vertices if len(polygon) >= 3)
        kept_colors: UInt8Array = item_colors[is_kept]
        if style.fill_opacity > 0.0:
            fill_colors: UInt8Array = (
                kept_colors
                if style.fill_color is None
                else np.tile(ColorInput.single(style.fill_color, self._channel_order), (len(shapes), 1))
            )
            self._drawer.draw(self._buffer, [PolygonPrimitive(vertices=shapes, colors=fill_colors)], style.fill_opacity)
        if style.thickness > 0:
            outline: PolylinePrimitive = PolylinePrimitive(
                vertices=shapes,
                thicknesses=np.full(len(shapes), style.thickness, dtype=np.int64),
                colors=kept_colors,
                is_closed=True,
            )
            self._drawer.draw(self._buffer, [outline], style.opacity)
        return self

    def draw_masks(
        self,
        masks: npt.ArrayLike,
        style: MaskStyle = MaskStyle(),
        *,
        colors: Colors | None = None,
    ) -> Self:
        """
        Tint binary masks, later masks covering earlier ones, and optionally outline them.

        Each pixel is tinted once, by the last mask covering it, so overlapping masks never stack their opacity.
        Masks look identical in every backend except for their outlines' anti-aliasing.

        Parameters
        ----------
        masks : numpy.typing.ArrayLike
            Boolean masks of the image size, shape (N, H, W), or one mask of shape (H, W).
        style : MaskStyle, optional
            Mask appearance.
        colors : Colors | None, optional
            Color of each mask, overriding ``style.color``.

        Returns
        -------
        Self
            This canvas.

        Raises
        ------
        TypeError
            If ``masks`` is not boolean or ``colors`` is an array whose dtype is not ``uint8``.
        ValueError
            If the masks do not match the image size or the colors do not match the masks.
        """
        array: npt.NDArray[np.generic] = np.asarray(masks)
        if array.dtype != np.bool_:
            raise TypeError(f"masks must be boolean. got {array.dtype}")
        boolean: BoolArray = array.astype(np.bool_, copy=False)
        stacked: BoolArray = boolean[np.newaxis] if boolean.ndim == 2 else boolean
        if stacked.ndim != 3 or stacked.shape[1:] != (self.height, self.width):
            raise ValueError(f"masks must have shape (N, {self.height}, {self.width}). got {array.shape}")
        count: int = stacked.shape[0]
        item_colors: UInt8Array = ColorInput.per_item(colors, style.color, count, self._channel_order)
        if count == 0:
            return self
        if style.opacity > 0.0:
            is_covered: BoolArray = stacked.any(axis=0)
            topmost: Int64Array = (count - 1 - np.argmax(stacked[::-1], axis=0)).astype(np.int64)
            AlphaCompositor.blend_selected(self._buffer, is_covered, item_colors[topmost[is_covered]], style.opacity)
        if style.outline_thickness > 0:
            contours: list[Float64Array] = []
            contour_colors: list[UInt8Array] = []
            for index in range(count):
                mask_contours: list[Float64Array] = MaskContours.polylines(stacked[index])
                contours.extend(mask_contours)
                contour_colors.extend([item_colors[index]] * len(mask_contours))
            outline: PolylinePrimitive = PolylinePrimitive(
                vertices=tuple(contours),
                thicknesses=np.full(len(contours), style.outline_thickness, dtype=np.int64),
                colors=np.array(contour_colors, dtype=np.uint8).reshape(-1, 3),
                is_closed=True,
            )
            self._drawer.draw(self._buffer, [outline], 1.0)
        return self

    def draw_labels(
        self,
        texts: Sequence[str],
        anchors: npt.ArrayLike,
        style: LabelStyle = LabelStyle(),
        *,
        plate_colors: Colors | None = None,
        text_colors: Colors | None = None,
    ) -> Self:
        """
        Draw single-line text labels on background plates placed around anchor points.

        Plates are kept inside the image as ``style.placement`` describes. Text is rasterized by
        ``style.rasterizer`` and composited by the canvas itself, so labels look identical in every backend. Use
        :class:`~image_drawing.layout.BoxAnchor` to anchor labels to boxes.

        Parameters
        ----------
        texts : Sequence[str]
            Text of each label, without line breaks; empty texts are skipped.
        anchors : numpy.typing.ArrayLike
            Anchor of each label as (x, y), shape (N, 2); labels with a NaN anchor are skipped.
        style : LabelStyle, optional
            Label appearance.
        plate_colors : Colors | None, optional
            Plate color of each label, overriding ``style.plate_color``.
        text_colors : Colors | None, optional
            Text color of each label, overriding ``style.text_color``.

        Returns
        -------
        Self
            This canvas.

        Raises
        ------
        TypeError
            If a color array's dtype is not ``uint8``.
        ValueError
            If the counts differ, a shape is wrong, a coordinate is infinite, or the rasterizer rejects a text.
        """
        points: Float64Array = CoordinateInput.points(anchors, "anchors")
        if len(points) != len(texts):
            raise ValueError(f"texts and anchors must have the same length. got {len(texts)}, {len(points)}")
        count: int = len(texts)
        item_plate_colors: UInt8Array = ColorInput.per_item(plate_colors, style.plate_color, count, self._channel_order)
        item_text_colors: UInt8Array = ColorInput.per_item(text_colors, style.text_color, count, self._channel_order)
        outline_color: UInt8Array = ColorInput.single(style.text_outline_color, self._channel_order)
        indices: list[int] = [
            index
            for index, is_complete in enumerate(CoordinateInput.is_complete(points).tolist())
            if is_complete and texts[index]
        ]
        if not indices:
            return self
        bitmaps: list[TextBitmap] = [
            style.rasterizer.rasterize(texts[index], style.text_outline_width) for index in indices
        ]
        padding: Int64Array = np.array([style.horizontal_padding, style.vertical_padding], dtype=np.int64)
        sizes: Int64Array = np.array([[bitmap.width, bitmap.height] for bitmap in bitmaps], dtype=np.int64)
        plates: Int64Array = LabelLayout.plates(
            sizes + 2 * padding, points[indices], style.placement, self.width, self.height
        )
        if style.plate_opacity > 0.0:
            self._drawer.draw(
                self._buffer,
                [RectanglePrimitive(rectangles=plates, colors=item_plate_colors[indices])],
                style.plate_opacity,
            )
        origins: list[list[int]] = (plates[:, :2] + padding).tolist()
        for (x, y), bitmap, index in zip(origins, bitmaps, indices, strict=True):
            if bitmap.outline is not None:
                AlphaCompositor.composite_color(self._buffer, bitmap.outline, outline_color, x, y)
            AlphaCompositor.composite_color(self._buffer, bitmap.fill, item_text_colors[index], x, y)
        return self

    def blend_image(
        self,
        overlay: UInt8Array,
        *,
        channel_order: ChannelOrder,
        opacity: float,
        mask: npt.ArrayLike | None = None,
    ) -> Self:
        """
        Mix a whole image of the same size into the canvas, such as a heat map.

        Parameters
        ----------
        overlay : UInt8Array
            Image of shape (H, W, 3).
        channel_order : ChannelOrder
            Channel order of ``overlay``.
        opacity : float
            Weight of ``overlay`` in ``[0, 1]``.
        mask : numpy.typing.ArrayLike | None, optional
            Boolean mask of shape (H, W) limiting the pixels mixed, or None for all pixels.

        Returns
        -------
        Self
            This canvas.

        Raises
        ------
        TypeError
            If ``overlay`` is not ``uint8`` or ``mask`` is not boolean.
        ValueError
            If a shape does not match the image or ``opacity`` is outside ``[0, 1]``.
        """
        if overlay.dtype != np.uint8:
            raise TypeError(f"overlay must be a uint8 array. got {overlay.dtype}")
        if overlay.shape != self._buffer.shape:
            raise ValueError(f"overlay must have shape {self._buffer.shape}. got {overlay.shape}")
        if not 0.0 <= opacity <= 1.0:
            raise ValueError(f"opacity must be in [0, 1]. got {opacity}")
        ordered: UInt8Array = overlay if channel_order == self._channel_order else overlay[..., ::-1]
        if mask is None:
            AlphaCompositor.blend(self._buffer, ordered, opacity)
            return self
        raw_mask: npt.NDArray[np.generic] = np.asarray(mask)
        if raw_mask.dtype != np.bool_:
            raise TypeError(f"mask must be boolean. got {raw_mask.dtype}")
        is_selected: BoolArray = raw_mask.astype(np.bool_, copy=False)
        if is_selected.shape != (self.height, self.width):
            raise ValueError(f"mask must have shape ({self.height}, {self.width}). got {is_selected.shape}")
        AlphaCompositor.blend_selected(self._buffer, is_selected, ordered[is_selected], opacity)
        return self

    @contextmanager
    def layer(self, opacity: float) -> Generator[Canvas[UInt8Array]]:
        """
        Group several calls into one translucent layer.

        Everything drawn on the yielded canvas is mixed into this canvas with ``opacity`` once, on leaving the
        ``with`` block, so a skeleton's lines and points can be faded together without double blending where they
        overlap.

        Parameters
        ----------
        opacity : float
            Weight of the layer in ``[0, 1]``.

        Yields
        ------
        Canvas[UInt8Array]
            Canvas over a copy of the current drawing, with the same backend.

        Raises
        ------
        ValueError
            If ``opacity`` is outside ``[0, 1]``.
        """
        if not 0.0 <= opacity <= 1.0:
            raise ValueError(f"opacity must be in [0, 1]. got {opacity}")
        layer_canvas: Canvas[UInt8Array] = Canvas(
            ArrayImageAdapter(image=self._buffer.copy(), channel_order=self._channel_order, is_in_place=True),
            self._drawer,
        )
        yield layer_canvas
        AlphaCompositor.blend(self._buffer, layer_canvas.render(), opacity)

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
from .raster import AlphaCompositor, LayerBuffer, MaskContours, PixelGrid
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
        # Set on canvases yielded by layer(): their buffer is copied from the parent only where drawing happens.
        self._layer_buffer: LayerBuffer | None = None
        # Plates of the labels drawn so far, shared with layers, for labels placed later to avoid.
        self._label_plates: list[Int64Array] = []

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

    @property
    def label_plates(self) -> Int64Array:
        """
        Plates of the labels drawn so far on this canvas and its layers, as inclusive pixel bounds, shape (M, 4).

        Labels that avoid overlaps also avoid these plates.
        """
        return np.concatenate(self._label_plates).reshape(-1, 4) if self._label_plates else np.zeros((0, 4), np.int64)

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
        if self._layer_buffer is not None:
            self._layer_buffer.prepare_all()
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
        if style.border_thickness > 0:
            # The border's outer edge meets the marker's outer edge, half a pixel beyond its radius.
            primitives.append(
                RingPrimitive(
                    centers=centers,
                    radii=np.maximum(item_radii + 0.5 - style.border_thickness / 2.0, 0.0),
                    thicknesses=np.full(kept_count, style.border_thickness, dtype=np.int64),
                    colors=np.tile(ColorInput.single(style.border_color, self._channel_order), (kept_count, 1)),
                )
            )
        self._draw(primitives, style.opacity)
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
        self._draw([primitive], style.opacity)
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
        self._draw([primitive], style.opacity)
        return self

    def draw_boxes(
        self,
        boxes: npt.ArrayLike,
        style: BoxStyle = BoxStyle(),
        *,
        colors: Colors | None = None,
        thicknesses: npt.ArrayLike | None = None,
        opacities: npt.ArrayLike | None = None,
    ) -> Self:
        """
        Draw axis-aligned boxes, full outlines or corner brackets, with an optional translucent fill.

        Box edges are rounded to the nearest pixel and both are inclusive: the box (2, 3, 5, 7) spans columns 2 to 5
        and rows 3 to 7. Boxes look identical in every backend. :meth:`BoxStyle.outer_bounds` gives the bounds of
        the drawn outlines, for :meth:`draw_box_labels`.

        Boxes of equal opacity form one layer as in every call; with per-item ``opacities``, each run of consecutive
        boxes of equal opacity is one layer, fill under outline, drawn in item order, so later boxes still cover
        earlier ones.

        Parameters
        ----------
        boxes : numpy.typing.ArrayLike
            Boxes as (x_min, y_min, x_max, y_max), shape (N, 4); boxes with NaN are skipped. Pass the ``value`` of
            a ``geometry.Boxes2D_XYXY`` directly.
        style : BoxStyle, optional
            Box appearance.
        colors : Colors | None, optional
            Color of each box, overriding ``style.color``.
        thicknesses : numpy.typing.ArrayLike | None, optional
            Integer outline width of each box in pixels, shape (N,), overriding ``style.thickness``; 0 draws no
            outline around that box.
        opacities : numpy.typing.ArrayLike | None, optional
            Weight of each box in ``[0, 1]``, shape (N,), multiplying ``style.opacity`` and ``style.fill_opacity``,
            such as detection confidences.

        Returns
        -------
        Self
            This canvas.

        Raises
        ------
        TypeError
            If ``colors`` is an array whose dtype is not ``uint8`` or ``thicknesses`` are not integers.
        ValueError
            If a shape is wrong, a coordinate is infinite, a box has a minimum above its maximum, a thickness is not
            negative or an opacity is outside ``[0, 1]``.
        """
        values: Float64Array = CoordinateInput.rows(boxes, 4, "boxes")
        count: int = len(values)
        item_colors: UInt8Array = ColorInput.per_item(colors, style.color, count, self._channel_order)
        item_thicknesses: Int64Array = CoordinateInput.thicknesses(
            thicknesses, style.thickness, count, is_zero_allowed=True
        )
        item_opacities: Float64Array = CoordinateInput.opacities(opacities, count)
        is_kept: BoolArray = CoordinateInput.is_complete(values)
        values, item_colors = values[is_kept], item_colors[is_kept]
        item_thicknesses, item_opacities = item_thicknesses[is_kept], item_opacities[is_kept]
        if bool((values[:, 2] < values[:, 0]).any()) or bool((values[:, 3] < values[:, 1]).any()):
            raise ValueError("every box must have x_min <= x_max and y_min <= y_max.")
        pixels: Int64Array = PixelGrid.round(values)
        fill_colors: UInt8Array = (
            item_colors
            if style.is_filled_with_outline_color
            else np.tile(ColorInput.single(style.fill_color, self._channel_order), (len(pixels), 1))
        )
        for run in self._runs(item_opacities):
            weight: float = float(item_opacities[run.start])
            if style.fill_opacity * weight > 0.0:
                self._draw(
                    [RectanglePrimitive(rectangles=pixels[run], colors=fill_colors[run])], style.fill_opacity * weight
                )
            is_outlined: BoolArray = item_thicknesses[run] > 0
            if style.opacity * weight > 0.0 and bool(is_outlined.any()):
                bands, box_indices = BoxOutline.bands(
                    pixels[run][is_outlined],
                    item_thicknesses[run][is_outlined],
                    style.alignment,
                    style.shape,
                    style.corner_length,
                )
                outlined_colors: UInt8Array = item_colors[run][is_outlined]
                self._draw(
                    [RectanglePrimitive(rectangles=bands, colors=outlined_colors[box_indices])], style.opacity * weight
                )
        return self

    @staticmethod
    def _runs(keys: Float64Array) -> list[slice]:
        """
        Slices of consecutive items with equal keys, covering every item in order.
        """
        if len(keys) == 0:
            return []
        starts: list[int] = [0, *(np.flatnonzero(keys[1:] != keys[:-1]) + 1).tolist()]
        stops: list[int] = [*starts[1:], len(keys)]
        return [slice(start, stop) for start, stop in zip(starts, stops, strict=True)]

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
                if style.is_filled_with_outline_color
                else np.tile(ColorInput.single(style.fill_color, self._channel_order), (len(shapes), 1))
            )
            self._draw([PolygonPrimitive(vertices=shapes, colors=fill_colors)], style.fill_opacity)
        if style.thickness > 0:
            outline: PolylinePrimitive = PolylinePrimitive(
                vertices=shapes,
                thicknesses=np.full(len(shapes), style.thickness, dtype=np.int64),
                colors=kept_colors,
                is_closed=True,
            )
            self._draw([outline], style.opacity)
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
            if self._layer_buffer is not None:
                self._layer_buffer.prepare_mask(is_covered)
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
            self._draw([outline], 1.0)
        return self

    def draw_labels(
        self,
        texts: Sequence[str],
        anchors: npt.ArrayLike,
        style: LabelStyle = LabelStyle(),
        *,
        plate_colors: Colors | None = None,
        text_colors: Colors | None = None,
        priorities: npt.ArrayLike | None = None,
        text_sizes: npt.ArrayLike | None = None,
        paddings: npt.ArrayLike | None = None,
    ) -> Self:
        """
        Draw single-line text labels on background plates placed around anchor points.

        Plates are kept inside the image as ``style.placement`` describes, which also sets whether labels avoid
        covering each other and labels drawn earlier on this canvas. Text is rasterized by ``style.rasterizer`` and
        composited by the canvas itself, so labels look identical in every backend. To label boxes, prefer
        :meth:`draw_box_labels`, which can move labels to any corner of their box.

        Parameters
        ----------
        texts : Sequence[str]
            Text of each label, without line breaks; empty texts are skipped.
        anchors : numpy.typing.ArrayLike
            Anchor of each label as (x, y), shape (N, 2); labels with a NaN anchor are skipped.
        style : LabelStyle, optional
            Label appearance.
        plate_colors : Colors | None, optional
            Plate color of each label, overriding ``style.plate.color``.
        text_colors : Colors | None, optional
            Text color of each label, overriding ``style.text.color`` and ``style.contrast_text_color``.
        priorities : numpy.typing.ArrayLike | None, optional
            Priority of each label when avoiding overlaps, shape (N,), such as scores; higher ones are placed
            first, ties in input order. None places labels in input order.
        text_sizes : numpy.typing.ArrayLike | None, optional
            Positive integer text size of each label in pixels, shape (N,), measured as ``style.rasterizer``'s
            ``nominal_size``; each label is rasterized with ``style.rasterizer.resized(size)``, which keeps one
            rasterizer per size loaded. None uses ``style.rasterizer`` for every label.
        paddings : numpy.typing.ArrayLike | None, optional
            Non-negative integer (horizontal, vertical) plate padding of each label in pixels, shape (N, 2),
            overriding ``style.plate``'s paddings, such as paddings that scale with ``text_sizes``.

        Returns
        -------
        Self
            This canvas.

        Raises
        ------
        TypeError
            If a color array's dtype is not ``uint8``, or text sizes or paddings are not integers.
        ValueError
            If the counts differ, a shape is wrong, a coordinate is infinite, a priority is not finite, a text size
            is not positive, a padding is negative, or the rasterizer rejects a text.
        """
        points: Float64Array = CoordinateInput.points(anchors, "anchors")
        if len(points) != len(texts):
            raise ValueError(f"texts and anchors must have the same length. got {len(texts)}, {len(points)}")
        item_priorities: Float64Array | None = self._label_priorities(priorities, len(texts))
        item_plate_colors, item_text_colors = self._label_colors(style, plate_colors, text_colors, len(texts))
        item_paddings: Int64Array = self._label_paddings(paddings, style, len(texts))
        bitmaps_of: dict[int, TextBitmap] = self._label_bitmaps(
            texts, style, text_sizes, self._label_indices(texts, CoordinateInput.is_complete(points))
        )
        indices: list[int] = list(bitmaps_of)
        if not indices:
            return self
        bitmaps: list[TextBitmap] = list(bitmaps_of.values())
        plates: Int64Array = LabelLayout.plates(
            self._plate_sizes(bitmaps, item_paddings[indices]),
            points[indices],
            style.placement,
            self.width,
            self.height,
            priorities=None if item_priorities is None else item_priorities[indices],
            obstacles=self.label_plates,
        )
        self._paint_labels(
            bitmaps, plates, style, item_paddings[indices], item_plate_colors[indices], item_text_colors[indices]
        )
        return self

    def draw_box_labels(
        self,
        texts: Sequence[str],
        boxes: npt.ArrayLike,
        style: LabelStyle = LabelStyle(),
        *,
        plate_colors: Colors | None = None,
        text_colors: Colors | None = None,
        priorities: npt.ArrayLike | None = None,
        text_sizes: npt.ArrayLike | None = None,
        paddings: npt.ArrayLike | None = None,
    ) -> Self:
        """
        Draw single-line text labels on background plates placed around boxes, clear of each other.

        Each label takes one of the positions of ``style.box_placement``, by default the first that stays inside
        the image without covering another label or a label drawn earlier on this canvas. Box edges are rounded
        and inclusive as in :meth:`draw_boxes`. Text is rendered as in :meth:`draw_labels`.

        Parameters
        ----------
        texts : Sequence[str]
            Text of each label, without line breaks; empty texts are skipped.
        boxes : numpy.typing.ArrayLike
            Box of each label as (x_min, y_min, x_max, y_max), shape (N, 4), such as the outer bounds of the
            drawn outlines; labels with a NaN coordinate are skipped.
        style : LabelStyle, optional
            Label appearance; ``style.box_placement`` places the plates and ``style.placement`` is not used.
        plate_colors : Colors | None, optional
            Plate color of each label, overriding ``style.plate.color``.
        text_colors : Colors | None, optional
            Text color of each label, overriding ``style.text.color`` and ``style.contrast_text_color``.
        priorities : numpy.typing.ArrayLike | None, optional
            Priority of each label, shape (N,), such as scores or box areas; higher ones are placed first and so
            get the better positions, ties in input order. None places labels in input order. Labels of every size
            are placed together in this one order.
        text_sizes : numpy.typing.ArrayLike | None, optional
            Positive integer text size of each label in pixels, shape (N,), measured as ``style.rasterizer``'s
            ``nominal_size``; each label is rasterized with ``style.rasterizer.resized(size)``, which keeps one
            rasterizer per size loaded. None uses ``style.rasterizer`` for every label.
        paddings : numpy.typing.ArrayLike | None, optional
            Non-negative integer (horizontal, vertical) plate padding of each label in pixels, shape (N, 2),
            overriding ``style.plate``'s paddings, such as paddings that scale with ``text_sizes``.

        Returns
        -------
        Self
            This canvas.

        Raises
        ------
        TypeError
            If a color array's dtype is not ``uint8``, or text sizes or paddings are not integers.
        ValueError
            If the counts differ, a shape is wrong, a coordinate is infinite, a box has a minimum above its
            maximum, a priority is not finite, a text size is not positive, a padding is negative, or the
            rasterizer rejects a text.
        """
        values: Float64Array = CoordinateInput.rows(boxes, 4, "boxes")
        if len(values) != len(texts):
            raise ValueError(f"texts and boxes must have the same length. got {len(texts)}, {len(values)}")
        item_priorities: Float64Array | None = self._label_priorities(priorities, len(texts))
        item_plate_colors, item_text_colors = self._label_colors(style, plate_colors, text_colors, len(texts))
        is_complete: BoolArray = CoordinateInput.is_complete(values)
        complete: Float64Array = values[is_complete]
        if bool((complete[:, 2] < complete[:, 0]).any()) or bool((complete[:, 3] < complete[:, 1]).any()):
            raise ValueError("every box must have x_min <= x_max and y_min <= y_max.")
        item_paddings: Int64Array = self._label_paddings(paddings, style, len(texts))
        bitmaps_of: dict[int, TextBitmap] = self._label_bitmaps(
            texts, style, text_sizes, self._label_indices(texts, is_complete)
        )
        indices: list[int] = list(bitmaps_of)
        if not indices:
            return self
        bitmaps: list[TextBitmap] = list(bitmaps_of.values())
        plates: Int64Array = LabelLayout.box_plates(
            self._plate_sizes(bitmaps, item_paddings[indices]),
            values[indices],
            style.box_placement,
            self.width,
            self.height,
            priorities=None if item_priorities is None else item_priorities[indices],
            obstacles=self.label_plates,
        )
        self._paint_labels(
            bitmaps, plates, style, item_paddings[indices], item_plate_colors[indices], item_text_colors[indices]
        )
        return self

    @staticmethod
    def _label_indices(texts: Sequence[str], is_complete: BoolArray) -> list[int]:
        return [index for index, is_kept in enumerate(is_complete.tolist()) if is_kept and texts[index]]

    @staticmethod
    def _label_priorities(priorities: npt.ArrayLike | None, count: int) -> Float64Array | None:
        if priorities is None:
            return None
        values: Float64Array = np.asarray(priorities, dtype=np.float64)
        if values.shape != (count,):
            raise ValueError(f"priorities must have shape ({count},). got {values.shape}")
        if not bool(np.isfinite(values).all()):
            raise ValueError("priorities must be finite.")
        return values

    @staticmethod
    def _label_bitmaps(
        texts: Sequence[str], style: LabelStyle, text_sizes: npt.ArrayLike | None, indices: list[int]
    ) -> dict[int, TextBitmap]:
        """
        Text of each drawn label rasterized at its size, keyed by label index in drawing order.
        """
        count: int = len(texts)
        if text_sizes is None:
            return {index: style.rasterizer.rasterize(texts[index], style.text.outline_width) for index in indices}
        array: npt.NDArray[np.generic] = np.asarray(text_sizes)
        if array.shape != (count,):
            raise ValueError(f"text_sizes must have shape ({count},). got {array.shape}")
        if count > 0 and not np.issubdtype(array.dtype, np.integer):
            raise TypeError(f"text_sizes must be integers. got {array.dtype}")
        sizes: list[int] = array.astype(np.int64).tolist()
        if any(size < 1 for size in sizes):
            raise ValueError("text_sizes must be positive.")
        return {
            index: style.rasterizer.resized(sizes[index]).rasterize(texts[index], style.text.outline_width)
            for index in indices
        }

    @staticmethod
    def _label_paddings(paddings: npt.ArrayLike | None, style: LabelStyle, count: int) -> Int64Array:
        if paddings is None:
            default: Int64Array = np.array(
                [style.plate.horizontal_padding, style.plate.vertical_padding], dtype=np.int64
            )
            return np.tile(default, (count, 1))
        array: npt.NDArray[np.generic] = np.asarray(paddings)
        if array.shape != (count, 2):
            raise ValueError(f"paddings must have shape ({count}, 2). got {array.shape}")
        if count > 0 and not np.issubdtype(array.dtype, np.integer):
            raise TypeError(f"paddings must be integers. got {array.dtype}")
        values: Int64Array = array.astype(np.int64)
        if bool((values < 0).any()):
            raise ValueError("paddings must not be negative.")
        return values

    @staticmethod
    def _plate_sizes(bitmaps: list[TextBitmap], paddings: Int64Array) -> Int64Array:
        sizes: Int64Array = np.array([[bitmap.width, bitmap.height] for bitmap in bitmaps], dtype=np.int64)
        return (sizes + 2 * paddings).astype(np.int64)

    def _label_colors(
        self, style: LabelStyle, plate_colors: Colors | None, text_colors: Colors | None, count: int
    ) -> tuple[UInt8Array, UInt8Array]:
        """
        Plate and text color of every label of a call, in the buffer's channel order.
        """
        item_plate_colors: UInt8Array = ColorInput.per_item(plate_colors, style.plate.color, count, self._channel_order)
        if text_colors is None and style.contrast_text_color is not None:
            plate_rgb: UInt8Array = ColorInput.per_item(plate_colors, style.plate.color, count, ChannelOrder.RGB)
            text_rgb: UInt8Array = style.contrast_text_color.for_backgrounds(plate_rgb)
            return item_plate_colors, ColorInput.per_item(text_rgb, style.text.color, count, self._channel_order)
        return item_plate_colors, ColorInput.per_item(text_colors, style.text.color, count, self._channel_order)

    def _paint_labels(
        self,
        bitmaps: list[TextBitmap],
        plates: Int64Array,
        style: LabelStyle,
        paddings: Int64Array,
        plate_colors: UInt8Array,
        text_colors: UInt8Array,
    ) -> None:
        """
        Draw the plates and composite the text of placed labels, one color row per label.
        """
        outline_color: UInt8Array = ColorInput.single(style.text.outline_color, self._channel_order)
        if style.plate.opacity > 0.0:
            self._draw([RectanglePrimitive(rectangles=plates, colors=plate_colors)], style.plate.opacity)
        origins: Int64Array = (plates[:, :2] + paddings).astype(np.int64)
        if self._layer_buffer is not None:
            extents: Int64Array = np.array([[bitmap.width, bitmap.height] for bitmap in bitmaps], dtype=np.int64)
            self._layer_buffer.prepare_regions(np.concatenate([origins, origins + extents], axis=1))
        for (x, y), bitmap, text_color in zip(origins.tolist(), bitmaps, text_colors, strict=True):
            if bitmap.outline is not None:
                AlphaCompositor.composite_color(self._buffer, bitmap.outline, outline_color, x, y)
            AlphaCompositor.composite_color(self._buffer, bitmap.fill, text_color, x, y)
        self._label_plates.append(plates)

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
            if self._layer_buffer is not None:
                self._layer_buffer.prepare_all()
            AlphaCompositor.blend(self._buffer, ordered, opacity)
            return self
        raw_mask: npt.NDArray[np.generic] = np.asarray(mask)
        if raw_mask.dtype != np.bool_:
            raise TypeError(f"mask must be boolean. got {raw_mask.dtype}")
        is_selected: BoolArray = raw_mask.astype(np.bool_, copy=False)
        if is_selected.shape != (self.height, self.width):
            raise ValueError(f"mask must have shape ({self.height}, {self.width}). got {is_selected.shape}")
        if self._layer_buffer is not None:
            self._layer_buffer.prepare_mask(is_selected)
        AlphaCompositor.blend_selected(self._buffer, is_selected, ordered[is_selected], opacity)
        return self

    @contextmanager
    def layer(self, opacity: float, *, tile_size: int = 64) -> Generator[Canvas[UInt8Array]]:
        """
        Group several calls into one translucent layer.

        Everything drawn on the yielded canvas is mixed into this canvas with ``opacity`` once, on leaving the
        ``with`` block, so a skeleton's lines and points can be faded together without double blending where they
        overlap. The layer copies and mixes only the tiles that its drawing touches, so its cost grows with the
        drawn area rather than the image size; the result is the same as mixing a full copy. Tiles are copied when
        first drawn on, so leave this canvas alone until the block ends.

        Parameters
        ----------
        opacity : float
            Weight of the layer in ``[0, 1]``.
        tile_size : int, optional
            Side in pixels of the tiles the layer copies and mixes as a whole; smaller tiles follow sparse drawings
            more closely at a higher cost per tile.

        Yields
        ------
        Canvas[UInt8Array]
            Canvas over a copy of the current drawing, with the same backend; its :meth:`render` returns the whole
            copy.

        Raises
        ------
        ValueError
            If ``opacity`` is outside ``[0, 1]`` or ``tile_size`` is not positive.
        """
        if not 0.0 <= opacity <= 1.0:
            raise ValueError(f"opacity must be in [0, 1]. got {opacity}")
        if tile_size < 1:
            raise ValueError(f"tile_size must be positive. got {tile_size}")
        layer_buffer: LayerBuffer = LayerBuffer(self._buffer, tile_size, parent=self._layer_buffer)
        layer_canvas: Canvas[UInt8Array] = Canvas(
            ArrayImageAdapter(image=layer_buffer.buffer, channel_order=self._channel_order, is_in_place=True),
            self._drawer,
        )
        layer_canvas._layer_buffer = layer_buffer
        layer_canvas._label_plates = self._label_plates
        yield layer_canvas
        layer_buffer.composite(opacity)

    def _draw(self, primitives: Sequence[Primitive], opacity: float) -> None:
        """
        Draw shape batches as one layer, copying the touched tiles into a layer canvas first.
        """
        if self._layer_buffer is not None and opacity > 0.0:
            self._layer_buffer.prepare_regions(
                np.concatenate([primitive.item_regions() for primitive in primitives]).reshape(-1, 4)
            )
        self._drawer.draw(self._buffer, primitives, opacity)

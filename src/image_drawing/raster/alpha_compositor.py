import cv2
import numpy as np
from array_type import BoolArray, Float32Array, Float64Array, UInt8Array


class AlphaCompositor:
    """
    Alpha blending into ``uint8`` image buffers, rounding to the nearest value.

    Every method writes into the target array it receives, which may be a view of a larger buffer. Layers are mixed
    with OpenCV's ``blendLinear`` in single precision, the same way in every backend, so a result exactly halfway
    between two values may round either way.
    """

    @staticmethod
    def blend(target: UInt8Array, source: UInt8Array, opacity: float) -> None:
        """
        Mix a whole image into the target, ``target * (1 - opacity) + source * opacity``.

        Pixels where both images agree keep their value exactly.

        Parameters
        ----------
        target : UInt8Array
            Image updated in place, shape (H, W, 3).
        source : UInt8Array
            Image of the same shape.
        opacity : float
            Weight of ``source`` in ``[0, 1]``.
        """
        # Full coverage times the opacity is the opacity itself, so the weights are filled in directly.
        weights: Float32Array = np.full(target.shape[:2], opacity, dtype=np.float32)
        target[...] = cv2.blendLinear(
            np.ascontiguousarray(target), np.ascontiguousarray(source), np.float32(1.0) - weights, weights
        )

    @staticmethod
    def composite_layer(target: UInt8Array, colors: UInt8Array, coverage: Float32Array, opacity: float) -> None:
        """
        Composite a color layer with per-pixel coverage over the target.

        Pixels the layer does not cover keep their value exactly.

        Parameters
        ----------
        target : UInt8Array
            Image updated in place, shape (H, W, 3).
        colors : UInt8Array
            Layer colors, not premultiplied, shape (H, W, 3).
        coverage : Float32Array
            Layer coverage in ``[0, 1]``, shape (H, W).
        opacity : float
            Factor applied to the whole layer, in ``[0, 1]``.
        """
        weights: Float32Array = coverage * np.float32(opacity)
        target[...] = cv2.blendLinear(np.ascontiguousarray(target), colors, np.float32(1.0) - weights, weights)

    @staticmethod
    def composite_color(target: UInt8Array, alpha: UInt8Array, color: UInt8Array, x: int, y: int) -> None:
        """
        Paint one color through an alpha mask placed at a pixel offset, clipping it to the target.

        Parameters
        ----------
        target : UInt8Array
            Image updated in place, shape (H, W, 3).
        alpha : UInt8Array
            Coverage of the color, shape (h, w).
        color : UInt8Array
            Color in the channel order of ``target``, shape (3,).
        x : int
            Target column of the first mask column; may be negative.
        y : int
            Target row of the first mask row; may be negative.
        """
        x_start: int = max(x, 0)
        y_start: int = max(y, 0)
        x_stop: int = min(x + alpha.shape[1], target.shape[1])
        y_stop: int = min(y + alpha.shape[0], target.shape[0])
        if x_start >= x_stop or y_start >= y_stop:
            return
        weight: Float64Array = alpha[y_start - y : y_stop - y, x_start - x : x_stop - x, np.newaxis] / 255.0
        region: UInt8Array = target[y_start:y_stop, x_start:x_stop]
        mixed: Float64Array = region * (1.0 - weight) + color * weight
        region[...] = AlphaCompositor._to_uint8(mixed)

    @staticmethod
    def blend_selected(target: UInt8Array, is_selected: BoolArray, colors: UInt8Array, opacity: float) -> None:
        """
        Mix one color per selected pixel into the target.

        Parameters
        ----------
        target : UInt8Array
            Image updated in place, shape (H, W, 3).
        is_selected : BoolArray
            Pixels to update, shape (H, W).
        colors : UInt8Array
            Color of each selected pixel in row-major order, shape (K, 3) where K counts the selected pixels.
        opacity : float
            Weight of the colors in ``[0, 1]``.
        """
        mixed: Float64Array = target[is_selected] * (1.0 - opacity) + colors * opacity
        target[is_selected] = AlphaCompositor._to_uint8(mixed)

    @staticmethod
    def blend_masks(target: UInt8Array, masks: BoolArray, colors: UInt8Array, opacity: float) -> None:
        """
        Mix one color per mask into the target, mask after mask, rounding once at the end.

        Parameters
        ----------
        target : UInt8Array
            Image updated in place, shape (H, W, 3).
        masks : BoolArray
            Pixels each color is mixed into, in order, shape (N, H, W).
        colors : UInt8Array
            Color of each mask, shape (N, 3).
        opacity : float
            Weight of each color in ``[0, 1]`` over what the masks before it left.
        """
        is_covered: BoolArray = masks.any(axis=0)
        mixed: Float64Array = target[is_covered].astype(np.float64)
        for mask, color in zip(masks, colors, strict=True):
            is_selected: BoolArray = mask[is_covered]
            mixed[is_selected] = mixed[is_selected] * (1.0 - opacity) + color * opacity
        target[is_covered] = AlphaCompositor._to_uint8(mixed)

    @staticmethod
    def _to_uint8(values: Float64Array) -> UInt8Array:
        return np.rint(values).clip(0, 255).astype(np.uint8)

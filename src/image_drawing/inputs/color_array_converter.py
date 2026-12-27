from collections.abc import Sequence

import numpy as np
from array_type import UInt8Array
from color import ColorContainer, ColorType

from ..images import ChannelOrder
from ..types import Colors


class ColorArrayConverter:
    """
    Turns caller colors into ``uint8`` arrays in the channel order of a buffer.
    """

    @staticmethod
    def single(color: ColorContainer[ColorType], channel_order: ChannelOrder) -> UInt8Array:
        """
        One color; alpha is dropped.

        Parameters
        ----------
        color : ColorContainer[ColorType]
            Color in any representation.
        channel_order : ChannelOrder
            Channel order of the buffer.

        Returns
        -------
        UInt8Array
            The color, shape (3,).
        """
        rgb = color.to_rgb_int
        return ColorArrayConverter._ordered(np.array([rgb.r, rgb.g, rgb.b], dtype=np.uint8), channel_order)

    @staticmethod
    def per_item(
        colors: Colors | None, default: ColorContainer[ColorType], count: int, channel_order: ChannelOrder
    ) -> UInt8Array:
        """
        One color per item.

        Parameters
        ----------
        colors : Colors | None
            RGB ``uint8`` array of shape (N, 3) or one color container per item, or None to give every item
            ``default``.
        default : ColorContainer[ColorType]
            Color used when ``colors`` is None.
        count : int
            Number of items, N.
        channel_order : ChannelOrder
            Channel order of the buffer.

        Returns
        -------
        UInt8Array
            The colors, shape (N, 3).

        Raises
        ------
        TypeError
            If ``colors`` is an array whose dtype is not ``uint8``.
        ValueError
            If ``colors`` does not hold one color per item.
        """
        if colors is None:
            return np.tile(ColorArrayConverter.single(default, channel_order), (count, 1))
        if isinstance(colors, np.ndarray):
            if colors.dtype != np.uint8:
                raise TypeError(f"colors must be a uint8 array. got {colors.dtype}")
            if colors.shape != (count, 3):
                raise ValueError(f"colors must have shape ({count}, 3). got {colors.shape}")
            return ColorArrayConverter._ordered(np.ascontiguousarray(colors), channel_order)
        containers: Sequence[ColorContainer[ColorType]] = colors
        if len(containers) != count:
            raise ValueError(f"colors must hold {count} colors. got {len(containers)}")
        if count == 0:
            return np.zeros((0, 3), dtype=np.uint8)
        return np.stack([ColorArrayConverter.single(color, channel_order) for color in containers])

    @staticmethod
    def _ordered(rgb: UInt8Array, channel_order: ChannelOrder) -> UInt8Array:
        match channel_order:
            case ChannelOrder.RGB:
                return rgb
            case ChannelOrder.BGR:
                return np.ascontiguousarray(rgb[..., ::-1])

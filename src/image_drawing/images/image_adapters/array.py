from dataclasses import dataclass
from typing import override

import numpy as np
from array_type import UInt8Array

from ..channel_order import ChannelOrder
from ..image_adapter import ImageAdapter


@dataclass(frozen=True, eq=False)
class ArrayImageAdapter(ImageAdapter[UInt8Array]):
    """
    Adapter for a NumPy ``uint8`` image of shape (H, W, 3) in an explicit channel order.

    Attributes
    ----------
    image : UInt8Array
        The caller's image.
    channel_order : ChannelOrder
        Channel order of ``image``; the buffer keeps it, so no channel conversion happens.
    is_in_place : bool
        Whether drawing goes straight into ``image``. Otherwise ``image`` is never modified.

    Raises
    ------
    TypeError
        If the dtype of ``image`` is not ``uint8``.
    ValueError
        If ``image`` does not have shape (H, W, 3) with positive H and W, or drawing in place on an array that is
        read-only or not C-contiguous.
    """

    image: UInt8Array
    channel_order: ChannelOrder
    is_in_place: bool = False

    def __post_init__(self) -> None:
        if self.image.dtype != np.uint8:
            raise TypeError(f"image must be a uint8 array. got {self.image.dtype}")
        if self.image.ndim != 3 or self.image.shape[2] != 3 or self.image.shape[0] == 0 or self.image.shape[1] == 0:
            raise ValueError(f"image must have shape (H, W, 3) with positive H and W. got {self.image.shape}")
        if self.is_in_place and not (self.image.flags.writeable and self.image.flags.c_contiguous):
            raise ValueError("drawing in place needs a writable, C-contiguous image array.")

    @property
    @override
    def buffer_channel_order(self) -> ChannelOrder:
        return self.channel_order

    @override
    def open_buffer(self) -> UInt8Array:
        if self.is_in_place:
            return self.image
        return np.array(self.image, dtype=np.uint8, order="C", copy=True)

    @override
    def render(self, buffer: UInt8Array) -> UInt8Array:
        if not self.is_in_place:
            return buffer.copy()
        if buffer is not self.image:
            self.image[...] = buffer
        return self.image

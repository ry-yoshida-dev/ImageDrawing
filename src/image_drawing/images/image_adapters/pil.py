from dataclasses import dataclass
from typing import override

import numpy as np
from array_type import UInt8Array
from PIL import Image

from ..channel_order import ChannelOrder
from ..image_adapter import ImageAdapter


@dataclass(frozen=True, eq=False)
class PILImageAdapter(ImageAdapter[Image.Image]):
    """
    Adapter for a PIL image in mode ``RGB``.

    Attributes
    ----------
    image : PIL.Image.Image
        The caller's image.
    is_in_place : bool
        Whether :meth:`render` writes the drawing into ``image``. Otherwise ``image`` is never modified.

    Raises
    ------
    ValueError
        If the image mode is not ``RGB``; convert other modes with ``image.convert("RGB")`` first.
    """

    image: Image.Image
    is_in_place: bool = False

    def __post_init__(self) -> None:
        if self.image.mode != "RGB":
            raise ValueError(f"image mode must be RGB. got {self.image.mode}")

    @property
    @override
    def buffer_channel_order(self) -> ChannelOrder:
        return ChannelOrder.RGB

    @override
    def open_buffer(self) -> UInt8Array:
        return np.array(self.image, dtype=np.uint8, order="C", copy=True)

    @override
    def render(self, buffer: UInt8Array) -> Image.Image:
        drawing: Image.Image = Image.fromarray(buffer)
        if not self.is_in_place:
            return drawing
        self.image.paste(drawing)
        return self.image

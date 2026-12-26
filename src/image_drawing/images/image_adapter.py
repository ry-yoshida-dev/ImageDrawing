from abc import ABC, abstractmethod

from array_type import UInt8Array

from .channel_order import ChannelOrder


class ImageAdapter[ImageT](ABC):
    """
    Bridge between a caller's image and the NumPy buffer a canvas draws on.

    The buffer is a writable, C-contiguous ``uint8`` array of shape (H, W, 3) in :attr:`buffer_channel_order`.
    """

    @property
    @abstractmethod
    def buffer_channel_order(self) -> ChannelOrder:
        """
        Channel order of the buffer returned by :meth:`open_buffer`.

        Returns
        -------
        ChannelOrder
            Order of the buffer channels.
        """

    @abstractmethod
    def open_buffer(self) -> UInt8Array:
        """
        Create the buffer to draw on.

        Returns
        -------
        UInt8Array
            Writable, C-contiguous array of shape (H, W, 3); the caller's own memory when drawing in place allows it.
        """

    @abstractmethod
    def render(self, buffer: UInt8Array) -> ImageT:
        """
        Turn the buffer back into the kind of image the caller passed.

        Parameters
        ----------
        buffer : UInt8Array
            Buffer created by :meth:`open_buffer`, after drawing.

        Returns
        -------
        ImageT
            The caller's image holding the drawing when drawing in place, otherwise a new image that does not share
            memory with the buffer.
        """

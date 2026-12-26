from enum import Enum

from .backends import Drawer, OpenCVDrawer, PillowDrawer


class DrawingBackend(Enum):
    """
    Rendering backend, for choosing one by name; build the drawers directly to configure them.
    """

    PILLOW = "pillow"
    OPENCV = "opencv"

    def create_drawer(self) -> Drawer:
        """
        Create the backend's drawer with its default settings.

        Returns
        -------
        Drawer
            ``PillowDrawer()`` or ``OpenCVDrawer()``.
        """
        match self:
            case DrawingBackend.PILLOW:
                return PillowDrawer()
            case DrawingBackend.OPENCV:
                return OpenCVDrawer()

from dataclasses import dataclass

from ..backends import Drawer, OpenCVDrawer, PillowDrawer
from ..drawing_backend import DrawingBackend


@dataclass(frozen=True)
class DrawerConfig:
    """
    Backend choice and settings, for YAML or Hydra configs; the defaults build ``PillowDrawer()``.

    Attributes
    ----------
    backend : DrawingBackend
        Backend to build, written by value, such as ``"opencv"``.
    pillow : PillowDrawer
        Settings of the Pillow backend, written as a nested section of integers.
    opencv : OpenCVDrawer
        Settings of the OpenCV backend, written as a nested section, such as ``{"line_type": "antialiased"}``.
    """

    backend: DrawingBackend = DrawingBackend.PILLOW
    pillow: PillowDrawer = PillowDrawer()
    opencv: OpenCVDrawer = OpenCVDrawer()

    def build(self) -> Drawer:
        """
        Create the drawer of the chosen backend.

        Returns
        -------
        Drawer
            ``pillow`` or ``opencv``.
        """
        match self.backend:
            case DrawingBackend.PILLOW:
                return self.pillow
            case DrawingBackend.OPENCV:
                return self.opencv

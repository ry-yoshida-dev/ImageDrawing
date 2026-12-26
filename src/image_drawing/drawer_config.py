from dataclasses import dataclass

from .backends import Drawer, OpenCVDrawer, PillowDrawer
from .drawing_backend import DrawingBackend


@dataclass(frozen=True)
class DrawerConfig:
    """
    Backend choice and settings, for YAML or Hydra configs; the defaults build ``PillowDrawer()``.

    Attributes
    ----------
    backend : DrawingBackend
        Backend to build, written by value, such as ``"opencv"``.
    pillow : PillowDrawer
        Settings of the Pillow backend, written as a nested section, such as ``{"supersampling": 4}``; the OpenCV
        backend has none.
    """

    backend: DrawingBackend = DrawingBackend.PILLOW
    pillow: PillowDrawer = PillowDrawer()

    def build(self) -> Drawer:
        """
        Create the drawer of the chosen backend.

        Returns
        -------
        Drawer
            ``pillow`` or ``OpenCVDrawer()``.
        """
        match self.backend:
            case DrawingBackend.PILLOW:
                return self.pillow
            case DrawingBackend.OPENCV:
                return OpenCVDrawer()

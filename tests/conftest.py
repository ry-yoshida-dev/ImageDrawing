import numpy as np
import pytest
from array_type import UInt8Array

from image_drawing import Drawer, OpenCVDrawer, PillowDrawer


@pytest.fixture(params=["pillow", "opencv"])
def drawer(request: pytest.FixtureRequest) -> Drawer:
    """Return each backend with its default settings."""
    if request.param == "pillow":
        return PillowDrawer()
    return OpenCVDrawer()


@pytest.fixture
def noise_image() -> UInt8Array:
    """Return a textured RGB image, so that untouched pixels can be told apart from redrawn ones."""
    return np.random.default_rng(0).integers(0, 256, (48, 64, 3), dtype=np.uint8)


def blank(height: int = 61, width: int = 61) -> UInt8Array:
    """Return a black RGB image."""
    return np.zeros((height, width, 3), dtype=np.uint8)

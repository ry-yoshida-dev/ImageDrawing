import numpy as np
import pytest
from array_type import Float64Array
from dataclass_initializer import DataclassInitializer
from omegaconf import OmegaConf

from image_drawing import ReferenceLength, ScaledLength

WIDTHS: Float64Array = np.array([30.0, 80.0])
HEIGHTS: Float64Array = np.array([40.0, 60.0])


@pytest.mark.parametrize(
    ("reference", "expected"),
    [
        (ReferenceLength.IMAGE_DIAGONAL, [500.0, 500.0]),
        (ReferenceLength.IMAGE_SHORT_SIDE, [300.0, 300.0]),
        (ReferenceLength.IMAGE_LONG_SIDE, [400.0, 400.0]),
        (ReferenceLength.BOX_DIAGONAL, [50.0, 100.0]),
        (ReferenceLength.BOX_SHORT_SIDE, [30.0, 60.0]),
    ],
)
def test_reference_lengths(reference: ReferenceLength, expected: list[float]) -> None:
    np.testing.assert_allclose(reference.of_boxes(400, 300, WIDTHS, HEIGHTS), expected)
    if reference.is_per_box:
        with pytest.raises(ValueError, match="each box"):
            reference.of_image(400, 300)
    else:
        assert reference.of_image(400, 300) == expected[0]


def test_sizes_scale_with_the_image_and_are_clamped() -> None:
    length: ScaledLength = ScaledLength(ratio=0.01, minimum=3, maximum=12)
    assert [length.image_pixels(4 * scale, 3 * scale) for scale in (10, 100, 200, 1000)] == [3, 5, 10, 12]
    assert length.box_pixels(800, 600, WIDTHS, HEIGHTS).tolist() == [10, 10]


def test_sizes_follow_each_box() -> None:
    length: ScaledLength = ScaledLength(ratio=0.1, reference=ReferenceLength.BOX_SHORT_SIDE)
    assert length.box_pixels(400, 300, WIDTHS, HEIGHTS).tolist() == [3, 6]
    assert length.box_pixels(400, 300, np.zeros(0), np.zeros(0)).tolist() == []


def test_invalid_ranges_are_refused() -> None:
    with pytest.raises(ValueError, match="maximum"):
        ScaledLength(ratio=0.01, minimum=5, maximum=4)
    with pytest.raises(ValueError, match="negative"):
        ScaledLength(ratio=-0.01)


def test_a_section_builds_a_scaled_length() -> None:
    section: dict[str, object] = {"ratio": 0.012, "minimum": 2, "maximum": None, "reference": "box_short_side"}
    built: ScaledLength = DataclassInitializer.build(ScaledLength, OmegaConf.create(section))
    assert built == ScaledLength(ratio=0.012, minimum=2, reference=ReferenceLength.BOX_SHORT_SIDE)

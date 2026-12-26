import dataclasses
from collections.abc import Callable
from pathlib import Path

import pytest
from color import ColorContainer, ReadableTextColor
from color.container import Hex
from dataclass_initializer import DataclassInitializer
from dictconfig_handler import DictConfigHandler
from omegaconf import DictConfig, OmegaConf

from image_drawing import (
    BoxLabelPlacement,
    BoxShape,
    BoxStyle,
    DrawerConfig,
    FreeTypeTextRasterizer,
    HersheyFontFace,
    HersheyTextRasterizer,
    LabelOverlapAvoidance,
    LabelPlacement,
    LabelPlateStyle,
    LabelPositionRanks,
    LabelStyle,
    LabelStyleConfig,
    LabelTextStyle,
    LineStyle,
    MaskStyle,
    OpenCVDrawer,
    OpenCVLineType,
    PillowDrawer,
    PointStyle,
    PolygonStyle,
    StrokeAlignment,
    TextRasterizerConfig,
    VerticalAlignment,
)

_YAML = """
drawing:
  drawer:
    backend: opencv
    opencv: {line_type: eight_connected, block_size: 16}
  points: {color: {value: '#FF0000'}, radius: 4.5, border_color: {value: '#ffffff'}, border_thickness: 1}
  lines: {thickness: 3, opacity: 0.8}
  boxes:
    {alignment: inside, shape: corners, corner_length: 0.1, fill_opacity: 0.2, is_filled_with_outline_color: false,
    fill_color: {value: '#0000ff'}}
  polygons: {thickness: 0}
  masks: {color: {value: '#00ffff'}, outline_thickness: 1}
  labels:
    rasterizer: {kind: hershey, hershey: {height: 14, face: duplex}, is_freetype_fallback: true}
    is_text_color_by_contrast: true
    contrast_text_color: {dark: {value: '#000000'}, minimum_light_contrast: 4.5}
    text: {outline_width: 1}
    plate: {color: {value: '#202020'}, opacity: 0.85}
    placement: {vertical: top, avoidance: greedy}
    box_placement:
      ranks: {inside_top_left: 1, above_left: 2, above_right: null, inside_top_right: null,
              below_left: null, inside_bottom_left: null, below_right: null, inside_bottom_right: null}
      avoidance: iterated
      margin: 1
"""


def _handler() -> DictConfigHandler:
    root = OmegaConf.create(_YAML)
    assert isinstance(root, DictConfig)
    return DictConfigHandler(root)


def _normalized(value: object) -> object:
    """Return a dataclass as nested field tuples, colors as RGB integers, so equal styles compare equal."""
    if isinstance(value, ColorContainer):
        return value.to_rgb_int.value
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return (type(value).__name__, *(_normalized(getattr(value, field.name)) for field in dataclasses.fields(value)))
    return value


@pytest.mark.parametrize(
    ("build", "default"),
    [
        (lambda: LabelStyleConfig().build(), LabelStyle()),
        (lambda: TextRasterizerConfig().build(), FreeTypeTextRasterizer()),
        (lambda: DrawerConfig().build(), PillowDrawer()),
    ],
)
def test_config_defaults_build_the_runtime_defaults(build: Callable[[], object], default: object) -> None:
    assert _normalized(build()) == _normalized(default)


def test_styles_build_from_a_hydra_yaml_section() -> None:
    handler = _handler()
    points = handler.build_dataclass(PointStyle, "drawing.points")
    assert points == PointStyle(
        color=Hex(value="#FF0000"), radius=4.5, border_color=Hex(value="#ffffff"), border_thickness=1
    )
    lines = handler.build_dataclass(LineStyle, "drawing.lines")
    assert (lines.thickness, lines.opacity) == (3, 0.8)
    boxes = handler.build_dataclass(BoxStyle, "drawing.boxes")
    assert boxes.alignment is StrokeAlignment.INSIDE and not boxes.is_filled_with_outline_color
    assert (boxes.shape, boxes.corner_length) == (BoxShape.CORNERS, 0.1)
    assert boxes.fill_color == Hex(value="#0000ff")
    assert handler.build_dataclass(PolygonStyle, "drawing.polygons").thickness == 0
    masks = handler.build_dataclass(MaskStyle, "drawing.masks")
    assert (masks.color, masks.outline_thickness) == (Hex(value="#00ffff"), 1)


def test_drawer_builds_from_a_hydra_yaml_section() -> None:
    drawer = _handler().build_dataclass(DrawerConfig, "drawing.drawer").build()
    assert drawer == OpenCVDrawer(line_type=OpenCVLineType.EIGHT_CONNECTED, block_size=16)


def test_label_style_builds_from_a_hydra_yaml_section() -> None:
    style = _handler().build_dataclass(LabelStyleConfig, "drawing.labels").build()
    assert isinstance(style.rasterizer, HersheyTextRasterizer)
    assert (style.rasterizer.height, style.rasterizer.face) == (14, HersheyFontFace.DUPLEX)
    assert style.rasterizer.non_ascii_fallback == FreeTypeTextRasterizer()
    assert style.contrast_text_color is not None
    assert style.contrast_text_color == ReadableTextColor(dark=Hex(value="#000000"), minimum_light_contrast=4.5)
    assert style.text == LabelTextStyle(outline_width=1)
    assert style.plate == LabelPlateStyle(color=Hex(value="#202020"), opacity=0.85)
    assert style.placement == LabelPlacement(vertical=VerticalAlignment.TOP, avoidance=LabelOverlapAvoidance.GREEDY)
    assert style.box_placement == BoxLabelPlacement(
        ranks=LabelPositionRanks(
            inside_top_left=1,
            above_left=2,
            above_right=None,
            inside_top_right=None,
            below_left=None,
            inside_bottom_left=None,
            below_right=None,
            inside_bottom_right=None,
        ),
        avoidance=LabelOverlapAvoidance.ITERATED,
        margin=1,
    )


def test_freetype_font_path_is_a_string_in_configs(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        DataclassInitializer.build(TextRasterizerConfig, {"font_path": str(tmp_path / "missing.ttf")}).build()


def test_invalid_config_values_are_rejected() -> None:
    with pytest.raises(ValueError):
        DataclassInitializer.build(PointStyle, {"color": {"value": "green"}})
    with pytest.raises(ValueError):
        DataclassInitializer.build(BoxLabelPlacement, {"ranks": {"above_left": 1, "below_left": 1}})
    with pytest.raises(ValueError):
        DataclassInitializer.build(DrawerConfig, {"backend": "cairo"})
    with pytest.raises(TypeError):
        # DataclassInitializer is strict on purpose: an integer is not a float.
        DataclassInitializer.build(LineStyle, {"opacity": 1})

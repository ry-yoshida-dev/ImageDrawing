from importlib.resources import files
from importlib.resources.abc import Traversable

import pytest
from dataclass_initializer import DataclassInitializer
from omegaconf import DictConfig, OmegaConf

from image_drawing import (
    BoxStyle,
    DrawerConfig,
    DrawingBackend,
    FreeTypeTextRasterizer,
    HersheyTextRasterizer,
    LabelStyle,
    LabelStyleConfig,
    LineStyle,
    MaskStyle,
    OpenCVDrawer,
    PillowDrawer,
    PointStyle,
    PolygonStyle,
    TextRasterizerConfig,
    TextRasterizerKind,
)

_CONFIG: Traversable = files("image_drawing") / "config"

_EXPECTED: dict[str, object] = {
    "styles/point": PointStyle(),
    "styles/line": LineStyle(),
    "styles/box": BoxStyle(),
    "styles/polygon": PolygonStyle(),
    "styles/mask": MaskStyle(),
    "styles/label": LabelStyleConfig(),
    "text/freetype": TextRasterizerConfig(),
    "text/hershey": TextRasterizerConfig(kind=TextRasterizerKind.HERSHEY),
    "drawer/pillow": DrawerConfig(),
    "drawer/opencv": DrawerConfig(backend=DrawingBackend.OPENCV),
}


def _load(name: str) -> DictConfig:
    cfg = OmegaConf.create((_CONFIG / f"{name}.yaml").read_text())
    assert isinstance(cfg, DictConfig)
    return cfg


def test_every_preset_is_expected() -> None:
    presets = sorted(
        f"{group.name}/{preset.name.removesuffix('.yaml')}"
        for group in _CONFIG.iterdir()
        if group.is_dir()
        for preset in group.iterdir()
        if preset.name.endswith(".yaml")
    )
    assert presets == sorted(_EXPECTED)


@pytest.mark.parametrize("name", sorted(_EXPECTED))
def test_presets_hold_the_defaults(name: str) -> None:
    expected: object = _EXPECTED[name]
    assert DataclassInitializer.build(type(expected), _load(name)) == expected


def test_presets_build_the_runtime_defaults() -> None:
    label: LabelStyle = DataclassInitializer.build(LabelStyleConfig, _load("styles/label")).build()
    assert label == LabelStyle()
    assert DataclassInitializer.build(TextRasterizerConfig, _load("text/freetype")).build() == FreeTypeTextRasterizer()
    hershey = DataclassInitializer.build(TextRasterizerConfig, _load("text/hershey")).build()
    assert hershey == HersheyTextRasterizer()
    assert DataclassInitializer.build(DrawerConfig, _load("drawer/pillow")).build() == PillowDrawer()
    assert DataclassInitializer.build(DrawerConfig, _load("drawer/opencv")).build() == OpenCVDrawer()

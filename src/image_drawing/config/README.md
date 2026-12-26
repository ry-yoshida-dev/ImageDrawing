# config

## Overview

YAML presets holding every field at its default. `styles/` mirrors [styles/](../styles/README.md): the point, line, box,
polygon and mask presets build their styles directly, and the label preset builds `LabelStyleConfig`. `text/` holds
`TextRasterizerConfig` presets per rasterizer, and `drawer/` holds `DrawerConfig` presets per backend. Copy a preset
into an application config to change it.

## Components

| Component | Presets |
| --------- | ------- |
| [styles/](./styles) | `point`, `line`, `box`, `polygon`, `mask`, `label` |
| [text/](./text) | `freetype`, `hershey` |
| [drawer/](./drawer) | `pillow`, `opencv` |

## Examples

```python
from importlib.resources import files

from dataclass_initializer import DataclassInitializer
from omegaconf import OmegaConf

from image_drawing import BoxStyle

section = OmegaConf.create((files("image_drawing") / "config" / "styles" / "box.yaml").read_text())
box_style = DataclassInitializer.build(BoxStyle, section)
```

# configs

## Overview

The styles, label placement, text rasterizer and backend choice in plain values (hex color strings, enum values,
numbers), buildable from YAML or Hydra sections with `DataclassInitializer` or `DictConfigHandler`; `build()`
turns each into its runtime object. Every default builds the runtime object's default.

## Components

| Component | Description |
| --------- | ----------- |
| [point_style.py](./point_style.py) | `PointStyleConfig`: builds `PointStyle`. |
| [line_style.py](./line_style.py) | `LineStyleConfig`: builds `LineStyle`. |
| [box_style.py](./box_style.py) | `BoxStyleConfig`: builds `BoxStyle`. |
| [polygon_style.py](./polygon_style.py) | `PolygonStyleConfig`: builds `PolygonStyle`. |
| [mask_style.py](./mask_style.py) | `MaskStyleConfig`: builds `MaskStyle`. |
| [label_style.py](./label_style.py) | `LabelStyleConfig`: builds `LabelStyle` with its rasterizer, placements and contrast text color. |
| [box_label_placement.py](./box_label_placement.py) | `BoxLabelPlacementConfig`: builds `BoxLabelPlacement` from position values. |
| [text_rasterizer.py](./text_rasterizer.py) | `TextRasterizerConfig`: builds a FreeType or Hershey rasterizer. |
| [text_rasterizer_kind.py](./text_rasterizer_kind.py) | `TextRasterizerKind`: which rasterizer a config builds. |
| [drawer.py](./drawer.py) | `DrawerConfig`: backend choice and the settings of each backend. |

## Examples

```yaml
drawing:
  drawer: {backend: opencv, opencv: {block_size: 32}}
  label:
    rasterizer: {size: 20, font_path: /fonts/NotoSansCJK-Bold.ttc}
    is_text_color_by_contrast: true
    box_placement: {avoidance: iterated, positions: [above_left, inside_top_left]}
```

```python
handler = DictConfigHandler(cfg)
drawer = handler.build_dataclass(DrawerConfig, "drawing.drawer").build()
label_style = handler.build_dataclass(LabelStyleConfig, "drawing.label").build()
```

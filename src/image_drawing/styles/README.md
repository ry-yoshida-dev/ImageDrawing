# styles

## Overview

Frozen, validated style dataclasses with defaults, and the enums they use. All but `LabelStyle` build from YAML
or Hydra sections directly; `LabelStyle` builds through `LabelStyleConfig`.

## Components

| Component | Description |
| --------- | ----------- |
| [point_style.py](./point_style.py) | `PointStyle`: filled or outlined markers with an optional border. |
| [line_style.py](./line_style.py) | `LineStyle`: segments and polylines. |
| [box_shape.py](./box_shape.py) | `BoxShape`: full outline or corner brackets. |
| [box_style.py](./box_style.py) | `BoxStyle`: box outlines or corner brackets, translucent fills, and the outer bounds of the outlines. |
| [polygon_style.py](./polygon_style.py) | `PolygonStyle`: polygon outlines and translucent fills. |
| [mask_style.py](./mask_style.py) | `MaskStyle`: mask tints, how overlapping ones combine, and outlines. |
| [label_style.py](./label_style.py) | `LabelStyle`: rasterizer, text and plate styles, placements and contrast text color of labels. |
| [label_style_config.py](./label_style_config.py) | `LabelStyleConfig`: builds `LabelStyle` from YAML or Hydra configs, switching the contrast text color on. |
| [label_text_style.py](./label_text_style.py) | `LabelTextStyle`: label text color and glyph outline. |
| [label_plate_style.py](./label_plate_style.py) | `LabelPlateStyle`: label plate color, opacity and padding. |
| [label_placement.py](./label_placement.py) | `LabelPlacement`: plate alignment around a point, margin, flipping, clamping and overlap avoidance. |
| [box_label_placement.py](./box_label_placement.py) | `BoxLabelPlacement`: ranked plate positions around a box, overlap avoidance, margin and clamping. |
| [label_position.py](./label_position.py) | `LabelPosition`: places of a plate relative to its box, such as above-left or inside-top-right. |
| [label_position_ranks.py](./label_position_ranks.py) | `LabelPositionRanks`: preference rank of each box label position, or None to rule it out. |
| [label_overlap_avoidance.py](./label_overlap_avoidance.py) | `LabelOverlapAvoidance`: no avoidance, greedy, or greedy with improvement passes. |
| [horizontal_alignment.py](./horizontal_alignment.py) | `HorizontalAlignment`: part of a plate placed at its anchor horizontally. |
| [vertical_alignment.py](./vertical_alignment.py) | `VerticalAlignment`: part of a plate placed at its anchor vertically. |
| [stroke_alignment.py](./stroke_alignment.py) | `StrokeAlignment`: side of a box edge its outline is drawn on, and how far each thickness reaches outward. |
| [default_colors.py](./default_colors.py) | Default style colors. |

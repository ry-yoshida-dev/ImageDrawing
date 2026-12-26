# inputs

## Overview

Validation and normalization of the colors, coordinates and sizes callers pass to a canvas.

## Components

| Component | Description |
| --------- | ----------- |
| [color_input.py](./color_input.py) | `ColorInput`: single and per-item colors as `uint8` arrays in the buffer's channel order. |
| [coordinate_input.py](./coordinate_input.py) | `CoordinateInput`: coordinate shapes, NaN skipping, radii and integer thicknesses. |

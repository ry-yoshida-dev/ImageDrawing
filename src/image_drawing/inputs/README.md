# inputs

## Overview

Validation and normalization of the colors, coordinates and sizes callers pass to a canvas.

## Components

| Component | Description |
| --------- | ----------- |
| [color_array_converter.py](./color_array_converter.py) | `ColorArrayConverter`: single and per-item colors as `uint8` arrays in the buffer's channel order. |
| [coordinate_validator.py](./coordinate_validator.py) | `CoordinateValidator`: coordinate shapes, NaN skipping, radii and integer thicknesses. |

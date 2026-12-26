# drawers

## Overview

Implementations of `Drawer`.

## Components

| Component | Description |
| --------- | ----------- |
| [pillow.py](./pillow.py) | `PillowDrawer`: Pillow `ImageDraw` on supersampled, tiled layers limited to the touched blocks. |
| [opencv.py](./opencv.py) | `OpenCVDrawer`: OpenCV with sub-pixel coordinates, strokes filled to their exact width, and translucent calls limited to the touched blocks. |

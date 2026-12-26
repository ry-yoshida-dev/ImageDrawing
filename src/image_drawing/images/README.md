# images

## Overview

Channel order and the bridge between caller images and the buffer a canvas draws on.

## Components

| Component | Description |
| --------- | ----------- |
| [channel_order.py](./channel_order.py) | `ChannelOrder`: RGB or BGR. |
| [image_adapter.py](./image_adapter.py) | `ImageAdapter`: abstract bridge opening the drawing buffer and rendering it back. |
| [image_adapters/](./image_adapters/README.md) | Adapters for NumPy arrays and PIL images. |

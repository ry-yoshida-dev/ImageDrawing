# image_adapters

## Overview

Implementations of `ImageAdapter`.

## Components

| Component | Description |
| --------- | ----------- |
| [array.py](./array.py) | `ArrayImageAdapter`: `uint8` arrays of shape (H, W, 3) in an explicit channel order, optionally drawn in place. |
| [pil.py](./pil.py) | `PILImageAdapter`: PIL images in mode `RGB`, optionally written back in place. |

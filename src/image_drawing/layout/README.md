# layout

## Overview

Placement computations shared by every backend.

## Components

| Component | Description |
| --------- | ----------- |
| [box_outline_builder.py](./box_outline_builder.py) | `BoxOutlineBuilder`: box outlines and corner brackets as filled rectangles, per-box thickness, for each stroke alignment. |
| [label_placer.py](./label_placer.py) | `LabelPlacer`: plate positions around points or boxes, kept inside the image and clear of other labels. |
| [label_arranger.py](./label_arranger.py) | `LabelArranger`: chooses one candidate plate per label by overlap, shift into the image and preference. |

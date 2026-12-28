# Changelog

All notable changes are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/); before 1.0.0, a minor version may break
the API.

## [Unreleased]

## [0.5.0] - 2026-12-28

### Added

- `ScaledLength` and `ReferenceLength`: drawing sizes as ratios of the image or of each box, clamped to a pixel range, so
  that drawings look alike at every resolution. ObjectDetection and Segmentation had one each.

### Changed

- **Breaking:** `image_drawing.primitives` is now `image_drawing.shapes`, and `Primitive` and `*Primitive` are
  `ShapeBatch` and `*Batch`: each holds many shapes of one kind.

## [0.4.0] - 2026-12-28

### Changed

- **Breaking:** classes named like the data they compute are named after what they do, and their modules with them.
  Behavior is unchanged. `LabelStyle.contrast_text_color` takes `color.TextColorChooser`, the new name of
  `color.ReadableTextColor`; its YAML key is unchanged.

  | Before | After |
  |---|---|
  | `LabelLayout` | `LabelPlacer` |
  | `layout.BoxOutline` | `layout.BoxOutlineBuilder` |
  | `inputs.ColorInput` | `inputs.ColorArrayConverter` |
  | `inputs.CoordinateInput` | `inputs.CoordinateValidator` |
  | `raster.PixelGrid` | `raster.PixelRounder` |
  | `raster.MaskContours` | `raster.MaskContourExtractor` |
  | `backends.stroke_outline.StrokeOutline` | `backends.stroke_outline_builder.StrokeOutlineBuilder` |

## [0.3.0] - 2026-12-27

### Added

- `MaskStyle.is_overlap_blended` blends each mask of a `Canvas.draw_masks` call over the ones before it, so nested or
  overlapping regions all stay visible; by default the last mask covering a pixel still replaces the others.

### Changed

- **Breaking:** `FreeTypeTextRasterizer` is the only text rasterizer. It no longer derives from an abstract class, and
  builds directly from a YAML or Hydra section (`{size: 20, font_path: /fonts/font.ttc}`), as `font_path` also takes a
  string. `LabelStyle.rasterizer` and `LabelStyleConfig.rasterizer` hold one.
- `Canvas.layer` copies the whole image and mixes it back once; its results are unchanged.

### Removed

- **Breaking:** `Canvas.blend_image`.
- **Breaking:** `BoxAnchor`; label boxes with `Canvas.draw_box_labels` and `LabelPosition`.
- **Breaking:** The `tile_size` argument of `Canvas.layer`, and `LayerBuffer`, `TileGrid.empty`, `TileGrid.full`,
  `TileGrid.tiles_of_mask` and `PixelRegion.from_bounds` in `image_drawing.raster`.
- **Breaking:** `HersheyTextRasterizer`, `HersheyFontFace`, `TextRasterizerKind`, `TextRasterizerConfig`,
  `TextRasterizer` with its `nominal_size`, and the `text/hershey` preset. Rasterizer sections no longer take `kind`,
  `hershey` or `is_freetype_fallback`.
- **Breaking:** `OpenCVLineType` and `OpenCVDrawer.line_type`; OpenCV drawing is always anti-aliased.
- **Breaking:** The `tile_size` and `block_size` settings of `PillowDrawer` and `block_size` of `OpenCVDrawer`, now
  fixed. `OpenCVDrawer` has no settings left, so `DrawerConfig.opencv` is gone too.

## [0.2.0] - 2026-12-26

### Added

- `Canvas.draw_box_labels` and `Canvas.draw_labels` take `text_sizes=` (one text size per label) and `paddings=`
  (one (horizontal, vertical) plate padding per label). Labels of every size are rasterized with
  `style.rasterizer.resized(size)` and placed together in one layout pass, so priorities hold across sizes.
- `TextRasterizer.resized(size)` returns the same font at another size, cached per rasterizer and size with its font
  loaded, and `TextRasterizer.nominal_size` gives the size it takes (FreeType em height, Hershey capital height;
  a Hershey fallback is resized in proportion).
- `Canvas.draw_boxes` takes `thicknesses=` (one outline width per box, like the other shapes; 0 leaves a box
  unoutlined) and `opacities=`
  (one weight per box multiplying `style.opacity` and `style.fill_opacity`; each run of consecutive boxes of equal
  weight is one layer, drawn in item order).
- `BoxShape` (`RECTANGLE`, `CORNERS`) and `BoxStyle.shape` / `BoxStyle.corner_length` draw corner brackets instead of
  full outlines, pixel-exact in every backend and for every stroke alignment.
- `StrokeAlignment.outward(thicknesses)` gives how far each outline reaches beyond its box, and
  `BoxStyle.outer_bounds(boxes, thicknesses=...)` the bounds of the drawn outlines, to place labels flush with them.

### Changed

- `BoxOutline.bands` (in `image_drawing.layout`) takes one thickness per box as an array, plus the box shape and
  corner length, instead of one scalar thickness.
- `TextRasterizer` subclasses must implement `nominal_size` and `_resized`.

"""Paint classifications used by image-free inspection without asset reads."""

RASTER_PAINT = frozenset({"fill-image", "fill-imgmask"})
VISUAL_PAINT = RASTER_PAINT | {"fill-shade"}

"""Shared frame geometry (EPSG:3035 metres) and render size."""
W, H = 2160, 2700            # render size (2x of 1080x1350, the 4:5 feed format)
X0, X1 = 2_420_000, 6_240_000
Y1 = 5_800_000               # top
Y0 = Y1 - (X1 - X0) * H / W  # bottom
# countries with no plant-level data in the sources -> drawn darker
NODATA = {"RUS", "BLR", "TUR", "MAR", "DZA", "TUN", "LBY", "EGY", "SYR", "LBN", "ISR", "JOR", "GEO", "ARM",
          "AZE", "KAZ", "IRQ", "IRN", "PSX", "SAU", "AND", "MLT", "FRO"}

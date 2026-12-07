"""Sea-depth and relief master for the offshore wind map (EPSG:3035).  -> offshore/base.npz
Elevation and bathymetry: Mapzen/AWS Terrain Tiles (terrarium, zoom 6), already cached in data/raw/tiles.
"""
import math, os
import numpy as np
from PIL import Image
from pyproj import Transformer
from scipy import ndimage as ndi

Z = 6; TILES = "data/raw/tiles"
RES = 800.0                                    # metres per pixel
CX, CY = Transformer.from_crs(4326, 3035, always_xy=True).transform(4.3, 54.0)
X0, X1, Y0, Y1 = CX - 2_500_000, CX + 2_500_000, CY - 1_900_000, CY + 1_800_000
W, H = int((X1 - X0) / RES), int((Y1 - Y0) / RES)
inv = Transformer.from_crs(3035, 4326, always_xy=True)
XX, YY = np.meshgrid(X0 + (np.arange(W) + 0.5) * RES, Y1 - (np.arange(H) + 0.5) * RES)
lon, lat = inv.transform(XX, YY)
n = 2 ** Z
tx = (lon + 180) / 360 * n
ty = (1 - np.arcsinh(np.tan(np.radians(np.clip(lat, -85, 85)))) / math.pi) / 2 * n
tx0, tx1, ty0, ty1 = int(tx.min()), int(tx.max()), int(ty.min()), int(ty.max())
mos = np.zeros(((ty1 - ty0 + 1) * 256, (tx1 - tx0 + 1) * 256), np.float32); miss = 0
for x in range(tx0, tx1 + 1):
    for y in range(ty0, ty1 + 1):
        fn = f"{TILES}/{Z}_{x}_{y}.png"
        if not os.path.exists(fn):
            miss += 1; continue
        a = np.asarray(Image.open(fn).convert("RGB"), np.float32)
        mos[(y - ty0) * 256:(y - ty0 + 1) * 256, (x - tx0) * 256:(x - tx0 + 1) * 256] = a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768
print("tiles missing:", miss)
elev = ndi.map_coordinates(mos, [(ty - ty0) * 256 - 0.5, (tx - tx0) * 256 - 0.5], order=1, mode="nearest")
del mos
# sea: shallow shelves lighter
d = np.clip(-ndi.gaussian_filter(elev, 1.2), 0, None)
t = np.clip(d / 220.0, 0, 1) ** 0.55
sh, dp = np.array([22, 50, 70], np.float32), np.array([6, 10, 20], np.float32)
sea = sh * (1 - t[..., None]) + dp * t[..., None]
# land: soft hillshade
e = ndi.gaussian_filter(np.clip(elev, 0, None), 1.0)
gy, gx = np.gradient(e, RES)
az, alt = math.radians(315), math.radians(45)
slope = np.arctan(2.2 * np.hypot(gx, gy)); asp = np.arctan2(gy, -gx)
hs = np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - asp)
land = np.array([34, 36, 40], np.float32)[None, None, :] * (0.55 + 0.75 * np.clip(hs, 0, 1))[..., None]
np.savez_compressed("offshore/base.npz", sea=np.clip(sea, 0, 255).astype(np.uint8), land=np.clip(land, 0, 255).astype(np.uint8),
                    ext=np.array([X0, X1, Y0, Y1, RES]))
print(W, H, "depth at Dogger Bank / central North Sea / Norwegian trench:",
      [round(float(-elev[int((Y1 - y) / RES), int((x - X0) / RES)])) for x, y in
       [Transformer.from_crs(4326, 3035, always_xy=True).transform(*p) for p in [(2.3, 54.8), (3.0, 57.0), (5.0, 58.5)]]])

"""Dark shaded-relief world basemap in Equal Earth, for the reactor map.  -> world/base.npz"""
import io, os, sys, zipfile, math
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import requests
import shapefile
from PIL import Image, ImageDraw
from pyproj import Transformer
from scipy import ndimage as ndi

sys.path.insert(0, os.path.dirname(__file__))
from geo import W, MAP_H, PROJ, X0, X1, Y0, Y1

Z = 4
RAW = "data/raw"
TILES = f"{RAW}/tiles"
os.makedirs(TILES, exist_ok=True)
inv = Transformer.from_crs(PROJ, 4326, always_xy=True)
fwd = Transformer.from_crs(4326, PROJ, always_xy=True)
H = MAP_H
px = (X1 - X0) / W
XX, YY = np.meshgrid(X0 + (np.arange(W) + 0.5) * px, Y1 - (np.arange(H) + 0.5) * px)
lon, lat = inv.transform(XX, YY)
valid = np.isfinite(lon) & np.isfinite(lat)
# outside the projection's outline pyproj may still return numbers: test by round trip
bx, by = fwd.transform(np.where(valid, lon, 0), np.where(valid, lat, 0))
valid &= (np.abs(bx - XX) < px) & (np.abs(by - YY) < px)
lon = np.where(valid, lon, 0); lat = np.where(valid, lat, 0)

n = 2 ** Z
tx = (lon + 180) / 360 * n
ty = (1 - np.arcsinh(np.tan(np.radians(np.clip(lat, -85, 85)))) / math.pi) / 2 * n


def fetch(t):
    x, y = t
    fn = f"{TILES}/{Z}_{x}_{y}.png"
    if not os.path.exists(fn):
        r = requests.get(f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{Z}/{x}/{y}.png", timeout=30)
        r.raise_for_status()
        open(fn, "wb").write(r.content)
    return t, np.asarray(Image.open(fn).convert("RGB"), dtype=np.float32)


mos = np.zeros((n * 256, n * 256), np.float32)
with ThreadPoolExecutor(16) as ex:
    for (x, y), a in ex.map(fetch, [(x, y) for x in range(n) for y in range(n)]):
        mos[y * 256:(y + 1) * 256, x * 256:(x + 1) * 256] = a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768
elev = ndi.map_coordinates(mos, [ty * 256 - 0.5, tx * 256 - 0.5], order=1, mode="wrap")
del mos

SS = 2
z = zipfile.ZipFile(f"{RAW}/ne10.zip")
b0 = [f for f in z.namelist() if f.endswith(".shp")][0][:-4]
sf = shapefile.Reader(shp=io.BytesIO(z.read(b0 + ".shp")), dbf=io.BytesIO(z.read(b0 + ".dbf")), shx=io.BytesIO(z.read(b0 + ".shx")))
land = Image.new("L", (W * SS, H * SS), 0)
border = Image.new("L", (W * SS, H * SS), 0)
dl, db = ImageDraw.Draw(land), ImageDraw.Draw(border)
for sh in sf.iterShapes():
    pts = np.asarray(sh.points)
    parts = list(sh.parts) + [len(pts)]
    for i in range(len(parts) - 1):
        r = pts[parts[i]:parts[i + 1]]
        if len(r) < 3 or (np.ptp(r[:, 0]) < 0.15 and np.ptp(r[:, 1]) < 0.15):
            continue
        d = np.abs(np.diff(r, axis=0)).max(axis=1)
        if d.max() > 1.0:
            out = [r[:1]]
            for a, b, dd in zip(r[:-1], r[1:], d):
                k = max(1, int(dd / 0.5))
                out.append(a + (b - a) * (np.arange(1, k + 1) / k)[:, None])
            r = np.vstack(out)
        x, y = fwd.transform(r[:, 0], np.clip(r[:, 1], -89.9, 89.9))
        x = (np.asarray(x) - X0) / px * SS; y = (Y1 - np.asarray(y)) / px * SS
        if np.ptp(x) > 0.4 * W * SS:      # ring straddles the map seam
            continue
        xy = list(zip(x.tolist(), y.tolist()))
        dl.polygon(xy, fill=255)
        db.line(xy + xy[:1], fill=255, width=1)
down = lambda im: np.asarray(im.resize((W, H), Image.LANCZOS), dtype=np.float32) / 255
land, border = down(land) * valid, down(border) * valid
border *= ndi.minimum_filter(land, 5)

e = ndi.gaussian_filter(np.where(elev > 0, elev, 0), 0.7)
gy, gx = np.gradient(e, px)
zf = 26.0


def shade(az, alt):
    az, alt = np.radians(az), np.radians(alt)
    lx, ly, lz = np.sin(az) * np.cos(alt), np.cos(az) * np.cos(alt), np.sin(alt)
    nx, ny = -gx * zf, gy * zf
    return (nx * lx - ny * ly + lz) / np.sqrt(nx ** 2 + ny ** 2 + 1)


rel = 0.7 * shade(315, 45) + 0.3 * shade(270, 40) - (0.7 * np.sin(np.radians(45)) + 0.3 * np.sin(np.radians(40)))
hyp = np.clip(e / 4500, 0, 1) ** 0.7
ice = np.clip((np.abs(lat) - 60) / 25, 0, 1) * 0          # (kept neutral: no special ice tint)
L = np.clip(0.36 + 1.3 * rel + 0.22 * hyp, 0, 1)[..., None]
land_rgb = np.array([0.105, 0.098, 0.094]) + (np.array([0.215, 0.200, 0.186]) - np.array([0.105, 0.098, 0.094])) * L * 1.7
depth = np.clip(-elev / 6000, 0, 1)
sea_rgb = np.array([0.050, 0.068, 0.096]) + (np.array([0.028, 0.038, 0.058]) - np.array([0.050, 0.068, 0.096])) * (depth ** 0.6)[..., None]
rgb = sea_rgb * (1 - land[..., None]) + land_rgb * land[..., None]
rim = np.clip(ndi.gaussian_filter(land, 2.0) - land, 0, 1)
rgb += rim[..., None] * np.array([0.05, 0.065, 0.09])
rgb = rgb * (1 - 0.12 * border[..., None]) + 0.12 * border[..., None] * np.array([0.75, 0.72, 0.68])
BG = np.array([0.030, 0.038, 0.054])
edge = ndi.gaussian_filter(valid.astype(np.float32), 1.2)[..., None]
rgb = rgb * edge + BG * (1 - edge)
np.savez_compressed("world/base.npz", rgb=rgb.astype(np.float32))
Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8)).save("world/base_preview.png")
print("ok", rgb.shape)

"""Dark shaded-relief basemap of Europe in ETRS89-LAEA (EPSG:3035).

Elevation: Mapzen/AWS Terrain Tiles (terrarium).  Borders/lakes: Natural Earth 10m.
Output: data/base.npz  (rgb float32 HxWx3 in 0..1, land mask, data-coverage mask)
"""
import io, os, sys, zipfile, math
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import requests
import shapefile
from PIL import Image, ImageDraw, ImageFilter
from pyproj import Transformer
from scipy import ndimage as ndi

sys.path.insert(0, os.path.dirname(__file__))
from frame import W, H, X0, X1, Y0, Y1, NODATA, WIDE

Z = 6
FULL = os.environ.get("FULL") == "1"      # FULL=1: no "no data" shading for European countries (nuclear map)
ND = (NODATA - {"RUS", "BLR", "ARM", "GEO", "AZE"}) if FULL else NODATA
OUTF = ("data/base_full" if FULL else "data/base") + ("_wide" if WIDE else "") + ".npz"
RAW = "data/raw"
TILES = f"{RAW}/tiles"
os.makedirs(TILES, exist_ok=True)

inv = Transformer.from_crs(3035, 4326, always_xy=True)
fwd = Transformer.from_crs(4326, 3035, always_xy=True)

# ------------------------------------------------------------------ pixel grid -> lon/lat
px = (X1 - X0) / W
xs = X0 + (np.arange(W) + 0.5) * px
ys = Y1 - (np.arange(H) + 0.5) * px
XX, YY = np.meshgrid(xs, ys)
lon, lat = inv.transform(XX, YY)

# ------------------------------------------------------------------ DEM mosaic
n = 2 ** Z
tx = (lon + 180) / 360 * n
ty = (1 - np.arcsinh(np.tan(np.radians(np.clip(lat, -85, 85)))) / math.pi) / 2 * n
tx0, tx1 = int(np.floor(tx.min())), int(np.floor(tx.max()))
ty0, ty1 = int(np.floor(ty.min())), int(np.floor(ty.max()))


def fetch(t):
    x, y = t
    fn = f"{TILES}/{Z}_{x}_{y}.png"
    if not os.path.exists(fn):
        for _ in range(4):
            try:
                r = requests.get(f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{Z}/{x % n}/{y}.png", timeout=30)
                r.raise_for_status()
                open(fn, "wb").write(r.content)
                break
            except Exception as e:
                err = e
        else:
            raise err
    return t, np.asarray(Image.open(fn).convert("RGB"), dtype=np.float32)


tiles = [(x, y) for x in range(tx0, tx1 + 1) for y in range(ty0, ty1 + 1)]
print("tiles", len(tiles))
mos = np.zeros(((ty1 - ty0 + 1) * 256, (tx1 - tx0 + 1) * 256), np.float32)
with ThreadPoolExecutor(16) as ex:
    for (x, y), a in ex.map(fetch, tiles):
        mos[(y - ty0) * 256:(y - ty0 + 1) * 256, (x - tx0) * 256:(x - tx0 + 1) * 256] = \
            a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768
elev = ndi.map_coordinates(mos, [(ty - ty0) * 256 - 0.5, (tx - tx0) * 256 - 0.5], order=1, mode="nearest")
del mos

# ------------------------------------------------------------------ vector masks (2x supersampled)
SS = 2


def to_px(lo, la):
    x, y = fwd.transform(lo, la)
    return (np.asarray(x) - X0) / px * SS, (Y1 - np.asarray(y)) / px * SS


def read_shp(zipname):
    z = zipfile.ZipFile(zipname)
    base = [f for f in z.namelist() if f.endswith(".shp")][0][:-4]
    return shapefile.Reader(shp=io.BytesIO(z.read(base + ".shp")), dbf=io.BytesIO(z.read(base + ".dbf")),
                            shx=io.BytesIO(z.read(base + ".shx")))


def rings(shape):
    pts = np.asarray(shape.points)
    parts = list(shape.parts) + [len(pts)]
    for i in range(len(parts) - 1):
        r = pts[parts[i]:parts[i + 1]]
        if len(r) < 3:
            continue
        # densify long segments so straight lon/lat edges curve correctly
        d = np.abs(np.diff(r, axis=0)).max(axis=1)
        if d.max() > 0.5:
            out = [r[:1]]
            for a, b, dd in zip(r[:-1], r[1:], d):
                k = max(1, int(dd / 0.25))
                out.append(a + (b - a) * (np.arange(1, k + 1) / k)[:, None])
            r = np.vstack(out)
        yield r


land = Image.new("L", (W * SS, H * SS), 0)
nodata = Image.new("L", (W * SS, H * SS), 0)
border = Image.new("L", (W * SS, H * SS), 0)
dl, dn, db = ImageDraw.Draw(land), ImageDraw.Draw(nodata), ImageDraw.Draw(border)
bbox = (lon.min() - 2, lat.min() - 2, lon.max() + 2, lat.max() + 2)
sf = read_shp(f"{RAW}/ne10.zip")
names = [f[0] for f in sf.fields[1:]]
for sr in sf.iterShapeRecords():
    b = sr.shape.bbox
    if b[2] < bbox[0] or b[0] > bbox[2] or b[3] < bbox[1] or b[1] > bbox[3]:
        continue
    rec = dict(zip(names, sr.record))
    nd = rec["ADM0_A3"] in ND or rec["CONTINENT"] not in ("Europe",)
    if rec["ADM0_A3"] in ("CYP", "CYN", "GRL"):
        nd = True
    if rec["ADM0_A3"] == "ISL" or (FULL and rec["ADM0_A3"] in ("ARM", "GEO", "AZE", "KAZ")):
        nd = False
    for r in rings(sr.shape):
        if r[:, 0].max() < bbox[0] or r[:, 0].min() > bbox[2] or r[:, 1].max() < bbox[1] or r[:, 1].min() > bbox[3]:
            continue
        x, y = to_px(r[:, 0], np.clip(r[:, 1], -89, 89))
        xy = list(zip(x.tolist(), y.tolist()))
        dl.polygon(xy, fill=255)
        if nd:
            dn.polygon(xy, fill=255)
        db.line(xy + xy[:1], fill=255, width=SS)
lk = read_shp(f"{RAW}/lakes.zip")
lnames = [f[0] for f in lk.fields[1:]]
for sr in lk.iterShapeRecords():
    b = sr.shape.bbox
    if b[2] < bbox[0] or b[0] > bbox[2] or b[3] < bbox[1] or b[1] > bbox[3]:
        continue
    if dict(zip(lnames, sr.record)).get("scalerank", 9) > 5:
        continue
    for i, r in enumerate(rings(sr.shape)):
        x, y = to_px(r[:, 0], r[:, 1])
        dl.polygon(list(zip(x.tolist(), y.tolist())), fill=0 if i == 0 else 255)


def down(im):
    return np.asarray(im.resize((W, H), Image.LANCZOS), dtype=np.float32) / 255


land, nodata, border = down(land), down(nodata), down(border)
border *= ndi.minimum_filter(land, 5)  # keep only land borders, drop coastlines

# ------------------------------------------------------------------ shading
e = np.where(elev > 0, elev, 0)
e = ndi.gaussian_filter(e, 0.6)
gy, gx = np.gradient(e, px)
zf = 9.0


def shade(az, alt):
    az, alt = np.radians(az), np.radians(alt)
    lx, ly, lz = np.sin(az) * np.cos(alt), np.cos(az) * np.cos(alt), np.sin(alt)
    nx, ny, nz = -gx * zf, gy * zf, 1.0   # image y runs south, so gy already points "down"
    return (nx * lx + ny * ly * -1 + nz * lz) / np.sqrt(nx ** 2 + ny ** 2 + 1)


hs = 0.6 * shade(315, 45) + 0.25 * shade(270, 40) + 0.15 * shade(0, 50)
flat = 0.6 * np.sin(np.radians(45)) + 0.25 * np.sin(np.radians(40)) + 0.15 * np.sin(np.radians(50))
rel = hs - flat                                   # 0 on flat ground, + lit, - shadow
hyp = np.clip(e / 2600, 0, 1) ** 0.7              # gentle hypsometric lift for mountains

land_lo = np.array([0.105, 0.098, 0.094])
land_hi = np.array([0.215, 0.200, 0.186])
L = np.clip(0.36 + 1.5 * rel + 0.22 * hyp, 0, 1)[..., None]
land_rgb = land_lo + (land_hi - land_lo) * L * 1.7
# countries without data: cooler and darker so they read as "outside the dataset"
nd_rgb = (land_rgb * 0.52 + np.array([0.012, 0.016, 0.024]))

depth = np.clip(-elev / 4500, 0, 1)
sea_shallow = np.array([0.050, 0.068, 0.096])
sea_deep = np.array([0.028, 0.038, 0.058])
sea_rgb = sea_shallow + (sea_deep - sea_shallow) * (depth ** 0.6)[..., None]

rgb = sea_rgb * (1 - land[..., None]) + land_rgb * land[..., None]
rgb = rgb * (1 - nodata[..., None]) + (sea_rgb * (1 - land[..., None]) + nd_rgb * land[..., None]) * nodata[..., None]
# coastline: faint light rim just outside the land
rim = np.clip(ndi.gaussian_filter(land, 2.2) - land, 0, 1)
rgb += rim[..., None] * np.array([0.05, 0.065, 0.09])
# borders
bd = border * (1 - 0.45 * nodata)
rgb = rgb * (1 - 0.16 * bd[..., None]) + 0.16 * bd[..., None] * np.array([0.75, 0.72, 0.68])

np.savez_compressed(OUTF, rgb=rgb.astype(np.float32), land=land.astype(np.float32),
                    nodata=nodata.astype(np.float32))
Image.fromarray((np.clip(rgb, 0, 1) ** (1 / 1.0) * 255).astype(np.uint8)).save("data/base_preview.png")
print("ok", rgb.shape, rgb.mean())

"""Offshore wind in Europe, 1991-2025: a camera tour of the main wind farms.
Usage: render.py info | still <seconds> <png> | range <f0> <f1> <raw>
Env: LAYOUT=wide (16:9; default is 4:5), PACE (e.g. 1.8 for the long cut: longer holds, more labels), HANDLE.
"""
import io, os, re, sys, zipfile, math, hashlib
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFont
from pyproj import Transformer
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
WIDE = os.environ.get("LAYOUT") == "wide"
HANDLE = os.environ.get("HANDLE", "")
FPS = 30
if WIDE:
    CW, CH, SC, WSCALE = 2560, 1440, 1440 / 1080, 2.0
else:
    CW, CH, SC, WSCALE = 2160, 2700, 2.0, 1.0
P = lambda v: int(round(v * SC))
NAME = "offshore_wind" + ("_wide" if WIDE else "") + ("_long" if float(os.environ.get("PACE", "1")) > 1.3 else "") + ("_narrated" if os.environ.get("NARR") else "")
fwd = Transformer.from_crs(4326, 3035, always_xy=True)

# ---------------------------------------------------------------- farms
F = pd.read_csv(f"{HERE}/farms.csv")
F["x"], F["y"] = fwd.transform(F.lon.values, F.lat.values)
F["closed"] = F.closed.fillna(9999)
F["lead"] = F.owner.map(lambda v: re.split(r" & |, | \(", v)[0])    # first-named owner, used for the ranking only
LEADS = list(F[F.closed > 2025.99].groupby("lead").mw.sum().sort_values(ascending=False).index[:6])
t = []
for y, g in F.groupby(np.floor(F.year)):               # spread whole-year dates over the first part of the year
    k = 0; n = (g.year == y).sum()
    for i, r in g.iterrows():
        if r.year != y:
            t.append((i, r.year)); continue
        t.append((i, y + 0.05 + 0.55 * (k + 0.5) / n)); k += 1
F["t"] = pd.Series(dict(t))
CNAME = {"UK": "United Kingdom", "DE": "Germany", "NL": "Netherlands", "DK": "Denmark", "BE": "Belgium", "FR": "France"}
COL_FIX, COL_FLOAT, COL_OWN = (70, 228, 208), (255, 196, 84), (150, 200, 255)


def layout(r):
    """Illustrative turbine positions: a hex grid at about 5.5 MW per square km."""
    n = int(r.turbines); area = max(r.mw / 5.5, 0.6) * 1e6
    s = math.sqrt(area / n / 0.866)
    R = math.sqrt(area / math.pi) * 1.25
    ang = int(hashlib.md5(r["name"].encode()).hexdigest()[:4], 16) / 65535 * math.pi
    pts = []
    m = int(R / s) + 3
    for i in range(-m, m + 1):
        for j in range(-m, m + 1):
            x = (i + 0.5 * (j % 2)) * s; y = j * s * 0.866
            pts.append((x * x + y * y, x, y))
    pts.sort(); pts = np.array([(p[1], p[2]) for p in pts[:n]])
    c, s_ = math.cos(ang), math.sin(ang)
    return pts @ np.array([[c, -s_], [s_, c]]) + np.array([r.x, r.y]), float(np.sqrt((pts ** 2).sum(1)).max() + s / 2)


TURB = {}; FR = {}
for i, r in F.iterrows():
    TURB[i], FR[i] = layout(r)

# ---------------------------------------------------------------- scenes: (seconds held, year0, year1, lon, lat, width km, caption, featured)
SCENES = [
    (5.5, 1991.0, 2001.6, 11.25, 55.45, 430, "1991: Vindeby, Denmark. Eleven turbines, 5 MW: the first offshore wind farm in the world", ["Vindeby", "Tunø Knob", "Middelgrunden"]),
    (5.0, 2001.6, 2004.0, 9.9, 55.35, 580, "2002: Horns Rev 1. Eighty turbines in the open North Sea, the first at power-station scale", ["Horns Rev 1", "Nysted"]),
    (8.0, 2004.0, 2012.2, 0.3, 52.95, 900, "Britain follows. By 2012 it has more offshore wind than every other country combined", []),
    (5.5, 2012.2, 2013.7, 1.75, 51.72, 260, "2013: London Array, 630 MW. The largest in the world for the next five years", ["London Array", "Greater Gabbard", "Thanet"]),
    (8.0, 2013.7, 2017.65, 6.85, 54.5, 340, "Germany builds far out: up to 100 km from shore, in water 40 metres deep", ["BARD Offshore 1", "Global Tech I"]),
    (5.5, 2017.65, 2019.7, -2.0, 57.35, 400, "2017: Hywind Scotland, the first floating wind farm. No foundations, only anchors", ["Hywind Scotland", "Beatrice"]),
    (7.5, 2019.7, 2022.9, 1.1, 53.6, 300, "Hornsea 1 is the first above 1 GW. Hornsea 2 follows in 2022: 165 turbines, 89 km out", ["Hornsea 1", "Hornsea 2", "Triton Knoll"]),
    (6.0, 2022.9, 2023.9, 3.45, 52.15, 300, "2023: Hollandse Kust Zuid. 1.5 GW, the first built without subsidy", ["Hollandse Kust Zuid", "Hollandse Kust Noord", "Borssele 1 and 2"]),
    (5.5, 2023.9, 2024.9, -1.4, 48.6, 600, "France arrives late. Its first farm, Saint-Nazaire, opened in 2022", ["Saint-Nazaire", "Saint-Brieuc", "Fécamp"]),
    (6.5, 2024.9, 2025.95, 1.55, 54.55, 400, "Dogger Bank, 130 km from land. 3.6 GW when complete: the largest in the world", ["Dogger Bank A", "Hornsea 2"]),
    (8.0, 2025.95, 2025.99, 4.3, 54.7, 1750, "{gw} GW in {n} wind farms. Turbines grew from 0.45 MW at Vindeby to 14.7 MW at Moray West", []),
]
for _s in SCENES:                                       # featured farms open early in their own scene
    _m = F.name.isin(_s[7]) & (F.t > _s[1]) & (F.t <= _s[2])
    for _j, _i in enumerate(F.index[_m]):
        if F.year[_i] == math.floor(F.year[_i]):
            F.loc[_i, "t"] = max(_s[1] + 0.1 * (_s[2] - _s[1]), F.year[_i] + 0.02) + 0.04 * _j
F.loc[F.name == "Vindeby", "t"] = 1991.0
PACE = float(os.environ.get("PACE", "1"))
MOVE = 1.7 * min(PACE, 1.3)
INTRO, XFADE, HOLD0 = 1.6, 0.7, 0.4
LEAD = INTRO + XFADE + HOLD0
SC_T = []; _t = LEAD
for s in SCENES:
    SC_T.append((_t, _t + s[0] * PACE)); _t += s[0] * PACE + MOVE
T_TOTAL = _t - MOVE
NARR = os.environ.get("NARR")
if NARR:                                                # scene timing follows the narration: one paragraph per scene
    import json
    _n = json.load(open(NARR)); _st = _n["starts"]; MOVE = 1.8     # the camera leaves 1.1 s before a paragraph and lands 0.7 s into it
    SC_T = [(LEAD + _st[i] + (0.7 if i else 0.0), LEAD + (_st[i + 1] - 1.1 if i + 1 < len(_st) else _n["duration"] + 3.0)) for i in range(len(_st))]
    T_TOTAL = SC_T[-1][1]
N_FRAMES = int(round(T_TOTAL * FPS))
CAMS = [(*fwd.transform(s[3], s[4]), s[5] * 1000 * WSCALE) for s in SCENES]
ease = lambda u: u * u * (3 - 2 * u)


def state(tm):
    """-> scene index, in-move fraction (0 while holding), year, camera (cx, cy, width m)."""
    tm = max(tm, LEAD)
    for i, (a, b) in enumerate(SC_T):
        if tm <= b or i == len(SC_T) - 1:
            u = min(1.0, (tm - a) / (b - a)); s = SCENES[i]
            return i, 0.0, s[1] + (s[2] - s[1]) * u, CAMS[i]
        if tm < SC_T[i + 1][0]:
            u = ease((tm - b) / MOVE); c0, c1 = CAMS[i], CAMS[i + 1]
            # zoom out a little mid-move so the eye keeps its bearings
            w = math.exp(math.log(c0[2]) * (1 - u) + math.log(c1[2]) * u) * (1 + 0.35 * math.sin(math.pi * u))
            return i, (tm - b) / MOVE, SCENES[i][2], (c0[0] + (c1[0] - c0[0]) * u, c0[1] + (c1[1] - c0[1]) * u, w)


# ---------------------------------------------------------------- basemap
_b = np.load(f"{HERE}/base.npz")
SEA, LAND = Image.fromarray(_b["sea"]), Image.fromarray(_b["land"])
BX0, BX1, BY0, BY1, BRES = _b["ext"]
import shapefile
_z = zipfile.ZipFile(f"{HERE}/../data/raw/ne10.zip")
_n = [f for f in _z.namelist() if f.endswith(".shp")][0][:-4]
_sf = shapefile.Reader(shp=io.BytesIO(_z.read(_n + ".shp")), dbf=io.BytesIO(_z.read(_n + ".dbf")), shx=io.BytesIO(_z.read(_n + ".shx")))
RINGS = []
for sh in _sf.iterShapes():
    if sh.bbox[2] < -20 or sh.bbox[0] > 40 or sh.bbox[3] < 34 or sh.bbox[1] > 72:
        continue
    pts = np.asarray(sh.points); parts = list(sh.parts) + [len(pts)]
    for i in range(len(parts) - 1):
        r = pts[parts[i]:parts[i + 1]]
        if len(r) < 4 or r[:, 0].max() < -25 or r[:, 0].min() > 45 or r[:, 1].max() < 30:
            continue
        x, y = fwd.transform(r[:, 0], r[:, 1])
        xy = np.stack([x, y], 1)
        RINGS.append((xy, xy.min(0), xy.max(0)))
PLACES = [("UNITED KINGDOM", -1.6, 52.6), ("IRELAND", -8.0, 53.2), ("FRANCE", 2.2, 47.6), ("GERMANY", 9.8, 52.2), ("NETHERLANDS", 5.9, 52.25),
          ("BELGIUM", 4.6, 50.75), ("DENMARK", 9.25, 56.1), ("NORWAY", 8.5, 60.3), ("SWEDEN", 14.5, 58.0), ("POLAND", 18.0, 53.0),
          ("SCOTLAND", -4.0, 56.9), ("ENGLAND", -1.3, 52.9), ("WALES", -3.7, 52.3)]
SEAS = [("North Sea", 3.2, 56.2), ("Baltic Sea", 17.8, 56.3), ("Irish Sea", -4.8, 53.75), ("English Channel", -1.8, 50.0), ("Bay of Biscay", -4.5, 46.0),
        ("German Bight", 7.4, 54.15), ("Dogger Bank", 2.9, 55.0), ("Kattegat", 11.4, 57.0), ("Thames Estuary", 1.15, 51.58), ("Moray Firth", -3.3, 57.9),
        ("The Wash", 0.35, 52.95)]

FD = "/usr/share/fonts/opentype/inter/"
font = lambda name, size: ImageFont.truetype(FD + name + ".otf", int(round(size * SC)))
F_TITLE, F_SUB, F_YEAR = font("InterDisplay-Bold", 44), font("Inter-Regular", 21), font("InterDisplay-ExtraBold", 92)
F_CAP, F_LAB, F_TINY = font("Inter-SemiBold", 29), font("Inter-Medium", 16), font("Inter-Regular", 12.5)
F_BIG, F_NUM = font("InterDisplay-SemiBold", 50), font("Inter-Medium", 15)
F_FARM, F_FARM2, F_PLACE, F_SEA = font("Inter-SemiBold", 17.5), font("Inter-Regular", 14), font("Inter-Medium", 12.5), font("Inter-Italic", 14.5)
INK, DIM, FAINT, BG = (240, 243, 247), (160, 170, 184), (104, 114, 130), (6, 9, 17)
TOP_H, BOT_H = (P(190), P(250)) if not WIDE else (P(150), P(190))


def wrap(dr, txt, fnt, maxw):
    if dr.textlength(txt, font=fnt) <= maxw:
        return [txt]
    words = txt.split(" "); best = None
    for i in range(1, len(words)):
        a, b = " ".join(words[:i]), " ".join(words[i:])
        m = max(dr.textlength(a, font=fnt), dr.textlength(b, font=fnt))
        if best is None or m < best[0]:
            best = (m, [a, b])
    return best[1]


def basemap(cam):
    cx, cy, w = cam
    k = CW / w; h = CH / k                                   # px per metre
    x0, y1 = cx - w / 2, cy + h / 2
    box = ((x0 - BX0) / BRES, (BY1 - y1) / BRES, (x0 + w - BX0) / BRES, (BY1 - y1 + h) / BRES)
    sea = SEA.resize((CW, CH), Image.BICUBIC, box=box); land = LAND.resize((CW, CH), Image.BICUBIC, box=box)
    SS = 2
    m = Image.new("L", (CW * SS // 2, CH * SS // 2), 0) if False else Image.new("L", (CW, CH), 0)
    ln = Image.new("L", (CW, CH), 0)
    dm, dl = ImageDraw.Draw(m), ImageDraw.Draw(ln)
    lo, hi = np.array([x0, y1 - h]), np.array([x0 + w, y1])
    for xy, mn, mx in RINGS:
        if (mx < lo).any() or (mn > hi).any():
            continue
        if ((mx - mn) * k).max() < 1.5:
            continue
        q = np.stack([(xy[:, 0] - x0) * k, (y1 - xy[:, 1]) * k], 1)
        pl = [tuple(v) for v in q.tolist()]
        dm.polygon(pl, fill=255); dl.line(pl + pl[:1], fill=255, width=max(1, P(0.9)))
    m = np.asarray(m.filter(__import__("PIL.ImageFilter", fromlist=["x"]).GaussianBlur(0.7)), np.float32)[..., None] / 255
    e = np.asarray(ln, np.float32)[..., None] / 255
    img = np.asarray(sea, np.float32) * (1 - m) + np.asarray(land, np.float32) * m
    img = img * (1 - 0.5 * e) + np.array([86, 98, 116], np.float32) * 0.5 * e
    return img / 255, (x0, y1, k)


def label_layout(si, view):
    """Greedy label placement for scene si at its resting camera: -> {farm index: (anchor, dx, dy)}."""
    x0, y1, k = view
    yr = SCENES[si][2]; feat = SCENES[si][7]
    vis = F[(F.t <= yr) & (F.closed > yr) | F.name.isin(feat)].copy()
    vis["px"] = (vis.x - x0) * k; vis["py"] = (y1 - vis.y) * k
    vis = vis[(vis.px > P(40)) & (vis.px < CW - P(40)) & (vis.py > TOP_H + P(30)) & (vis.py < CH - BOT_H - P(30))]
    vis["pri"] = vis.mw + 1e6 * vis.name.isin(feat)
    nmax = (16 if si < len(SCENES) - 1 else 12) + (6 if PACE > 1.3 or NARR else 0)
    dr = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    boxes = [(r.px - FR[i] * k - P(4), r.py - FR[i] * k - P(4), r.px + FR[i] * k + P(4), r.py + FR[i] * k + P(4)) for i, r in vis.iterrows()]
    nfarm = len(boxes)
    for nm, lo_, la_ in SEAS + PLACES:                      # keep farm labels off the map names
        X_, Y_ = fwd.transform(lo_, la_); qx, qy = (X_ - x0) * k, (y1 - Y_) * k
        hw = dr.textlength(nm, font=F_SEA) / 2 + P(4)
        boxes.append((qx - hw, qy - P(11), qx + hw, qy + P(11)))
    out = {}
    for i, r in vis.sort_values("pri", ascending=False).iterrows():
        if len(out) >= nmax:
            break
        t1 = r["name"]; t2 = f"{int(r.mw):,} MW · {int(r.year)}"
        t3 = r.owner
        tw = max(dr.textlength(t1, font=F_FARM), dr.textlength(t2, font=F_FARM2), dr.textlength(t3, font=F_FARM2)); th = P(60)
        rr = FR[i] * k + P(9)
        for anc, dx, dy in (("l", rr, -th / 2), ("r", -rr - tw, -th / 2), ("t", -tw / 2, -rr - th), ("b", -tw / 2, rr),
                            ("l", rr * 0.75, -rr * 0.75 - th), ("l", rr * 0.75, rr * 0.75), ("r", -rr * 0.75 - tw, -rr * 0.75 - th), ("r", -rr * 0.75 - tw, rr * 0.75)):
            bx = (r.px + dx - P(4), r.py + dy - P(3), r.px + dx + tw + P(4), r.py + dy + th + P(3))
            if bx[0] < P(16) or bx[2] > CW - P(16) or bx[1] < TOP_H or bx[3] > CH - BOT_H:
                continue
            own = boxes[list(vis.index).index(i)]
            if any(b is not own and bx[0] < b[2] and bx[2] > b[0] and bx[1] < b[3] and bx[3] > b[1] for b in boxes):
                continue
            out[i] = (dx, dy, t1, t2, t3); boxes.append(bx); break
    return out


_LAY = {}


def frame(tm, final=False):
    si, mv, year, cam = state(tm)
    if final:
        si, mv, year, cam = len(SCENES) - 1, 0.0, SCENES[-1][2], CAMS[-1]
    img, (x0, y1, k) = basemap(cam)
    # ---- farms
    lay = Image.new("RGB", (CW, CH), (0, 0, 0)); dl = ImageDraw.Draw(lay)
    rings = Image.new("RGBA", (CW, CH), (0, 0, 0, 0)); drr = ImageDraw.Draw(rings)
    glow = np.zeros((CH // 4, CW // 4, 3), np.float32)
    rt = max(P(1.15), min(P(3.2), 0.085e3 * k * 3))            # turbine dot radius
    for i, r in F.iterrows():
        if r.t > year:
            continue
        px, py = (r.x - x0) * k, (y1 - r.y) * k; R = FR[i] * k
        if px < -R - P(60) or px > CW + R + P(60) or py < -R - P(60) or py > CH + R + P(60):
            continue
        age = (tm - time_of(r.t)) if not final else 9
        a = min(1.0, max(0.0, age / 0.5))
        col = COL_FLOAT if r.floating else COL_FIX
        if r.closed <= year:
            drr.ellipse([px - R - P(3), py - R - P(3), px + R + P(3), py + R + P(3)], outline=(200, 205, 215, 150), width=max(1, P(1.2)))
            continue
        c = tuple(int(v * a) for v in col)
        if R * 2 < rt * 3.2:                                   # too small to resolve turbines: one dot
            rd = max(P(2.2), R)
            dl.ellipse([px - rd, py - rd, px + rd, py + rd], fill=c)
        else:
            q = (TURB[i] - np.array([x0, y1])) * np.array([k, -k])
            for tx_, ty_ in q:
                dl.ellipse([tx_ - rt, ty_ - rt, tx_ + rt, ty_ + rt], fill=c)
        gr = max(R * 1.5, P(4) + math.sqrt(r.mw) * 0.22 * SC) / 4
        gx, gy = px / 4, py / 4; m = int(gr * 3) + 2
        xa, xb, ya, yb = int(max(0, gx - m)), int(min(CW // 4, gx + m + 1)), int(max(0, gy - m)), int(min(CH // 4, gy + m + 1))
        if xb > xa and yb > ya:
            yy, xx = np.mgrid[ya:yb, xa:xb]
            g = np.exp(-((xx - gx) ** 2 + (yy - gy) ** 2) / (2 * gr * gr)) * a * 0.55
            glow[ya:yb, xa:xb] = np.maximum(glow[ya:yb, xa:xb], g[..., None] * np.array(col, np.float32) / 255)
        if 0 <= age < 1.4:                                      # opening pulse
            u = age / 1.4; rp = R + P(6) + u * P(46)
            drr.ellipse([px - rp, py - rp, px + rp, py + rp], outline=col + (int(230 * (1 - u) ** 1.5),), width=max(1, P(2.2 * (1 - u) + 0.8)))
    dots = np.asarray(lay.filter(__import__("PIL.ImageFilter", fromlist=["x"]).GaussianBlur(0.6)), np.float32) / 255
    gl = np.asarray(Image.fromarray((np.clip(glow, 0, 1) * 255).astype(np.uint8)).resize((CW, CH), Image.BILINEAR), np.float32) / 255
    img = 1 - (1 - img) * (1 - 0.8 * gl)
    img = 1 - (1 - img) * (1 - np.clip(dots * 1.1, 0, 1))
    im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    im.paste(rings, (0, 0), rings)
    dr = ImageDraw.Draw(im, "RGBA")
    # ---- place and sea names
    wkm = cam[2] / 1000 / WSCALE
    for nm, lo_, la_ in SEAS:
        if nm in ("German Bight", "Dogger Bank", "Kattegat", "Thames Estuary", "Moray Firth", "The Wash") and wkm > 700:
            continue
        X, Y = fwd.transform(lo_, la_); px, py = (X - x0) * k, (y1 - Y) * k
        if P(60) < px < CW - P(60) and TOP_H < py < CH - BOT_H:
            dr.text((px, py), nm, font=F_SEA, fill=(150, 185, 210, 120), anchor="mm")
    for nm, lo_, la_ in PLACES:
        if (nm in ("SCOTLAND", "ENGLAND", "WALES")) != (wkm < 700) and nm in ("SCOTLAND", "ENGLAND", "WALES", "UNITED KINGDOM"):
            continue
        X, Y = fwd.transform(lo_, la_); px, py = (X - x0) * k, (y1 - Y) * k
        if P(60) < px < CW - P(60) and TOP_H < py < CH - BOT_H:
            sp = " ".join(nm) if False else nm
            dr.text((px, py), sp, font=F_PLACE, fill=(200, 206, 216, 105), anchor="mm")
    # ---- farm labels (only while the camera rests)
    if mv == 0.0:
        if si not in _LAY:
            _, v0 = basemap_view(CAMS[si]); _LAY[si] = label_layout(si, v0)
        a_s, b_s = SC_T[si]
        sa = 1.0 if final else min(1.0, max(0.0, (tm - a_s) / 0.45)) * min(1.0, max(0.0, (b_s - tm) / 0.3 + (1 if si == len(SCENES) - 1 else 0)))
        for i, (dx, dy, t1, t2, t3) in _LAY[si].items():
            r = F.loc[i]
            if r.t > year or r.closed <= year and r["name"] != "Vindeby":
                continue
            fa = 1.0 if final else min(1.0, max(0.0, (tm - time_of(r.t) - 0.25) / 0.5))
            al = int(255 * sa * fa)
            if al <= 0:
                continue
            px, py = (r.x - x0) * k, (y1 - r.y) * k
            hal = (6, 9, 17, int(al * 0.85))
            dr.text((px + dx, py + dy), t1, font=F_FARM, fill=(255, 255, 255, al), stroke_width=P(2.5), stroke_fill=hal)
            dr.text((px + dx, py + dy + P(22)), t2, font=F_FARM2, fill=(200, 222, 228, al), stroke_width=P(2.2), stroke_fill=hal)
            dr.text((px + dx, py + dy + P(40)), t3, font=F_FARM2, fill=COL_OWN + (al,), stroke_width=P(2.2), stroke_fill=hal)
    # ---- scrims, header, caption
    ov = Image.new("RGBA", (CW, CH), (0, 0, 0, 0)); do = ImageDraw.Draw(ov)
    for y in range(TOP_H + P(50)):
        do.line([(0, y), (CW, y)], fill=BG + (int(235 * min(1, max(0, (TOP_H + P(50) - y) / P(110))) ** 1.3),))
    for y in range(BOT_H + P(60)):
        do.line([(0, CH - 1 - y), (CW, CH - 1 - y)], fill=BG + (int(240 * min(1, max(0, (BOT_H + P(60) - y) / P(120))) ** 1.3),))
    im.paste(ov, (0, 0), ov); dr = ImageDraw.Draw(im, "RGBA")
    X = P(44)
    dr.text((X, P(26)), "Wind at sea", font=F_TITLE, fill=INK)
    dr.text((X, P(82)), "Europe's offshore wind farms, 1991 to 2025", font=F_SUB, fill=DIM)
    dr.text((CW - X, P(12)), str(int(year)), font=F_YEAR, fill=INK, anchor="rt")
    live = F[(F.t <= year) & (F.closed > year)]
    gw = live.mw.sum() / 1000
    cap = SCENES[si][6].format(gw=f"{F[F.closed > 2025.99].mw.sum() / 1000:.0f}", n=int((F.closed > 2025.99).sum()))
    ca = 1.0 if final or si == 0 else min(1.0, max(0.0, (tm - SC_T[si][0] + 0.9) / 0.4)) if mv == 0 else 1.0
    if mv > 0 and mv > 0.5:
        cap = SCENES[si + 1][6]; ca = min(1.0, (mv - 0.5) / 0.25)
    elif mv > 0:
        ca = max(0.0, 1 - mv / 0.4)
    capw = CW - 2 * X if not WIDE else P(1300)
    cy0 = P(122)
    lines = wrap(dr, cap, F_CAP, capw)
    dr.rectangle([X, cy0 + P(4), X + P(4), cy0 + len(lines) * P(38) - P(4)], fill=COL_FIX + (int(255 * ca),))
    for j, ln in enumerate(lines):
        dr.text((X + P(16), cy0 + j * P(38)), ln, font=F_CAP, fill=INK + (int(255 * ca),))
    # ---- bottom panel
    by = CH - BOT_H + (P(34) if not WIDE else P(8))
    s1 = f"{gw * 1000:.0f}" if gw < 1 else f"{gw:.1f}" if gw < 10 else f"{gw:.0f}"
    dr.text((X, by), s1, font=F_BIG, fill=INK); w1 = dr.textlength(s1, font=F_BIG)
    dr.text((X + w1 + P(8), by + P(30)), ("MW" if gw < 1 else "GW") + " in operation", font=F_LAB, fill=DIM)
    s2 = str(len(live)); x2 = X + P(300)
    dr.text((x2, by), s2, font=F_BIG, fill=INK)
    dr.text((x2 + dr.textlength(s2, font=F_BIG) + P(8), by + P(30)), "wind farms", font=F_LAB, fill=DIM)
    if len(live):
        big = live.loc[live.mw.idxmax()]
        dr.text((X, by + P(74)), "Largest so far", font=F_NUM, fill=FAINT)
        dr.text((X, by + P(96)), f"{big['name']}  ·  {int(big.mw):,} MW", font=F_LAB, fill=INK)
        dr.text((X, by + P(118)), big.owner, font=F_NUM, fill=COL_OWN)
    for (lx, ly), col, tx in zip(([(X, by + P(150)), (X + P(190), by + P(150))] if not WIDE else [(X + P(300), by + P(97)), (X + P(300), by + P(121))]),
                                 (COL_FIX, COL_FLOAT), ("fixed to the seabed", "floating")):
        dr.ellipse([lx, ly - P(5), lx + P(10), ly + P(5)], fill=col); dr.text((lx + P(18), ly), tx, font=F_NUM, fill=DIM, anchor="lm")
    # country bars
    bx0 = P(600) if not WIDE else P(1080); bx1 = CW - X - P(70); gmax = 18.0
    cs = live.groupby("country").mw.sum() / 1000
    for j, c in enumerate(["UK", "DE", "NL", "DK", "BE", "FR"]):
        yy = by + P(4) + j * P(26 if not WIDE else 24); v = float(cs.get(c, 0.0))
        dr.text((bx0, yy + P(8)), CNAME[c], font=F_NUM, fill=DIM, anchor="lm")
        xb = bx0 + P(128)
        dr.rounded_rectangle([xb, yy + P(2), xb + max(P(2), (bx1 - xb) * v / gmax), yy + P(14)], P(3), fill=COL_FIX + (235,))
        dr.text((xb + max(P(2), (bx1 - xb) * v / gmax) + P(8), yy + P(8)), (f"{v * 1000:.0f} MW" if v < 0.1 else f"{v:.1f} GW") if v else "", font=F_NUM, fill=INK, anchor="lm")
    if WIDE:                                                # capacity by first-named owner
        ox0 = P(600); ox1 = P(1010); ls = live.groupby("lead").mw.sum() / 1000
        for j, c in enumerate(LEADS):
            yy = by + P(4) + j * P(24); v = float(ls.get(c, 0.0))
            dr.text((ox0, yy + P(8)), c, font=F_NUM, fill=DIM, anchor="lm")
            xb = ox0 + P(128); wb = max(P(2), (ox1 - xb) * v / 10.0)
            dr.rounded_rectangle([xb, yy + P(2), xb + wb, yy + P(14)], P(3), fill=COL_OWN + (235,))
            dr.text((xb + wb + P(8), yy + P(8)), (f"{v * 1000:.0f} MW" if v < 0.1 else f"{v:.1f} GW") if v else "", font=F_NUM, fill=INK, anchor="lm")
    # scale bar
    for L in (500, 200, 100, 50, 20, 10):
        if L * 1000 * k < P(210):
            break
    sx1 = CW - X; sx0 = sx1 - L * 1000 * k; sy = CH - BOT_H - P(18) + (P(40) if not WIDE else P(4))
    dr.line([(sx0, sy), (sx1, sy)], fill=(255, 255, 255, 170), width=max(1, P(1.5)))
    for sx in (sx0, sx1):
        dr.line([(sx, sy - P(4)), (sx, sy + P(1))], fill=(255, 255, 255, 170), width=max(1, P(1.5)))
    dr.text(((sx0 + sx1) / 2, sy - P(12)), f"{L} km", font=F_TINY, fill=(255, 255, 255, 190), anchor="mm")
    cred = "Farms above ~20 MW, by year of full operation. Turbine layouts are illustrative. Owners: main developers or operators. Depth: Mapzen terrain tiles." + (" Owner bars: whole farm counted for its first-named owner." if WIDE else "")
    dr.text((X, CH - P(18)), cred, font=F_TINY, fill=FAINT, anchor="lm")
    if HANDLE:
        dr.text((CW - X, CH - P(18)), HANDLE, font=F_LAB, fill=DIM, anchor="rm")
    return np.asarray(im)


def basemap_view(cam):
    cx, cy, w = cam; k = CW / w
    return None, (cx - w / 2, cy + CH / k / 2, k)


def time_of(y):
    """Seconds at which the clock reaches year y."""
    for (a, b), s in zip(SC_T, SCENES):
        if y <= s[2]:
            return a + (b - a) * max(0.0, (y - s[1])) / max(1e-9, s[2] - s[1])
    return SC_T[-1][1]


def render_range(f0, f1, out):
    fin = frame(T_TOTAL, final=True); first = None
    with open(out, "wb") as fh:
        for f in range(f0, f1):
            tm = f / FPS
            if tm < LEAD:
                if first is None:
                    first = frame(LEAD)
                a = 0.0 if tm < INTRO else min(1.0, (tm - INTRO) / XFADE); a = a * a * (3 - 2 * a)
                fr = (fin * (1 - a) + first * a).astype(np.uint8)
            else:
                fr = frame(tm)
            fh.write(fr.tobytes())


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "info"
    if cmd == "info":
        print(N_FRAMES, NAME, CW, CH)
    elif cmd == "still":
        Image.fromarray(frame(float(sys.argv[2]))).save(sys.argv[3])
    elif cmd == "range":
        render_range(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
    elif cmd == "times":
        print([(round(a, 1), round(b, 1)) for a, b in SC_T], T_TOTAL)

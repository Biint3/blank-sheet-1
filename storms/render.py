"""Every tropical cyclone track since 1851, animated.
Usage: render.py info | still <year> <png> | range <f0> <f1> <raw> | base
Env: LAYOUT=wide (16:9, default) | portrait (4:5), PACE (default 1.0), HANDLE.
"""
import io, os, sys, zipfile
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
PORTRAIT = os.environ.get("LAYOUT") == "portrait"
PACE = float(os.environ.get("PACE", "1.0"))
HANDLE = os.environ.get("HANDLE", "")
FPS = 30
LON0 = 20.0                                  # the map is cut through Africa and Europe, where no track crosses
if PORTRAIT:
    CW, CH, SC = 2160, 2700, 2.0
    LAT1, LAT0 = 50.0, -40.0                 # two stacked half-worlds, 180 degrees each
else:
    CW, CH, SC = 2560, 1440, 1440 / 1080
    LAT1, LAT0 = 68.0, -58.0
P = lambda v: int(round(v * SC))
MW = CW * 2 if PORTRAIT else CW
K = MW / 360.0                               # px per degree (plate carree)
MH = int(round((LAT1 - LAT0) * K / 2)) * 2
MY = P(128) if PORTRAIT else P(148)
GAP = P(6)
NAME = "storm_tracks" + ("_portrait" if PORTRAIT else "")

T0, T_END = 1851.0, 2026.93
KEYS = [(T0, 0.0), (1900.0, 5.0), (1945.0, 10.0), (1970.0, 19.0), (1980.0, 24.5), (2000.0, 38.0), (T_END, 57.0)]
KEYS = [(y, s * PACE) for y, s in KEYS]
INTRO, XFADE, HOLD0, OUTRO = 1.6, 0.7, 0.5, 5.5
LEAD = INTRO + XFADE + HOLD0
N_MAIN = int(round(KEYS[-1][1] * FPS))
N_LEAD = int(round(LEAD * FPS))
N_FRAMES = N_LEAD + N_MAIN + int(round(OUTRO * FPS))
_ky, _ks = np.array([k[0] for k in KEYS]), np.array([k[1] for k in KEYS])
year_of = lambda f: float(np.interp((f - N_LEAD) / FPS, _ks, _ky))            # frame -> year
frame_of = lambda y: N_LEAD + np.interp(y, _ky, _ks) * FPS                    # year -> frame

# ---------------------------------------------------------------- data
Z = np.load(f"{HERE}/segments.npz")
SEG = Z["seg"]; ST = Z["t"]; SSTORM = Z["storm"]
S = pd.read_csv(f"{HERE}/storms.csv", keep_default_na=False, na_values=[""])
S["name"] = S["name"].fillna("")
SEG_F = np.clip(np.floor(frame_of(np.clip(ST, T0, T_END))).astype(int), N_LEAD, N_LEAD + N_MAIN - 1)
_x0 = ((SEG[:, 0] - LON0) % 360) * K; _x1 = ((SEG[:, 2] - LON0) % 360) * K
_y0 = (LAT1 - SEG[:, 1]) * K; _y1 = (LAT1 - SEG[:, 3]) * K
_ok = np.abs(_x1 - _x0) < 180 * K
SX0, SY0, SX1, SY1, SCAT = _x0, _y0, _x1, _y1, SEG[:, 4].astype(int)
ORDER = np.argsort(SEG_F, kind="stable")
FSTART = np.searchsorted(SEG_F[ORDER], np.arange(N_FRAMES + 1))

# category index: -1 wind not recorded, 0 depression, 1 tropical storm, 2..6 Saffir-Simpson 1..5
CAT_COL = {-1: (150, 143, 128), 0: (96, 124, 158), 1: (58, 160, 222), 2: (64, 214, 190), 3: (240, 226, 92),
           4: (255, 170, 62), 5: (255, 92, 62), 6: (255, 70, 190)}
CAT_NAME = ["Tropical storm", "Cat 1", "Cat 2", "Cat 3", "Cat 4", "Cat 5"]
WGT = {-1: 0.55, 0: 0.35, 1: 0.6, 2: 0.9, 3: 1.15, 4: 1.45, 5: 1.9, 6: 2.6}
VAL = {0: 0.0, 1: 0.2, 2: 0.4, 3: 0.55, 4: 0.7, 5: 0.85, 6: 1.0}
_lv = np.array([VAL[c] for c in range(7)]); _lc = np.array([CAT_COL[c] for c in range(7)], np.float32) / 255
LUT = np.stack([np.interp(np.linspace(0, 1, 256), _lv, _lc[:, i]) for i in range(3)], axis=1).astype(np.float32)
UNK = np.array(CAT_COL[-1], np.float32) / 255

# per-year counts for the chart, cumulative counters
S["yr"] = np.floor(S.t0).astype(int)
YEARS = np.arange(1851, 2027)
N_TS = np.array([((S.yr == y) & (S.pcat >= 1)).sum() for y in YEARS])
N_ALL = np.array([(S.yr == y).sum() for y in YEARS])
ST0 = np.sort(S.t0.values)
C5T = np.sort(S.t0.values[S.pcat.values == 6])

CAPTIONS = [
    (1851.0, "1851: the record begins. Only storms that met a ship or a coast were written down"),
    (1900.0, "Most early tracks have no wind speed at all. They are drawn in grey"),
    (1944.0, "1944: aircraft begin flying into storms, and winds can be measured at sea"),
    (1960.0, "1960: the first weather satellite. Storms far from land start to appear"),
    (1970.3, "November 1970: the Bhola cyclone kills at least 300,000 people in the Bay of Bengal"),
    (1973.0, "The storms did not multiply. The observers did"),
    (1979.4, "1979: Typhoon Tip. 870 hPa, the lowest pressure ever measured in a storm"),
    (1981.5, "From 1980 satellites watch every ocean. The record is finally complete"),
    (1988.0, "Look at the equator. Without the Earth's spin to turn them, storms cannot form there"),
    (1996.0, "Each year the map flickers: north in its summer and autumn, south in its own"),
    (2004.1, "March 2004: the only hurricane ever recorded in the South Atlantic reaches Brazil"),
    (2005.5, "2005: Katrina, Rita and Wilma all reach Category 5 within eight weeks"),
    (2008.0, "The western Pacific makes 29% of the world's storms, more than any other ocean"),
    (2013.7, "November 2013: Haiyan crosses the Philippines with 170-knot winds"),
    (2015.7, "October 2015: Patricia, 185 knots off Mexico. The strongest winds reliably measured"),
    (2018.5, "About 89 tropical storms a year since 1980. The number has no trend"),
    (2024.0, "13,289 storms in 175 years. Not one has crossed the equator"),
]
# storms labelled on the map as they happen: (name, year of start, label)
NOTABLE = [("Vera", 1959, "Vera"), ("Camille", 1969, "Camille"), ("", 1970, "Bhola"), ("Tracy", 1974, "Tracy"), ("Tip", 1979, "Tip"),
           ("Gilbert", 1988, "Gilbert"), ("Andrew", 1992, "Andrew"), ("Mitch", 1998, "Mitch"), ("", 2004, "Catarina"),
           ("Katrina", 2005, "Katrina"), ("Nargis", 2008, "Nargis"), ("Sandy", 2012, "Sandy"), ("Haiyan", 2013, "Haiyan"),
           ("Patricia", 2015, "Patricia"), ("Winston", 2016, "Winston"), ("Irma", 2017, "Irma"), ("Idai", 2019, "Idai"),
           ("Dorian", 2019, "Dorian"), ("Freddy", 2023, "Freddy"), ("Milton", 2024, "Milton"), ("Melissa", 2025, "Melissa")]


def _find(nm, yr, lab):
    if lab == "Bhola":
        q = S[(S.basin == "NI") & (S.t0 > 1970.83) & (S.t0 < 1970.88)]
    elif lab == "Catarina":
        q = S[(S.basin == "SA") & (S.yr == 2004)]
    else:
        q = S[(S.name.str.upper() == nm.upper()) & (S.yr == yr)]
    return None if len(q) == 0 else q.sort_values("kt", ascending=False).index[0]


LABELS = []
for nm, yr, lab in NOTABLE:
    i = _find(nm, yr, lab)
    if i is None:
        continue
    m = np.where(SSTORM == i)[0]
    if len(m) == 0:
        continue
    j = m[np.argmax(SEG[m, 4])]                         # label at the strongest point of the track
    LABELS.append((float(S.t0[i]), lab, float(SX1[j]), float(SY1[j]), int(S.pcat[i])))

# ---------------------------------------------------------------- basemap
def build_base():
    SS = 2
    import shapefile
    z = zipfile.ZipFile(f"{HERE}/../data/raw/ne10.zip")
    b0 = [f for f in z.namelist() if f.endswith(".shp")][0][:-4]
    sf = shapefile.Reader(shp=io.BytesIO(z.read(b0 + ".shp")), dbf=io.BytesIO(z.read(b0 + ".dbf")), shx=io.BytesIO(z.read(b0 + ".shx")))
    land = Image.new("L", (MW * SS, MH * SS), 0); coast = Image.new("L", (MW * SS, MH * SS), 0)
    dl, dc = ImageDraw.Draw(land), ImageDraw.Draw(coast)
    for sh in sf.iterShapes():
        pts = np.asarray(sh.points); parts = list(sh.parts) + [len(pts)]
        for i in range(len(parts) - 1):
            r = pts[parts[i]:parts[i + 1]]
            if len(r) < 3 or (np.ptp(r[:, 0]) < 0.12 and np.ptp(r[:, 1]) < 0.12):
                continue
            y = (LAT1 - r[:, 1]) * K * SS
            for sh_ in (0.0, 360.0):                    # draw twice; the canvas clips at the seam
                x = (r[:, 0] - LON0 + sh_) * K * SS
                if x.max() < 0 or x.min() > MW * SS:
                    continue
                xy = list(zip(x.tolist(), y.tolist()))
                dl.polygon(xy, fill=255); dc.line(xy + xy[:1], fill=255, width=2)
    dn = lambda im: np.asarray(im.resize((MW, MH), Image.LANCZOS), np.float32) / 255
    L, Cst = dn(land), dn(coast)
    yy = np.linspace(-1, 1, MH)[:, None]; xx = np.linspace(-1, 1, MW)[None, :]
    sea = np.array([7, 12, 24], np.float32) / 255 + np.array([9, 16, 30], np.float32) / 255 * (1 - 0.55 * (yy ** 2 + 0.35 * xx ** 2))[..., None]
    img = sea * (1 - L[..., None]) + np.array([22, 29, 42], np.float32) / 255 * L[..., None]
    edge = np.clip(Cst * L * 1.2, 0, 1)[..., None]
    img = img * (1 - 0.55 * edge) + np.array([52, 64, 84], np.float32) / 255 * 0.55 * edge
    np.savez_compressed(f"{HERE}/base{'_portrait' if PORTRAIT else ''}.npz", img=(img * 255).astype(np.uint8), land=(L * 255).astype(np.uint8))


_bf = f"{HERE}/base{'_portrait' if PORTRAIT else ''}.npz"
if len(sys.argv) > 1 and sys.argv[1] == "base":
    build_base(); sys.exit()
if not os.path.exists(_bf):
    build_base()
BASE = np.load(_bf)["img"].astype(np.float32) / 255

# ---------------------------------------------------------------- simulation state
class Sim:
    """Accumulates tracks frame by frame.  D,V: density and intensity of tracks with a wind record;
    U: density of tracks without one; HOT: the storms of the last second, still glowing."""

    def __init__(self):
        self.D = np.zeros((MH, MW), np.float32); self.V = np.zeros((MH, MW), np.float32)
        self.U = np.zeros((MH, MW), np.float32); self.HOT = np.zeros((MH, MW, 3), np.float32)
        self.f = N_LEAD - 1
        self.lw = max(2, P(1.5))

    def step(self, hot=True):
        self.f += 1
        if hot:
            self.HOT *= 0.905
        idx = ORDER[FSTART[self.f]:FSTART[self.f + 1]]
        idx = idx[_ok[idx]]
        if len(idx) == 0:
            return
        pad = self.lw + 2
        bx0 = int(max(0, min(SX0[idx].min(), SX1[idx].min()) - pad)); bx1 = int(min(MW, max(SX0[idx].max(), SX1[idx].max()) + pad + 1))
        by0 = int(max(0, min(SY0[idx].min(), SY1[idx].min()) - pad)); by1 = int(min(MH, max(SY0[idx].max(), SY1[idx].max()) + pad + 1))
        if bx1 <= bx0 or by1 <= by0:
            return
        w, h = bx1 - bx0, by1 - by0
        iD, iV, iU = (Image.new("F", (w, h), 0.0) for _ in range(3))
        iH = Image.new("RGB", (w, h), (0, 0, 0))
        dD, dV, dU, dH = ImageDraw.Draw(iD), ImageDraw.Draw(iV), ImageDraw.Draw(iU), ImageDraw.Draw(iH)
        cats = SCAT[idx]
        for k in np.argsort(cats, kind="stable"):            # strongest drawn last
            i = idx[k]; c = int(cats[k])
            xy = [(SX0[i] - bx0, SY0[i] - by0), (SX1[i] - bx0, SY1[i] - by0)]
            if c < 0:
                dU.line(xy, fill=WGT[c], width=self.lw)
            else:
                dD.line(xy, fill=WGT[c], width=self.lw); dV.line(xy, fill=WGT[c] * VAL[c], width=self.lw)
            if hot:
                dH.line(xy, fill=CAT_COL[c], width=self.lw + (P(1.2) if c >= 4 else 0))
        sl = (slice(by0, by1), slice(bx0, bx1))
        self.D[sl] += np.asarray(iD); self.V[sl] += np.asarray(iV); self.U[sl] += np.asarray(iU)
        if hot:
            self.HOT[sl] = np.maximum(self.HOT[sl], np.asarray(iH, np.float32) / 255)

    def run_to(self, f, warm=70):
        while self.f < f:
            self.step(hot=self.f + 1 >= f - warm)

    def image(self):
        d = ndi.gaussian_filter(self.D, 0.7); v = ndi.gaussian_filter(self.V, 0.7); u = ndi.gaussian_filter(self.U, 0.7)
        col = LUT[np.clip(v / np.maximum(d, 1e-6) * 255, 0, 255).astype(np.uint8)]
        b = (1 - np.exp(-d * 0.55))[..., None]
        bu = (1 - np.exp(-u * 0.45))[..., None] * (1 - 0.8 * b)
        img = BASE * (1 - 0.85 * b) + col * b * 0.92
        img = img * (1 - 0.55 * bu) + UNK * bu * 0.55
        hot = self.HOT
        hh, ww = MH // 4 * 4, MW // 4 * 4
        small = np.maximum(hot[:hh, :ww].reshape(hh // 4, 4, ww // 4, 4, 3).mean(axis=(1, 3)),
                           (col * b)[:hh, :ww].reshape(hh // 4, 4, ww // 4, 4, 3).mean(axis=(1, 3)) * 0.35)
        bl = 0.55 * ndi.gaussian_filter(small, (1.6, 1.6, 0)) + 0.45 * ndi.gaussian_filter(small, (6.0, 6.0, 0))
        bl = np.asarray(Image.fromarray((np.clip(bl, 0, 1) * 255).astype(np.uint8)).resize((MW, MH), Image.BILINEAR), np.float32) / 255
        hs = ndi.gaussian_filter(hot, (0.6, 0.6, 0))
        img = 1 - (1 - img) * (1 - np.clip(hs * 1.15, 0, 1)) * (1 - 0.75 * bl)
        return np.clip(img, 0, 1)


# ---------------------------------------------------------------- overlay
FD = "/usr/share/fonts/opentype/inter/"
font = lambda name, size: ImageFont.truetype(FD + name + ".otf", int(round(size * SC)))
F_TITLE, F_SUB, F_YEAR = font("InterDisplay-Bold", 44), font("Inter-Regular", 22), font("InterDisplay-ExtraBold", 96)
F_CAP, F_LAB, F_TINY = font("Inter-SemiBold", 30), font("Inter-Medium", 16), font("Inter-Regular", 12.5)
F_BIG, F_NUM, F_STORM = font("InterDisplay-SemiBold", 46), font("Inter-Medium", 15), font("Inter-SemiBold", 17)
INK, DIM, FAINT = (238, 241, 246), (150, 160, 176), (92, 102, 120)
BG = (6, 9, 17)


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


def caption_at(year):
    cur = None
    for i, (y, txt) in enumerate(CAPTIONS):
        if year >= y:
            cur = i
    return cur


def compose(mapimg, year, fade=1.0, final=False):
    im = Image.new("RGB", (CW, CH), BG)
    m8 = Image.fromarray((mapimg * 255).astype(np.uint8))
    if PORTRAIT:
        im.paste(m8.crop((0, 0, CW, MH)), (0, MY)); im.paste(m8.crop((CW, 0, 2 * CW, MH)), (0, MY + MH + GAP))
        tops = (MY, MY + MH + GAP)
    else:
        im.paste(m8, (0, MY)); tops = (MY,)
    mp = (lambda x, y: (x, MY + y) if x < CW else (x - CW, MY + MH + GAP + y)) if PORTRAIT else (lambda x, y: (x, MY + y))
    dr = ImageDraw.Draw(im, "RGBA")
    X = P(48)
    # equator
    for tp in tops:
        ye = tp + (LAT1 - 0) * K
        for x in range(0, CW, P(14)):
            dr.line([(x, ye), (x + P(5), ye)], fill=(255, 255, 255, 46), width=max(1, P(1)))
        dr.text((P(12), ye - P(19)), "EQUATOR", font=F_TINY, fill=(255, 255, 255, 110))
    # header
    ty = P(34) if not PORTRAIT else P(24)
    dr.text((X, ty), "Every storm since 1851", font=F_TITLE, fill=INK)
    sub = "Hurricanes, typhoons and cyclones: 175 years of tracks, coloured by wind strength"
    if PORTRAIT:
        sub = "Hurricanes, typhoons and cyclones, coloured by wind strength"
    for i, ln in enumerate(wrap(dr, sub, F_SUB, CW - 2 * X - (0 if PORTRAIT else P(330)))):
        dr.text((X, ty + P(58) + i * P(30)), ln, font=F_SUB, fill=DIM)
    ys = f"{int(min(year, 2026))}"
    if PORTRAIT:
        dr.text((CW - X, P(14)), ys, font=F_YEAR, fill=INK, anchor="rt")
    else:
        dr.text((CW - X, P(22)), ys, font=F_YEAR, fill=INK, anchor="rt")
    # storm labels
    f = frame_of(year)
    for t0, lab, lx, ly, pc in LABELS:
        a = f - frame_of(t0)
        if 0 <= a < 2.6 * FPS and not final:
            al = int(255 * min(1, a / 5) * min(1, (2.6 * FPS - a) / 14))
            px, py = mp(lx, ly)
            right = px < CW - P(150)
            ex = px + (P(26) if right else -P(26)); ey = py - P(22)
            dr.line([(px, py), (ex, ey)], fill=(255, 255, 255, int(al * 0.7)), width=max(1, P(1)))
            dr.ellipse([px - P(3), py - P(3), px + P(3), py + P(3)], outline=(255, 255, 255, al), width=max(1, P(1.2)))
            dr.text((ex + (P(5) if right else -P(5)), ey), lab, font=F_STORM, fill=(255, 255, 255, al), anchor="lm" if right else "rm",
                    stroke_width=P(2.5), stroke_fill=(6, 9, 17, int(al * 0.8)))
    # bottom panel
    by = MY + MH if not PORTRAIT else MY + 2 * MH + GAP
    n = int(np.searchsorted(ST0, year, side="right")); n5 = int(np.searchsorted(C5T, year, side="right"))
    if PORTRAIT:
        capx, capy, capw = X, by + P(14), CW - 2 * X
        cntx, cnty = X, by - P(150)                      # over the empty south-east Pacific
        ch = None
        legy = by - P(62)
    else:
        capx, capy, capw = X, by + P(26), P(940)
        cntx, cnty = X, by + P(128)
        ch = (P(1040), CW - X - P(24), by + P(52), by + P(190))
        legy = by + P(128)
    ci = caption_at(year)
    if ci is not None:
        y0c = CAPTIONS[ci][0]; a = min(1.0, max(0.0, (f - frame_of(y0c)) / 9))
        for i, ln in enumerate(wrap(dr, CAPTIONS[ci][1], F_CAP, capw)):
            dr.text((capx, capy + i * P(40)), ln, font=F_CAP, fill=INK + (int(255 * a),))
    # counters
    dr.text((cntx, cnty), f"{n:,}", font=F_BIG, fill=INK)
    w1 = dr.textlength(f"{n:,}", font=F_BIG)
    dr.text((cntx + w1 + P(10), cnty + P(27)), "storms tracked", font=F_LAB, fill=DIM)
    x2 = cntx + max(w1 + P(150), P(300))
    dr.text((x2, cnty), f"{n5:,}", font=F_BIG, fill=CAT_COL[6])
    dr.text((x2 + dr.textlength(f"{n5:,}", font=F_BIG) + P(10), cnty + P(27)), "reached Category 5", font=F_LAB, fill=DIM)
    # legend
    lx = (cntx if PORTRAIT else P(640)); ly = legy + (0 if PORTRAIT else P(12))
    if PORTRAIT:
        items = [(-1, "No wind record")] + [(c, CAT_NAME[c - 1]) for c in range(1, 7)]
        for i, (c, nm) in enumerate(items):
            xx = lx + (i % 4) * P(168); yy = ly + (i // 4) * P(26)
            dr.rounded_rectangle([xx, yy, xx + P(22), yy + P(8)], P(4), fill=CAT_COL[c]); dr.text((xx + P(30), yy + P(4)), nm, font=F_NUM, fill=(190, 198, 210), anchor="lm")
    else:
        sw = P(54)
        for i, c in enumerate(range(1, 7)):
            dr.rectangle([lx + i * sw, ly, lx + (i + 1) * sw - P(2), ly + P(8)], fill=CAT_COL[c])
            dr.text((lx + i * sw + sw / 2, ly + P(22)), ["TS", "1", "2", "3", "4", "5"][i], font=F_NUM, fill=DIM, anchor="mm")
        dr.text((lx, ly - P(14)), "Tropical storm → Category 5", font=F_NUM, fill=DIM, anchor="lm")
        dr.rectangle([lx, ly + P(40), lx + sw - P(2), ly + P(48)], fill=CAT_COL[-1])
        dr.text((lx + sw + P(8), ly + P(44)), "no wind record", font=F_NUM, fill=DIM, anchor="lm")
    # chart: storms recorded per year
    if ch is not None:
        cx0, cx1, cy0, cy1 = ch
        dr.text((cx0, cy0 - P(30)), "Storms recorded per year", font=F_LAB, fill=DIM)
        vmax = 160.0
        bw = (cx1 - cx0) / len(YEARS)
        xs = cx0 + (1970 - 1851) * bw
        dr.rectangle([cx0, cy0, xs, cy1], fill=(255, 255, 255, 10))
        dr.text((cx0 + P(8), cy0 + P(6)), "before satellites: incomplete record", font=F_TINY, fill=FAINT)
        for gv in (50, 100):
            gy = cy1 - (cy1 - cy0) * gv / vmax
            dr.line([(cx0, gy), (cx1, gy)], fill=(255, 255, 255, 22), width=1)
            dr.text((cx1 + P(4), gy), str(gv), font=F_TINY, fill=FAINT, anchor="lm")
        for i, y in enumerate(YEARS):
            if y > year:
                break
            frac = min(1.0, year - y) if y == int(year) else 1.0
            h_all = (cy1 - cy0) * N_ALL[i] / vmax * frac; h_ts = (cy1 - cy0) * N_TS[i] / vmax * frac
            xa = cx0 + i * bw
            dr.rectangle([xa, cy1 - h_all, xa + max(1, bw - P(1)), cy1], fill=(120, 128, 142, 255))
            dr.rectangle([xa, cy1 - h_ts, xa + max(1, bw - P(1)), cy1], fill=CAT_COL[1])
        dr.line([(cx0, cy1), (cx1, cy1)], fill=(255, 255, 255, 70), width=1)
        for y in (1851, 1900, 1950, 1980, 2026):
            dr.text((cx0 + (y - 1851 + 0.5) * bw, cy1 + P(6)), str(y), font=F_TINY, fill=FAINT, anchor="mt")
        kx = cx1 - P(360)
        dr.rectangle([kx, cy0 - P(22), kx + P(12), cy0 - P(14)], fill=CAT_COL[1]); dr.text((kx + P(18), cy0 - P(18)), "tropical storm or stronger", font=F_TINY, fill=DIM, anchor="lm")
        dr.rectangle([kx + P(200), cy0 - P(22), kx + P(212), cy0 - P(14)], fill=(120, 128, 142)); dr.text((kx + P(218), cy0 - P(18)), "weaker or no wind record", font=F_TINY, fill=DIM, anchor="lm")
    # credit
    cred = "Data: NOAA IBTrACS v04r01, tracks via T. Hotham (MIT). Winds: 1-minute, Saffir-Simpson scale."
    dr.text((X, CH - P(14 if PORTRAIT else 26)), cred, font=F_TINY, fill=FAINT, anchor="lm")
    if HANDLE:
        dr.text((CW - X, CH - P(14 if PORTRAIT else 26)), HANDLE, font=F_LAB, fill=DIM, anchor="rm")
    return np.asarray(im)


def final_frame():
    fn = f"{HERE}/.final{'_portrait' if PORTRAIT else ''}_{PACE}.npy"
    if os.path.exists(fn) and os.path.getmtime(fn) > os.path.getmtime(__file__):
        return np.load(fn)
    s = Sim(); s.run_to(N_LEAD + N_MAIN - 1, warm=0)
    a = compose(s.image(), T_END, final=True)
    tmp = fn + f".{os.getpid()}.npy"; np.save(tmp, a); os.replace(tmp, fn)
    return a


def render_range(f0, f1, out):
    fin = final_frame()
    s = Sim(); empty = None
    with open(out, "wb") as fh:
        for f in range(f0, f1):
            if f < N_LEAD:
                if empty is None:
                    empty = compose(BASE, T0)
                t = f / FPS
                a = 0.0 if t < INTRO else min(1.0, (t - INTRO) / XFADE)
                a = a * a * (3 - 2 * a)
                fr = (fin * (1 - a) + empty * a).astype(np.uint8)
            elif f < N_LEAD + N_MAIN:
                s.run_to(f)
                fr = compose(s.image(), year_of(f))
            else:
                s.run_to(N_LEAD + N_MAIN - 1)
                s.HOT *= 0.905
                fr = compose(s.image(), T_END, final=True)
            fh.write(fr.tobytes())


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "info"
    if cmd == "info":
        print(N_FRAMES, NAME, CW, CH)
    elif cmd == "still":
        y = float(sys.argv[2]); f = int(frame_of(y))
        s = Sim(); s.run_to(f)
        Image.fromarray(compose(s.image(), year_of(f))).save(sys.argv[3])
    elif cmd == "range":
        render_range(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])

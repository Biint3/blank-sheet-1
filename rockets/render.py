"""Liftoff: every orbital launch since Sputnik, 1957-2026.  Map on top, launches per year below.

  python3 rockets/render.py still 2025.5 out.png
  python3 rockets/render.py range A B file.raw
  python3 rockets/render.py info
"""
import os, sys, math
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "world"))
from geo import W, MAP_H, X0, X1, Y0, Y1

H = W * 5 // 4
S = W / 1080
FPS = 30
HANDLE = os.environ.get("HANDLE", "")
MAP_Y = int(204 * S)
PAD = 120

CAT = ["ru", "us", "spx", "cn", "eu", "row"]                 # stack order, bottom -> top
NAME = {"ru": "USSR / Russia", "us": "US (other)", "spx": "SpaceX", "cn": "China",
        "eu": "Europe", "row": "Rest of world"}
HEX = {"ru": "#FF3B5C", "us": "#3F7BFF", "spx": "#19E0C0", "cn": "#FFF05A", "eu": "#B98CFF", "row": "#FF9433"}
RGB = {k: np.array([int(v[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255 for k, v in HEX.items()}
RGB8 = {k: tuple(int(c * 255) for c in v) for k, v in RGB.items()}
INK, INK2, INK3 = (236, 232, 226), (168, 163, 156), (112, 108, 103)
BG = np.array([0.030, 0.038, 0.054], np.float32)

d = pd.read_csv("rockets/launches.csv")
T0 = 1957.6
T_END = float(d.t.max()) + 0.02
Y_LAST = int(d.year.max())
KEYS = [(T0, 0.0), (1965.0, 4.5), (1991.0, 15.0), (2015.0, 24.0), (T_END, 39.5)]
PACE = float(os.environ.get("PACE", 1.5))            # stretches the whole timeline
KEYS = [(y, sec * PACE) for y, sec in KEYS]
INTRO, XFADE, HOLD0 = int(1.6 * FPS), int(0.7 * FPS), int(0.5 * FPS)
RUN, OUTRO = int(KEYS[-1][1] * FPS), int(5.5 * FPS)
RUN0 = INTRO + XFADE + HOLD0
N_FRAMES = RUN0 + RUN + OUTRO
_ky = np.array([k[0] for k in KEYS]); _kf = np.array([k[1] * FPS for k in KEYS])
year_at = lambda rf: float(np.interp(rf, _kf, _ky))
frame_of = lambda y: np.interp(y, _ky, _kf)

# ------------------------------------------------------------------ data
px = (X1 - X0) / W
t = d.t.values
cat = d.cat.map({c: i for i, c in enumerate(CAT)}).values
ok = d.ok.values
NPAY, NSTAR = d.npay.values, d.nstar.values
sites = sorted(d.site.unique())
sidx = d.site.map({s: i for i, s in enumerate(sites)}).values
sx = np.array([(d.x[d.site == s].iloc[0] - X0) / px for s in sites]) + PAD
sy = np.array([(Y1 - d.y[d.site == s].iloc[0]) / px for s in sites]) + PAD
f0 = frame_of(t)
rng = np.random.default_rng(11)
ang = rng.uniform(-0.75, 0.75, len(d))                 # radians from vertical: launches fan out
ln = rng.uniform(26, 50, len(d)) * S
bend = rng.uniform(-0.25, 0.25, len(d))
LIFE = 24

years = np.arange(1957, Y_LAST + 1)
PER = np.zeros((len(CAT), len(years)), int)             # final launches per category per year
np.add.at(PER, (cat, d.year.values - 1957), 1)
TOT = PER.sum(axis=0)
REC67 = int(TOT[years == 1967][0])
N_SPX25 = int(PER[CAT.index("spx"), years == 2025][0])
N_LAST = int(TOT[-1])
last_day = pd.Timestamp(Y_LAST, 1, 1) + pd.Timedelta(days=(d.t.max() - Y_LAST) * 365.25)
LAST_TXT = f"{last_day.day} {last_day.strftime('%B')}"

CAPTIONS = [
    (1957.76, 1960.3, "ru", "4 October 1957: Sputnik"),
    (1961, 1966.4, "us", "The space race: from 3 launches a year to 100 in seven years"),
    (1967, 1974.5, "ru", "1967: {rec} launches. That record stands for 54 years"),
    (1975.5, 1990.5, "ru", "The USSR flies 90 rockets a year. Plesetsk becomes the busiest spaceport in history"),
    (1992, 2003.4, "ru", "After the Soviet collapse, Russia flies a third as often"),
    (2004, 2009.5, "eu", "2004: 54 launches, the fewest since 1961"),
    (2010.5, 2015.9, "spx", "December 2015: a booster flies back and lands"),
    (2016.2, 2018.4, "cn", "China overtakes Russia"),
    (2018.8, 2021.3, "spx", "Reused rockets, and satellites by the thousand: Starlink"),
    (2021.5, 2023.6, "spx", "2021: the 1967 record finally falls"),
    (2024, 2025.95, "spx", "2025: SpaceX alone flies {spx} times, more than the whole world in any year before 2022"),
    (2026.15, 2028, "cn", "{ylast}: {nlast} launches by {last}. Four in five are American or Chinese"),
]
CAPTIONS = [(c[0], (CAPTIONS[i + 1][0] if i + 1 < len(CAPTIONS) else c[1]), c[2], c[3]) for i, c in enumerate(CAPTIONS)]   # held until the next
LABELS = [  # site, dx, dy (1080 units), anchor
    ("Cape Canaveral", 10, 4, "lm"), ("Vandenberg", -9, 8, "rm"), ("Baikonur", 9, 9, "lm"), ("Plesetsk", 9, -7, "lm"),
    ("Kourou", 9, 4, "lm"), ("Jiuquan", -4, -12, "mb"), ("Xichang", -9, 8, "rm"), ("Sriharikota", -9, 4, "rm"),
    ("Tanegashima", 10, 6, "lm"), ("Mahia", -9, 0, "rm"), ("Starbase", -8, 10, "rm"), ("Wenchang", 8, 10, "lm"),
]

# cumulative launch counts per site at every frame are needed often: precompute event order
order = np.argsort(f0)


def make_dot(r):
    half = int(math.ceil(max(r + 2, 3.0 * (1.4 * r + 1.5))))
    yy, xx = np.mgrid[-half:half + 1, -half:half + 1]
    dd = np.hypot(xx, yy)
    core = np.exp(-dd ** 2 / (2 * (r * 0.8) ** 2)) if r < 1.6 else np.clip((r + 0.6 - dd) / 1.2, 0, 1)
    return (1.1 * core + 0.20 * np.exp(-dd ** 2 / (2 * (1.4 * r + 1.5) ** 2))).astype(np.float32)


SPARK = make_dot(1.15 * S / 2 + 0.55)
_dot_cache = {}


def dot(r):
    k = round(r * 2) / 2
    if k not in _dot_cache:
        _dot_cache[k] = make_dot(max(k, 0.8))
    return _dot_cache[k]


def put(layer, x, y, spr, w):
    h = spr.shape[0] // 2
    xi, yi = int(round(x)), int(round(y))
    if yi - h < 0 or xi - h < 0 or yi + h + 1 > layer.shape[0] or xi + h + 1 > layer.shape[1]:
        return
    layer[yi - h:yi + h + 1, xi - h:xi + h + 1] += spr * w


base = np.load("world/base.npz")["rgb"]
R_SITE = 0.42 * S


def map_image(rf):
    lay = np.zeros((len(CAT) + 1, MAP_H + 2 * PAD, W + 2 * PAD), np.float32)      # last layer = failures (grey)
    done = f0 <= rf
    # --- spaceports: size = launches so far, colour = who has been flying from it lately
    tot = np.bincount(sidx[done], minlength=len(sites))
    recent = done & (f0 > rf - 9999) & (t > year_at(min(rf, RUN)) - 6)
    mix = np.zeros((len(sites), len(CAT)))
    np.add.at(mix, (sidx[recent], cat[recent]), 1)
    allm = np.zeros((len(sites), len(CAT)))
    np.add.at(allm, (sidx[done], cat[done]), 1)
    for s in range(len(sites)):
        if tot[s] == 0:
            continue
        m = mix[s] if mix[s].sum() > 0 else allm[s]
        share = m / m.sum()
        dim = 1.0 if mix[s].sum() > 0 else 0.45                 # dormant sites fade but stay on the map
        spr = dot(R_SITE * math.sqrt(tot[s]) + 0.8)
        for c in range(len(CAT)):
            if share[c] > 0:
                put(lay[c], sx[s], sy[s], spr, 0.85 * share[c] * dim)
    # --- launches in flight: a spark climbing away from the pad
    act = np.nonzero((f0 <= rf) & (f0 > rf - LIFE))[0]
    for j in act:
        u = (rf - f0[j]) / LIFE
        reach = 1.0 if ok[j] else 0.42
        layer = lay[cat[j]] if ok[j] else lay[-1]
        for k in range(9):
            uu = u - k * 0.03
            if uu < 0:
                break
            e = 1 - (1 - min(uu / reach, 1.0)) ** 2.2 if uu < reach else 1.0
            a = ang[j] + bend[j] * e
            x = sx[j] if False else sx[sidx[j]] + math.sin(a) * ln[j] * e * reach
            y = sy[sidx[j]] - math.cos(a) * ln[j] * e * reach
            fade = (1 - u) ** 1.2 if ok[j] else max(0.0, 1 - u / 0.6)
            put(layer, x, y, SPARK, 1.5 * fade * (1 - k / 9) ** 2)
        if u < 0.4:
            put(lay[cat[j]], sx[sidx[j]], sy[sidx[j]], dot(R_SITE * math.sqrt(tot[sidx[j]]) * 1.5 + 4), 0.35 * (1 - u / 0.4) ** 2)
    sl = (slice(PAD, PAD + MAP_H), slice(PAD, PAD + W))
    asum = np.zeros((MAP_H, W), np.float32); csum = np.zeros((MAP_H, W, 3), np.float32); trans = np.ones((MAP_H, W), np.float32)
    cols = [RGB[c] for c in CAT] + [np.array([0.72, 0.70, 0.68], np.float32)]
    for i, col in enumerate(cols):
        a = 1 - np.exp(-1.15 * np.maximum(lay[i][sl], 0))
        asum += a; csum += a[..., None] * col; trans *= 1 - a
    alpha = (1 - trans)[..., None]
    color = csum / np.maximum(asum, 1e-6)[..., None]
    color = color + (1 - color) * np.clip((asum - 1.0) / 3.0, 0, 0.35)[..., None]
    glow = color * alpha
    img = base * (1 - 0.94 * alpha) + glow * 0.97
    small = glow.reshape(MAP_H // 2, 2, W // 2, 2, 3).mean(axis=(1, 3))
    bl = 0.6 * ndi.gaussian_filter(small, (2.5, 2.5, 0)) + 0.4 * ndi.gaussian_filter(small, (9.0, 9.0, 0))
    bl = np.asarray(Image.fromarray((np.clip(bl, 0, 1) * 255).astype(np.uint8)).resize((W, MAP_H), Image.BILINEAR), np.float32) / 255
    return 1 - (1 - img) * (1 - 0.6 * bl)


FD = "/usr/share/fonts/opentype/inter/"
font = lambda name, size: ImageFont.truetype(FD + name + ".otf", int(round(size * S)))
F_TITLE, F_SUB, F_YEAR = font("InterDisplay-Bold", 43), font("Inter-Regular", 22), font("InterDisplay-ExtraBold", 92)
F_CAP, F_TINY = font("Inter-SemiBold", 30), font("Inter-Regular", 11)
F_CAPS = font("Inter-Medium", 17)
F_AX, F_BIG, F_NUM = font("Inter-Regular", 14), font("InterDisplay-SemiBold", 54), font("InterDisplay-SemiBold", 20)
F_SITE = font("Inter-Medium", 12.5)
P = lambda v: int(round(v * S))
F_CAPL = font("Inter-Medium", 22)

def wrap(dr, txt, fnt, maxw):
    """One line if it fits, otherwise the most balanced two-line break."""
    if dr.textlength(txt, font=fnt) <= maxw:
        return [txt]
    words = txt.split(" ")
    best = None
    for i in range(1, len(words)):
        a, b = " ".join(words[:i]), " ".join(words[i:])
        m = max(dr.textlength(a, font=fnt), dr.textlength(b, font=fnt))
        if best is None or m < best[0]:
            best = (m, [a, b])
    return best[1]


def draw_caption(dr, txt, col, a, scenario=False):
    x, y = P(41), P(128)
    lines = wrap(dr, txt, F_CAP, P(1080 - 41 - 17 - (150 if scenario else 40)))
    dr.rounded_rectangle((x, y + P(5), x + P(6), y + P(33 + 39 * (len(lines) - 1))), radius=P(3), fill=col + (int(255 * a),))
    for j, line in enumerate(lines):
        dr.text((x + P(18), y + P(39 * j)), line, font=F_CAP, fill=INK + (int(255 * a),))


CX0, CX1, CY0, CY1 = 40, 846, 800, 1268
YMAX = 350
BW = (CX1 - CX0) / len(years)


def cy(v):
    return CY1 - v / YMAX * (CY1 - CY0)


def overlay(year, rf):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    dr.text((P(40), P(34)), "Liftoff", font=F_TITLE, fill=INK)
    dr.text((P(41), P(88)), f"Every orbital launch since Sputnik: {len(d):,} rockets, {len(sites)} launch sites",
            font=F_SUB, fill=INK2)
    dr.text((P(1042), P(20)), str(int(min(year, Y_LAST + 0.999))), font=F_YEAR, fill=INK, anchor="ra", features=["tnum"])
    for y0, y1, r, txt in CAPTIONS:
        if y0 <= year <= y1:
            fn, fa, fb_ = frame_of(year), frame_of(y0), frame_of(min(y1, T_END))
            a = max(0, min(1, (fn - fa) / 12, (fb_ - fn) / 9 if fb_ < RUN - 1 else 1))
            if year >= T_END - 0.005:
                a = 1
            txt = txt.format(rec=REC67, spx=N_SPX25, ylast=Y_LAST, nlast=N_LAST, last=LAST_TXT)
            draw_caption(dr, txt, RGB8[r], a)
    # ---------------- site labels (appear with the site's first launch)
    done = f0 <= rf
    for name, dx, dy, anc in LABELS:
        s = sites.index(name)
        first = f0[sidx == s].min()
        if rf >= first:
            a = int(210 * min(1, (rf - first) / 15))
            n = int((done & (sidx == s)).sum())
            r = (R_SITE * math.sqrt(n) + 0.8) / S
            ox = dx + math.copysign(r, dx) if abs(dx) > 5 else dx
            oy = dy + math.copysign(r, dy) if abs(dy) > 8 else dy
            dr.text(((sx[s] - PAD) + P(ox), MAP_Y + (sy[s] - PAD) + P(oy)), name, font=F_SITE, fill=INK2 + (a,), anchor=anc,
                    stroke_width=P(1.2), stroke_fill=(10, 12, 16, int(a * 0.8)))
    # ---------------- chart: launches per year
    total = int(done.sum())
    dr.text((P(40), P(688)), f"{total:,}", font=F_BIG, fill=INK, features=["tnum"])
    wn = dr.textlength(f"{total:,}", font=F_BIG, features=["tnum"]) / S
    dr.text((P(40 + wn + 10), P(700)), "launches so far", font=F_CAPL, fill=INK2)
    okd = done & ok
    sats = f"{int(NPAY[okd].sum()):,}"
    dr.text((P(1040), P(688)), sats, font=F_BIG, fill=INK, features=["tnum"], anchor="ra")
    ws = dr.textlength(sats, font=F_BIG, features=["tnum"]) / S
    dr.text((P(1040 - ws - 10), P(700)), "satellites and spacecraft sent up", font=F_CAPL, fill=INK2, anchor="ra")
    if NSTAR[okd].sum() > 0:
        dr.text((P(1040 - ws - 10), P(727)), f"{int(NSTAR[okd].sum()):,} of them Starlink", font=F_AX, fill=INK3, anchor="ra")
    dr.text((P(40 + wn + 10), P(727)), "each spark = one launch · grey = failure",
            font=F_AX, fill=INK3)
    for gv in (100, 200, 300):
        dr.line((P(CX0), P(cy(gv)), P(CX1), P(cy(gv))), fill=(255, 255, 255, 22), width=max(1, P(0.5)))
        dr.text((P(CX0), P(cy(gv) - 3)), str(gv), font=F_AX, fill=INK3, anchor="ls")
    dr.text((P(CX0 + 34), P(cy(300) - 3)), "launches per year", font=F_AX, fill=INK3, anchor="ls")
    dr.line((P(CX0), P(CY1), P(CX1), P(CY1)), fill=(255, 255, 255, 60), width=max(1, P(0.6)))
    for yt in range(1960, Y_LAST + 1, 10):
        xc = CX0 + (yt - 1957 + 0.5) * BW
        dr.text((P(xc), P(CY1 + 9)), str(yt), font=F_AX, fill=INK3, anchor="ma")
    cnt = np.zeros((len(CAT), len(years)), int)
    np.add.at(cnt, (cat[done], d.year.values[done] - 1957), 1)
    yi_now = int(min(year, Y_LAST + 0.999)) - 1957
    for yi in range(yi_now + 1):
        x0 = CX0 + yi * BW + 1.2
        x1 = CX0 + (yi + 1) * BW - 1.2
        low = 0
        for c, name in enumerate(CAT):
            v = cnt[c, yi]
            if v > 0:
                ya, yb = P(cy(low + v)), P(cy(low))
                if c > 0 and low > 0:
                    yb -= max(1, P(0.6))                          # hairline gap between segments
                if yb > ya:
                    dr.rectangle((P(x0), ya, P(x1), yb), fill=RGB8[name] + (235,))
                low += v
    if yi_now >= 0 and cnt[:, yi_now].sum() > 0:
        dr.text((P(CX0 + (yi_now + 1) * BW + 4), P(cy(cnt[:, yi_now].sum()) + 1)), str(int(cnt[:, yi_now].sum())), font=F_NUM,
                fill=INK, anchor="lt", features=["tnum"])
    if year > 1968.2:                                             # the 1967 record as a reference line
        a = int(255 * min(1, (frame_of(year) - frame_of(1968.2)) / 15))
        xa = P(CX0 + (1967 - 1957 + 1) * BW + 2)
        yv = P(cy(REC67))
        for xx in range(xa, P(CX1), P(8)):
            dr.line((xx, yv, xx + P(4), yv), fill=(255, 255, 255, int(a * 0.5)), width=max(1, P(0.8)))
        dr.text((P(CX0 + (2003 - 1957) * BW), yv - P(6)), f"1967 record: {REC67}", font=F_AX, fill=INK2 + (a,), anchor="ms")
    # legend with running totals
    cum = np.bincount(cat[done], minlength=len(CAT))
    ly = 830
    for name in ["spx", "cn", "us", "ru", "eu", "row"]:
        c = CAT.index(name)
        a = 255 if cum[c] > 0 else 70
        dr.rounded_rectangle((P(896), P(ly - 5), P(906), P(ly + 5)), radius=P(2), fill=RGB8[name] + (a,))
        dr.text((P(914), P(ly - 10)), f"{cum[c]:,}", font=F_NUM, fill=INK + (a,), anchor="lm", features=["tnum"])
        dr.text((P(914), P(ly + 12)), NAME[name], font=F_AX, fill=INK2 + (a,), anchor="lm")
        ly += 50
    dr.text((P(40), P(1334)), "Orbital and deep-space launch attempts, by launch date · glow = launches from that site, coloured by who flies there now · "
            "Data: Jonathan McDowell, GCAT (planet4589.org)", font=F_TINY, fill=INK3)
    if HANDLE:
        dr.text((P(1040), P(1318)), HANDLE, font=F_TINY, fill=INK2, anchor="ra")
    return im


def frame(rf, year):
    img = np.empty((H, W, 3), np.float32); img[:] = BG
    m = map_image(rf)
    yy = np.arange(MAP_H)[:, None, None] / S
    fade = np.clip(yy / 26, 0, 1) * np.clip((MAP_H / S - yy) / 26, 0, 1)
    img[MAP_Y:MAP_Y + MAP_H] = m * fade + BG * (1 - fade)
    im = Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)).convert("RGBA")
    im.alpha_composite(overlay(year, rf))
    return im.convert("RGB")


def render_range(a, b, path):
    fin = first = None
    with open(path, "wb") as fh:
        for k in range(a, b):
            if k < INTRO + XFADE:
                if fin is None:
                    # thumbnail: the finished picture, with the last months of launches still in the air
                    fin, first = frame(float(RUN), T_END), frame(0.0, T0)
                if k < INTRO:
                    im = fin
                else:
                    u = (k - INTRO + 1) / (XFADE + 1)
                    im = Image.blend(fin, first, u * u * (3 - 2 * u))
            else:
                rf = float(np.clip(k - RUN0, 0, RUN))
                im = frame(rf + max(0, k - RUN0 - RUN), year_at(rf))
            fh.write(im.tobytes())


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "still":
        y = float(sys.argv[2])
        frame(float(frame_of(min(y, T_END))), min(y, T_END)).save(sys.argv[3])
    elif mode == "range":
        render_range(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
    else:
        print(N_FRAMES, "liftoff", W, H)

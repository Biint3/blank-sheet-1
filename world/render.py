"""The atomic age: every power reactor on Earth, 1954-2025.  Map on top, stacked chart below.

  python3 world/render.py still 2025.99 out.png
  python3 world/render.py range A B file.raw      (used by world/make_video.sh)
  python3 world/render.py info
"""
import os, sys, math
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

sys.path.insert(0, os.path.dirname(__file__))
from geo import W, MAP_H, X0, X1, Y0, Y1

S = W / 1080                              # scale of the map render (always 2160 px wide)
FPS = 30
HANDLE = os.environ.get("HANDLE", "")
WIDE = os.environ.get("LAYOUT") == "wide"      # 16:9 for LinkedIn / YouTube: map left, chart right
if WIDE:
    CW, CH, SC = 2560, 1440, 1440 / 1080       # canvas; layout units are 1920x1080
    HX, YEAR_X, CAP_W, CNT, CRED, PILL = 60, 1862, 1480, (60, 806), (60, 1046), (1436, 58)
    MAP_X, MAP_Y, MAP_WPX = int(40 * SC), int(232 * SC), int(1200 * SC)
else:
    CW, CH, SC = W, W * 5 // 4, W / 1080       # layout units are 1080x1350
    HX, YEAR_X, CAP_W, CNT, CRED, PILL = 40, 1042, 0, (40, 688), (40, 1334), (936, 130)
    MAP_X, MAP_Y, MAP_WPX = 0, int(204 * SC), W
MAP_HPX = round(MAP_H * MAP_WPX / W)
MAP_K = MAP_WPX / W                            # map render px -> canvas px
PAD = 80

REG = ["na", "we", "ee", "ea", "row", "cn"]          # stack order, bottom -> top
NAME = {"na": "North America", "we": "Western Europe", "ee": "Russia & E. Europe",
        "ea": "Japan, Korea, Taiwan", "row": "Rest of world", "cn": "China"}
HEX = {"na": "#3F7BFF", "we": "#B98CFF", "ee": "#FF3B5C", "ea": "#19E0C0", "row": "#FF9433", "cn": "#FFF05A"}
RGB = {k: np.array([int(v[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255 for k, v in HEX.items()}
RGB8 = {k: tuple(int(c * 255) for c in v) for k, v in RGB.items()}
INK, INK2, INK3 = (236, 232, 226), (168, 163, 156), (112, 108, 103)
BG = np.array([0.030, 0.038, 0.054], np.float32)

FUT = os.environ.get("FUTURE") == "1"           # FUTURE=1: continue to 2035 with the "already decided" scenario
T0, T_NOW = 1954.0, 2025.999
T_END = 2035.999 if FUT else T_NOW
XMAX = 2036 if FUT else 2026
KEYS = [(T0, 0.0), (1966.0, 3.5), (1990.0, 18.5), (2010.0, 24.5), (T_NOW, 34.5)] + ([(T_END, 43.5)] if FUT else [])
PACE = float(os.environ.get("PACE", 1.5))            # stretches the whole timeline
KEYS = [(y, sec * PACE) for y, sec in KEYS]
LONG = PACE >= 2.5
# NARR=<json>: fit the long cut to a recorded narration. The file lists the year at which each caption starts
# and, in seconds from the start of the audio, when its passage begins, plus the audio duration. The video
# then has no thumbnail intro, so the audio track starts at 0:00.
NARR = os.environ.get("NARR") if LONG else None
if NARR:
    import json
    _n = json.load(open(NARR))
    _t0, KEYS, _prev = KEYS[0][0], [], 0.0
    KEYS.append((_t0, 0.0))
    for _y, _t in zip(_n["years"], _n["starts"]):
        _prev = max(_t - 0.15, _prev + 0.3)
        KEYS.append((_y, _prev))
    KEYS.append((T_END, _n["duration"] + 1.0))
INTRO, XFADE, HOLD0 = (0, 0, 0) if NARR else (int(1.6 * FPS), int(0.7 * FPS), int(0.5 * FPS))
RUN, OUTRO = int(KEYS[-1][1] * FPS), int(5.5 * FPS)
RUN0 = INTRO + XFADE + HOLD0
N_FRAMES = RUN0 + RUN + OUTRO
B_FR, D_FR = 16, 26
_ky = np.array([k[0] for k in KEYS]); _kf = np.array([k[1] * FPS for k in KEYS])
year_at = lambda rf: float(np.interp(rf, _kf, _ky))
frame_of = lambda y: np.interp(y, _ky, _kf)

CAPTIONS = [
    (1954.4, 1959.5, "ee", "1954: the first reactor feeds a grid, at Obninsk in the USSR"),
    (1962, 1968.5, "we", "Britain, the US and France build the first fleets"),
    (1970, 1978.9, "na", "The 1970s: America connects a reactor every few months"),
    (1979.2, 1981.5, "na", "March 1979: Three Mile Island"),
    (1983, 1985.9, "we", "The 1980s: {n80} reactors open worldwide, the most of any decade"),
    (1986.25, 1989, "ee", "April 1986: Chernobyl"),
    (1990, 2001, "we", "Then the building stops. The fleet stays flat for 20 years"),
    (2002, 2010.9, "ea", "Only Asia keeps building"),
    (2011.15, 2014.5, "ea", "March 2011: Fukushima. Japan idles every reactor it has"),
    (2015, 2019.5, "cn", "China connects {cn} reactors in 15 years"),
    (2020, 2023.2, "we", "Europe closes more than it opens. Germany exits in 2023"),
    (2023.6, 2025.99, "cn", "2025: about as many reactors as in 1990. Half of those built since 2010 are Chinese"),
    (2026.3, 2029.2, "cn", "Scenario: everything now under construction gets finished"),
    (2029.6, 2032.4, "cn", "{nf} reactors are being built. Half are in China, none in North America"),
    (2032.8, 2036, "cn", "2035: {n35} reactors, more than the world has ever run"),
]
CAPTIONS_LONG = [
    (1954.4, 0, "ee", "June 1954: Obninsk, USSR | A 5 MW reactor south-west of Moscow becomes the first to feed a power grid."),
    (1957.6, 0, "we", "1956: Calder Hall, England | The first station to generate at industrial scale. A year later the US opens Shippingport, built on naval reactor technology."),
    (1963, 0, "we", "The 1960s: three countries build first | Britain, the United States and France each develop their own designs. 72 reactors run by 1970."),
    (1970, 0, "na", "The 1970s: America's build-out | US utilities order reactors by the dozen. More than a hundred of those orders are later cancelled."),
    (1973.8, 0, "we", "1973: the oil shock | France and Japan, with little oil or gas of their own, commit to nuclear."),
    (1979.2, 0, "na", "March 1979: Three Mile Island | A partial meltdown in Pennsylvania. New orders in the United States stop."),
    (1982.5, 0, "we", "The 1980s: {n80} reactors open, the most of any decade | These are the plants ordered in the 1970s. France alone connects 50 between 1977 and 1990."),
    (1986.3, 0, "ee", "April 1986: Chernobyl | The worst accident in the industry's history. Italy closes its reactors and others stop ordering."),
    (1990, 0, "we", "1990: the building stops | The orders placed before the accidents have run out. The world fleet stays flat for twenty years."),
    (1998, 0, "na", "Old reactors run longer | With almost nothing new being built, operators upgrade and extend the plants they have."),
    (2004, 0, "ea", "Only Asia keeps building | Japan and South Korea first, then China and India."),
    (2011.2, 0, "ea", "March 2011: Fukushima | A tsunami floods the Fukushima Daiichi plant. Within 14 months Japan idles every reactor it has."),
    (2013.6, 0, "we", "Germany decides to quit | Eight reactors shut in 2011. The last three follow in April 2023."),
    (2016, 0, "cn", "China connects {cn} reactors in 15 years | Almost all of them on the coast, close to the cities that need the power."),
    (2020, 0, "we", "The West retires more than it builds | In the United States and Western Europe, closures outnumber new reactors."),
    (2023.6, 2025.99, "cn", "2025: about as many reactors as in 1990 | The world has opened 94 since 2010 and closed 92. Half of the new ones are Chinese."),
    (2026.3, 0, "cn", "Scenario: everything now under construction gets finished | Only announced closures happen, and nothing merely planned is drawn. Real projects usually run late."),
    (2029.6, 0, "cn", "{nf} reactors are being built | Half are in China. None are in North America."),
    (2032.8, 2036, "cn", "2035: {n35} reactors, more than the world has ever run | A scenario, not a forecast."),
]
if LONG:
    CAPTIONS = CAPTIONS_LONG
CAPTIONS = [(c[0], (CAPTIONS[i + 1][0] if i + 1 < len(CAPTIONS) else c[1]), c[2], c[3]) for i, c in enumerate(CAPTIONS)]   # held until the next
EVENTS = [(1979.24, "Three Mile Island", "rs", -5), (1986.32, "Chernobyl", "ls", 5), (2011.19, "Fukushima", "ms", 0)]

# ------------------------------------------------------------------ data
d = pd.read_csv("world/reactors.csv")
if not FUT:
    d = d[~d.future].reset_index(drop=True)
    d.loc[d.t_out > T_END, "t_out"] = np.nan
N_HIST = int((~d.future).sum())
px = (X1 - X0) / W
t_in = d.t_in.values
t_out = d.t_out.fillna(1e9).values
idle0 = d.idle0.fillna(1e9).values
idle1 = d.idle1.fillna(1e9).values
cap = d.cap.values
reg = d.region.map({r: i for i, r in enumerate(REG)}).values

R_K = 0.085 * S
NCLS = 24
R_CLS = np.geomspace(1.1, 12 * S, NCLS)
r_true = np.maximum(R_K * np.sqrt(cap), 1.1)
cls = np.clip(np.searchsorted(R_CLS, r_true), 0, NCLS - 1)
# units of one site fan out in a small spiral so a 6-unit site reads bigger than a single reactor
key = (d.lat.round(1).astype(str) + "_" + d.lon.round(1).astype(str)).values
kidx = pd.Series(np.arange(len(d))).groupby(key).cumcount().values
ang = kidx * 2.39996
rad = 1.55 * r_true * np.sqrt(kidx)
ix = np.round((d.x.values - X0) / px + rad * np.cos(ang)).astype(int) + PAD
iy = np.round((Y1 - d.y.values) / px + rad * np.sin(ang)).astype(int) + PAD

fb = np.where(t_in < T0, -1e6, frame_of(np.clip(t_in, T0, T_END)))
fd = np.where(t_out > 1e8, 1e12, frame_of(np.clip(t_out, T0, T_END)))
fi0 = np.where(idle0 > 1e8, 1e12, frame_of(np.clip(idle0, T0, T_END)))
fi1 = np.where(idle1 > T_END, 1e12, frame_of(np.clip(idle1, T0, T_END)))
future = d.future.values
fc = frame_of(np.clip(d.t_con.fillna(1e9).values, T0, T_END))     # construction start (used for future units)

# monthly series of reactors in operation, per region
TS_T = np.arange(T0, XMAX + 0.001, 1 / 12)
TS = np.zeros((len(REG), len(TS_T)))
for k, t in enumerate(TS_T):
    on = (t_in <= t) & (t_out > t) & ~((idle0 <= t) & (idle1 > t))
    TS[:, k] = np.bincount(reg[on], minlength=len(REG))
STACK = np.cumsum(TS, axis=0)
N80 = int(((t_in >= 1980) & (t_in < 1990)).sum())
NCN = int(((d.region == "cn") & (t_in >= 2010) & ~future).sum())
NF = int(future.sum())
N35 = int(STACK[-1, -1])


def make_sprite(r, kind="dot"):
    halo_s = 1.5 * r + 1.2
    half = int(math.ceil(max(r + 2, 3.2 * halo_s if kind == "dot" else r + 4)))
    yy, xx = np.mgrid[-half:half + 1, -half:half + 1]
    dd = np.hypot(xx, yy)
    if kind == "ring":
        return np.exp(-((dd - r) / max(1.1, 0.16 * r)) ** 2).astype(np.float32)
    core = np.exp(-dd ** 2 / (2 * (r * 0.8) ** 2)) if r < 1.6 else np.clip((r + 0.6 - dd) / 1.2, 0, 1)
    return (1.25 * core + 0.12 * min(1.0, r / 3) * np.exp(-dd ** 2 / (2 * halo_s ** 2))).astype(np.float32)


SPR = [make_sprite(r) for r in R_CLS]
RING = [make_sprite(r, "ring") for r in R_CLS]
FLASH = [make_sprite(r * 2.2) for r in R_CLS]


def stamp(layer, idxs, sprites, weights):
    for j, wgt in zip(idxs, weights):
        if wgt <= 0.003:
            continue
        s = sprites[cls[j]]
        h = s.shape[0] // 2
        y, x = iy[j], ix[j]
        if y - h < 0 or x - h < 0 or y + h + 1 > layer.shape[0] or x + h + 1 > layer.shape[1]:
            continue
        layer[y - h:y + h + 1, x - h:x + h + 1] += s * wgt


base = np.load("world/base.npz")["rgb"]


def map_image(rf):
    """Map band (MAP_H x W) for run-frame rf. Stateless: all ~650 reactors are re-stamped."""
    lay = np.zeros((len(REG), MAP_H + 2 * PAD, W + 2 * PAD), np.float32)
    ghost = np.zeros((MAP_H + 2 * PAD, W + 2 * PAD), np.float32)
    u = np.clip((rf - fb) / B_FR, 0, 1)
    v = np.clip((rf - fd) / D_FR, 0, 1)
    a_idle = np.clip((rf - fi0) / 10, 0, 1) * (1 - np.clip((rf - fi1) / 10, 0, 1))
    wgt = (1 - (1 - u) ** 3) * (1 - v) ** 1.5 * (1 - 0.94 * a_idle)
    fl = 0.5 * (1 - u) ** 2 * np.clip(u * 6, 0, 1) * (rf >= fb)
    fl += 0.45 * np.clip((rf - fi1) / 6, 0, 1) * np.clip(1 - (rf - fi1) / 24, 0, 1) ** 2      # restart flash
    alive = rf >= fb
    # reactors under construction: a faint coloured ring until they connect
    build = future & (rf >= fc) & ~alive
    for i in range(len(REG)):
        idx = np.nonzero(build & (reg == i))[0]
        stamp(lay[i], idx, RING, np.clip((rf - fc[idx]) / 12, 0, 1) * 0.55)
    for i in range(len(REG)):
        idx = np.nonzero(alive & (reg == i))[0]
        stamp(lay[i], idx, SPR, wgt[idx])
        stamp(lay[i], idx, FLASH, fl[idx])
    idx = np.nonzero(v > 0)[0]
    stamp(ghost, idx, RING, 0.8 * v[idx])
    # idle reactors keep a faint outline so they read as "there, but off"
    idx = np.nonzero(alive & (a_idle > 0) & (v == 0))[0]
    stamp(ghost, idx, RING, 0.6 * a_idle[idx])
    sl = (slice(PAD, PAD + MAP_H), slice(PAD, PAD + W))
    asum = np.zeros((MAP_H, W), np.float32); csum = np.zeros((MAP_H, W, 3), np.float32); trans = np.ones((MAP_H, W), np.float32)
    for i, r in enumerate(REG):
        a = 1 - np.exp(-1.15 * np.maximum(lay[i][sl], 0))
        asum += a; csum += a[..., None] * RGB[r]; trans *= 1 - a
    alpha = (1 - trans)[..., None]
    color = csum / np.maximum(asum, 1e-6)[..., None]
    color = color + (1 - color) * np.clip((asum - 1.0) / 3.0, 0, 0.35)[..., None]
    glow = color * alpha
    img = base * (1 - 0.94 * alpha) + glow * 0.97
    ga = (1 - np.exp(-np.maximum(ghost[sl], 0)))[..., None] * 0.40 * (1 - alpha)
    img = img * (1 - ga) + np.array([0.80, 0.78, 0.76], np.float32) * ga
    hh, ww = MAP_H // 2 * 2, W // 4 * 4
    small = glow[:hh // 2 * 2].reshape(hh // 2, 2, W // 2, 2, 3).mean(axis=(1, 3))
    bl = 0.6 * ndi.gaussian_filter(small, (2.5, 2.5, 0)) + 0.4 * ndi.gaussian_filter(small, (9.0, 9.0, 0))
    bl = np.asarray(Image.fromarray((np.clip(bl, 0, 1) * 255).astype(np.uint8)).resize((W, MAP_H), Image.BILINEAR), np.float32) / 255
    return 1 - (1 - img) * (1 - 0.5 * bl)


FD = "/usr/share/fonts/opentype/inter/"
font = lambda name, size: ImageFont.truetype(FD + name + ".otf", int(round(size * SC)))
F_TITLE, F_SUB, F_YEAR = font("InterDisplay-Bold", 43), font("Inter-Regular", 22), font("InterDisplay-ExtraBold", 92)
F_CAP, F_LAB, F_TINY = font("Inter-SemiBold", 30), font("Inter-Medium", 16.5), font("Inter-Regular", 11)
F_AX, F_BIG, F_NUM = font("Inter-Regular", 14), font("InterDisplay-SemiBold", 54), font("InterDisplay-SemiBold", 20)
P = lambda v: int(round(v * SC))
F_CAPL = font("Inter-Medium", 22)
F_BODY = font("Inter-Regular", 22)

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
    txt, _, body = txt.partition(" | ")              # "headline | context": context is shown in the 16:9 long cut
    x, y = P(HX + 1), P(128 if not (WIDE and LONG) else 120)
    lines = wrap(dr, txt, F_CAP, P(CAP_W or 1080 - 41 - 17 - (150 if scenario else 40)))
    dr.rounded_rectangle((x, y + P(5), x + P(6), y + P(33 + 39 * (len(lines) - 1))), radius=P(3), fill=col + (int(255 * a),))
    for j, line in enumerate(lines):
        dr.text((x + P(18), y + P(39 * j)), line, font=F_CAP, fill=INK + (int(255 * a),))
    by = y + P(39 * len(lines) + 4)
    for line in (wrap(dr, body, F_BODY, P(CAP_W)) if body and WIDE else []):
        dr.text((x + P(18), by), line, font=F_BODY, fill=INK2 + (int(255 * a),)); by += P(28)


CX0, CX1, CY0, CY1 = (1300, 1700, 250, 968) if WIDE else (40, 868, 790, 1268)          # chart plot box (1080 units)
YMAX = 500 if os.environ.get('FUTURE') == '1' else 480


def cx(t):
    return CX0 + (t - T0) / (XMAX - T0) * (CX1 - CX0)


def cy(v):
    return CY1 - v / YMAX * (CY1 - CY0)


def overlay(year):
    im = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    dr.text((P(HX), P(34)), "The atomic age", font=F_TITLE, fill=INK)
    dr.text((P(HX + 1), P(88)), (f"All {N_HIST} power reactors ever connected, and the {NF} being built" if FUT else f"All {N_HIST} nuclear power reactors ever connected to a grid"),
            font=F_SUB, fill=INK2)
    dr.text((P(YEAR_X), P(20)), str(int(min(year, int(T_END)))), font=F_YEAR, fill=INK, anchor="ra", features=["tnum"])
    for y0, y1, r, txt in CAPTIONS:
        if y0 <= year <= y1:
            fn, f0, f1 = frame_of(year), frame_of(y0), frame_of(y1)
            a = max(0, min(1, (fn - f0) / 12, (f1 - fn) / 9 if f1 < RUN - 1 else 1))
            if year >= T_END - 0.01:
                a = 1
            draw_caption(dr, txt.format(n80=N80, cn=NCN, nf=NF, n35=N35), RGB8[r], a, FUT)
    # ---------------- chart
    k = int(np.clip(np.searchsorted(TS_T, year, side="right") - 1, 0, len(TS_T) - 1))
    total = int(STACK[-1, k])
    dr.text((P(CNT[0]), P(CNT[1])), f"{total}", font=F_BIG, fill=INK, features=["tnum"])
    wn = dr.textlength(f"{total}", font=F_BIG, features=["tnum"]) / SC
    dr.text((P(CNT[0] + wn + 10), P(CNT[1] + 12)), "reactors in operation", font=F_CAPL, fill=INK2)
    dr.text((P(CNT[0] + wn + 10), P(CNT[1] + 39)), "rings = shut down · faint = idled (Japan after 2011) · dot area = capacity", font=F_AX, fill=INK3)
    for gv in (100, 200, 300, 400):
        dr.line((P(CX0), P(cy(gv)), P(CX1), P(cy(gv))), fill=(255, 255, 255, 22), width=max(1, P(0.5)))
        dr.text((P(CX0), P(cy(gv) - 3)), str(gv), font=F_AX, fill=INK3, anchor="ls")
    dr.line((P(CX0), P(CY1), P(CX1), P(CY1)), fill=(255, 255, 255, 60), width=max(1, P(0.6)))
    for yt in range(1960, XMAX, 10):
        dr.line((P(cx(yt)), P(CY1), P(cx(yt)), P(CY1 + 5)), fill=(255, 255, 255, 60), width=max(1, P(0.6)))
        dr.text((P(cx(yt)), P(CY1 + 9)), str(yt), font=F_AX, fill=INK3, anchor="ma")
    xs = [cx(t) * SC for t in TS_T[:k + 1]]
    if k > 0:
        lower = np.zeros(k + 1)
        for i, r in enumerate(REG):
            upper = STACK[i, :k + 1]
            top = [(x, cy(v) * SC) for x, v in zip(xs, upper)]
            bot = [(x, cy(v) * SC) for x, v in zip(xs, lower)]
            dr.polygon(top + bot[::-1], fill=RGB8[r] + (150,))
            dr.line(top, fill=RGB8[r] + (255,), width=P(1.4), joint="curve")
            lower = upper
    if FUT and year > T_NOW:
        # the projected part of the chart is veiled, with a marker at "today"
        veil = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
        ImageDraw.Draw(veil).rectangle((P(cx(2026)), P(CY0 + 24), P(cx(min(year, T_END))) + P(2), P(CY1) - 1), fill=(8, 10, 14, 105))
        im.alpha_composite(veil)
        dr = ImageDraw.Draw(im)
        xe = P(cx(2026))
        dr.line((xe, P(CY0 + 22), xe, P(CY1)), fill=(255, 255, 255, 150), width=max(1, P(0.8)))
        dr.text((xe + P(5), P(CY0 + 16)), "scenario", font=F_AX, fill=INK2, anchor="ls")
        dr.rounded_rectangle((P(PILL[0]), P(PILL[1]), P(PILL[0] + 104), P(PILL[1] + 28)), radius=P(4), outline=RGB8["cn"] + (255,), width=max(1, P(1)))
        dr.text((P(PILL[0] + 52), P(PILL[1] + 14.5)), "SCENARIO", font=F_AX, fill=RGB8["cn"] + (255,), anchor="mm")
    for te, lab, anc, dx in EVENTS:
        if year >= te:
            a = int(255 * min(1, (frame_of(year) - frame_of(te)) / 10))
            xe = P(cx(te))
            for yy in range(P(CY0 + 2 if anc != 'ms' else CY0 + 22), P(CY1), P(7)):
                dr.line((xe, yy, xe, yy + P(3.5)), fill=(255, 255, 255, int(a * 0.55)), width=max(1, P(0.8)))
            dr.text((xe + P(dx), P(CY0 + 16)), lab, font=F_AX, fill=INK2 + (a,), anchor=anc)
    # direct labels on the leading edge, spaced so they never collide
    mids, lower = [], 0.0
    for i, r in enumerate(REG):
        mids.append(cy((lower + STACK[i, k]) / 2)); lower = STACK[i, k]
    ys = list(mids)
    gap = 41
    for i in range(1, len(ys)):                # REG is bottom->top, so y decreases
        ys[i] = min(ys[i], ys[i - 1] - gap)
    shift = max(0, (CY0 + 14) - ys[-1])
    ys = [min(y + shift, CY1 - 16 - gap * i) for i, y in enumerate(ys)]
    lx = max(cx(TS_T[k]), CX0 + 6) + 14
    lx = min(lx, CX1 + 14)
    for i, r in enumerate(REG):
        a = 255 if TS[i, k] > 0 else 70
        dr.ellipse((P(lx), P(ys[i] - 4.5), P(lx + 9), P(ys[i] + 4.5)), fill=RGB8[r] + (a,))
        dr.text((P(lx + 15), P(ys[i] - 8)), f"{int(TS[i, k])}", font=F_NUM, fill=INK + (a,), anchor="lm", features=["tnum"])
        dr.text((P(lx + 15), P(ys[i] + 9)), NAME[r], font=F_AX, fill=INK2 + (a,), anchor="lm")
    credit = ("Japan's idled units are not counted while offline · Data: IAEA PRIS / WNA via GeoNuclearData, updated by hand · "
              "Scenario: units under construction finish on schedule; only announced closures happen" if FUT else
              "Reactors counted while able to operate; Japan's idled units are not counted while offline · "
              "Data: IAEA PRIS / WNA via GeoNuclearData, updated by hand through 2025")
    dr.text((P(CRED[0]), P(CRED[1])), credit, font=F_TINY, fill=INK3)
    if HANDLE:
        dr.text((P(1880 if WIDE else 1040), P(CRED[1])), HANDLE, font=F_TINY, fill=INK2, anchor="ra")
    return im


def frame(rf, year):
    img = np.empty((CH, CW, 3), np.float32); img[:] = BG
    m = map_image(rf)
    # soften the map band's top and bottom edges into the background
    yy = np.arange(MAP_H)[:, None, None] / S
    fade = np.clip(yy / 26, 0, 1) * np.clip((MAP_H / S - yy) / 26, 0, 1)
    m = m * fade + BG * (1 - fade)
    if WIDE:
        xx = np.arange(W)[None, :, None] / S
        m = m * np.clip(xx / 26, 0, 1) * np.clip((W / S - xx) / 26, 0, 1) + BG * (1 - np.clip(xx / 26, 0, 1) * np.clip((W / S - xx) / 26, 0, 1))
        m = np.asarray(Image.fromarray((np.clip(m, 0, 1) * 255 + 0.5).astype(np.uint8)).resize((MAP_WPX, MAP_HPX), Image.LANCZOS), np.float32) / 255
    img[MAP_Y:MAP_Y + MAP_HPX, MAP_X:MAP_X + MAP_WPX] = m
    im = Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)).convert("RGBA")
    im.alpha_composite(overlay(year))
    return im.convert("RGB")


def render_range(a, b, path):
    fin = first = None
    with open(path, "wb") as fh:
        for k in range(a, b):
            if k < INTRO + XFADE:
                if fin is None:
                    fin, first = frame(RUN + 10_000, T_END), frame(0.0, T0)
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
        frame(float(frame_of(y)) + (10_000 if y >= T_END - 0.1 else 0), y).save(sys.argv[3])
    elif mode == "range":
        render_range(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
    else:
        print(N_FRAMES, ("the_atomic_age_2035" if FUT else "the_atomic_age") + ("_wide" if WIDE else "") + ("_long" if PACE >= 2.5 else ""), CW, CH)

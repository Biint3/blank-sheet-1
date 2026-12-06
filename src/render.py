"""Render the animation frames and pipe them to ffmpeg.

  python3 src/render.py still 2025 out.png      # one frame at a given (fractional) year
  python3 src/render.py video out.mp4 [nproc]   # full animation
"""
import os, sys, subprocess, math
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

sys.path.insert(0, os.path.dirname(__file__))
from frame import W, H, X0, X1, Y0, Y1, WIDE

S = H / 1080 if WIDE else W / 1080  # layout units: 1080x1350 (portrait) or 1920x1080 (wide)
FPS = 30
PAD = 96
HANDLE = os.environ.get("HANDLE", "")

FUELS = ["hydro", "coal", "gas", "nuclear", "wind", "solar", "bio"]
LABEL = {"hydro": "Hydro", "coal": "Coal", "gas": "Gas & oil", "nuclear": "Nuclear",
         "wind": "Wind", "solar": "Solar", "bio": "Bio & other"}
HEX = {"hydro": "#3F7BFF", "coal": "#FF3B5C", "gas": "#FF9433", "nuclear": "#B98CFF",
       "wind": "#19E0C0", "solar": "#FFF05A", "bio": "#BDB5AA"}
RGB = {k: np.array([int(v[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255 for k, v in HEX.items()}
DRAW_ORDER = ["bio", "hydro", "gas", "coal", "nuclear", "solar", "wind"]
GAIN = {"hydro": 1.25, "coal": 1.15, "gas": 1.0, "nuclear": 1.25, "wind": 1.0, "solar": 0.95, "bio": 0.7}

INK = (236, 232, 226)
INK2 = (168, 163, 156)
INK3 = (112, 108, 103)

# ------------------------------------------------------------------ variants
T_END = 2025.999
VARIANTS = {
    "all": dict(
        out="europe_switches_on", title="Europe switches on",
        subtitle="{n:,} power plants, by the year they opened — and closed",
        fuels=FUELS, r_scale=1.0, footer="board", plants="data/plants.csv", base="data/base.npz",
        keys=[(1900.0, 0.0), (1950.0, 3.5), (1975.0, 9.5), (2000.0, 17.0), (T_END, 36.0)],
        captions=[
            (1903, 1938, "hydro", "First came water: the Alps and Scandinavia"),
            (1952, 1972, "coal", "Then coal, built on top of the coalfields"),
            (1977.5, 1990.5, "nuclear", "France switches on {fr} reactors in 14 years"),
            (1992, 2005.5, "gas", "The dash for gas"),
            (2006.5, 2010.8, "wind", "Wind takes off: Germany, Spain, Denmark"),
            (2011.1, 2012.6, "nuclear", "2011: Germany shuts 8 reactors after Fukushima"),
            (2014.2, 2018.5, "wind", "Wind moves offshore into the North Sea"),
            (2019.2, 2022.2, "solar", "Solar farms spread from the south"),
            (2022.3, 2024.75, "coal", "Coal: down more than a third since 2010. UK shut its last plant in 2024"),
            (2025.3, 2026, "wind", "2025: wind is now Europe's largest fleet by capacity"),
        ],
        credit="Dot area = capacity · rings = closed plants · plants ≥ 1 MW, rooftop solar and long-gone early plants not shown · "
               "Data: powerplantmatching (PyPSA), IAEA PRIS, WRI",
        # long cut (PACE >= 2.5): its own timeline in seconds and "headline | context" captions
        keys_long=[(1900.0, 0.0), (1950.0, 24.0), (1975.0, 50.0), (2000.0, 82.0), (T_END, 160.0)],
        captions_long=[
            (1900.2, 0, "hydro", "1900: electricity is local | Small hydro stations power nearby towns and factories. There is no grid to carry it further."),
            (1910, 0, "hydro", "First came water | Mountain rivers are the cheapest power there is. The Alps, the Pyrenees and Scandinavia electrify first."),
            (1925, 0, "hydro", "The 1920s: the grid arrives | High-voltage lines begin to link regions, so power stations no longer have to sit next to their customers."),
            (1939, 0, "coal", "1939–1945 | War stops most building. The reconstruction that follows runs largely on coal."),
            (1950, 0, "coal", "Then coal, on top of the coalfields | The Ruhr, Silesia, the English Midlands. It is cheaper to move electricity than to move coal."),
            (1956, 0, "nuclear", "1956: Calder Hall, England | The first nuclear station to feed a national grid at industrial scale. Britain builds a fleet of small gas-cooled reactors."),
            (1960, 0, "hydro", "By 1960, 38% of today's hydro already exists | The best valleys are dammed early. From here hydro grows slowly."),
            (1965, 0, "coal", "The 1960s: bigger and bigger | Electricity demand roughly doubles every decade, and power stations grow with it."),
            (1973, 0, "gas", "1973: the oil shock | Oil prices quadruple in months. Governments look for power that does not depend on imported oil."),
            (1977.5, 0, "nuclear", "France switches on {fr} reactors in 14 years | The Messmer plan, 1977 to 1990. Nothing else on this map happens that fast until solar in the 2020s."),
            (1986.3, 0, "nuclear", "April 1986: Chernobyl | Italy votes to close its reactors. Across Western Europe, new orders dry up."),
            (1990, 0, "gas", "The dash for gas | North Sea gas, opened-up markets and efficient new turbines: 78 GW of gas plants in 1990, 220 GW by 2010."),
            (2000, 0, "wind", "2000: Germany guarantees a price for green power | Wind farms spread across northern Germany, Denmark and Spain."),
            (2005, 0, "coal", "2005: the EU puts a price on carbon | Every tonne of CO₂ from a power station now needs a permit. For years the price stays low."),
            (2009, 0, "solar", "Solar's first boom | Generous tariffs in Germany, Italy, Spain and Czechia. Over the next decade panel prices fall by more than 80%."),
            (2011.2, 0, "nuclear", "March 2011: Fukushima | Germany shuts 8 reactors within days and decides to close the rest."),
            (2014.2, 0, "wind", "Wind moves offshore | The North Sea becomes Europe's biggest building site for power."),
            (2018, 0, "coal", "Coal starts to close | A rising carbon price and cheap renewables push old plants into losses. More than a third of the fleet has shut since 2010."),
            (2022.0, 0, "solar", "2022: the gas crisis | Russia cuts its pipeline gas. Europe answers with record solar building."),
            (2024.0, 0, "coal", "September 2024: Britain closes its last coal plant | The country where coal power began ran on it for 142 years."),
            (2025.4, 2026, "wind", "2025: wind is Europe's largest fleet by capacity | Capacity is not output: over a year, a GW of wind produces about a third of what a GW of nuclear does."),
        ]),
    "nuclear": dict(
        out="europe_nuclear_age", title="Europe's nuclear age",
        subtitle="Every power reactor, from the day it started to the day it shut",
        fuels=["nuclear"], r_scale=2.1, footer="focus", plants="data/plants_nuclear.csv", base="data/base_full.npz",
        noun="reactors", ring_min=0,
        keys=[(1954.0, 0.0), (1970.0, 4.0), (1977.0, 7.0), (1991.0, 16.0), (2010.0, 22.0), (T_END, 34.0)],
        captions=[
            (1954.5, 1958.5, "nuclear", "1954: Obninsk, USSR. 1956: Calder Hall, UK"),
            (1964, 1972, "nuclear", "Britain builds first, with small gas-cooled reactors"),
            (1977.5, 1985.8, "nuclear", "France: {fr} reactors in 14 years"),
            (1986.2, 1988.5, "nuclear", "April 1986: Chernobyl"),
            (1990.0, 1999, "nuclear", "1990: the reactor count peaks. Building almost stops"),
            (2001, 2010.5, "nuclear", "Since 1990, closures outnumber openings almost 3 to 1"),
            (2011.1, 2013.5, "nuclear", "2011: Germany shuts 8 reactors after Fukushima"),
            (2018.8, 2022.8, "nuclear", "22 closed since 2020. 6 opened"),
            (2022.9, 2024.6, "nuclear", "April 2023: Germany switches off its last three"),
            (2025.4, 2026, "nuclear", "2025: France runs more than a third of Europe's reactors"),
        ],
        credit="Dot area = capacity · rings = closed reactors · commercial power reactors, by first-operation and shutdown date · "
               "Data: IAEA PRIS / WNA via GeoNuclearData"),
    "nuclear_future": dict(
        out="europe_nuclear_age_2035", t_end=2035.999, title="Europe's nuclear age",
        subtitle="Every power reactor ever run — and what is already decided to 2035",
        fuels=["nuclear"], r_scale=2.1, footer="focus", plants="data/plants_nuclear_future.csv", base="data/base_full.npz",
        noun="reactors", ring_min=0,
        keys=[(1954.0, 0.0), (1970.0, 4.0), (1977.0, 7.0), (1991.0, 16.0), (2010.0, 22.0), (2025.999, 34.0), (2035.999, 44.0)],
        captions=[
            (1954.5, 1958.5, "nuclear", "1954: Obninsk, USSR. 1956: Calder Hall, UK"),
            (1964, 1972, "nuclear", "Britain builds first, with small gas-cooled reactors"),
            (1977.5, 1985.8, "nuclear", "France: {fr} reactors in 14 years"),
            (1986.2, 1988.5, "nuclear", "April 1986: Chernobyl"),
            (1990.0, 1999, "nuclear", "1990: the reactor count peaks. Building almost stops"),
            (2001, 2010.5, "nuclear", "Since 1990, closures outnumber openings almost 3 to 1"),
            (2011.1, 2013.5, "nuclear", "2011: Germany shuts 8 reactors after Fukushima"),
            (2018.8, 2022.8, "nuclear", "22 closed since 2020. 6 opened"),
            (2022.9, 2024.6, "nuclear", "April 2023: Germany switches off its last three"),
            (2026.3, 2028.0, "nuclear", "Scenario: units under construction finish, announced closures happen"),
            (2028.6, 2030.9, "nuclear", "Britain retires its last gas-cooled reactors. Spain starts its phase-out"),
            (2031.6, 2036, "nuclear", "2035: fewer reactors in Europe, while the world total hits a record"),
        ],
        credit="Dot area = capacity · rings = closed reactors · "
               "Scenario after 2025: units under construction finish, only announced closures · Data: IAEA PRIS / WNA via GeoNuclearData"),
    "coal": dict(
        out="europe_coal_rise_and_fall", title="The rise and fall of coal",
        subtitle="Europe's coal power plants, by the year they opened — and closed",
        fuels=["coal"], r_scale=1.75, footer="focus", plants="data/plants.csv", base="data/base.npz",
        noun="plants", ring_min=0,
        keys=[(1950.0, 0.0), (1990.0, 10.0), (2010.0, 15.0), (T_END, 30.0)],
        captions=[
            (1951, 1962, "coal", "Coal plants are built where the coal is"),
            (1963, 1975, "coal", "The Ruhr, Silesia, the English Midlands"),
            (1977, 1989, "coal", "Lignite giants: Bełchatów, Maritsa, Kozani"),
            (1992, 2009, "coal", "For two decades the fleet barely changes"),
            (2012.5, 2016.5, "coal", "Then the closures begin"),
            (2017, 2020.5, "coal", "Spain, Portugal, France: nearly gone"),
            (2021, 2024.2, "coal", "More than a third of the fleet has closed since 2010"),
            (2024.7, 2026, "coal", "2024: Britain, where coal power began, shuts its last plant"),
        ],
        credit="Dot area = capacity · rings = closed plants · hard coal and lignite · plants demolished before ~2000 are mostly missing from open data · "
               "Data: powerplantmatching (PyPSA)"),
    "renewables": dict(
        out="europe_wind_and_solar", title="25 years of wind and sun",
        subtitle="Every wind and solar farm above 1 MW, by the year it switched on",
        fuels=["wind", "solar"], r_scale=1.3, footer="focus", plants="data/plants.csv", base="data/base.npz",
        noun="sites", ring_min=1e9,
        keys=[(2000.0, 0.0), (2010.0, 8.0), (T_END, 28.0)],
        captions=[
            (2000.3, 2004.5, "wind", "2000: wind power means Denmark and northern Germany"),
            (2005, 2009.5, "wind", "Spain joins: 20 GW of wind in a decade"),
            (2010, 2012.8, "solar", "First solar parks: Germany, Italy, Spain, Czechia"),
            (2013.3, 2017.5, "wind", "Wind moves offshore into the North Sea"),
            (2018.2, 2021.5, "solar", "Solar gets cheap. Spain takes off again"),
            (2022, 2024.3, "solar", "Poland, Greece, the Netherlands: solar everywhere"),
            (2024.7, 2026, "wind", "2025: 14 times the wind and solar capacity of 2005"),
        ],
        credit="Dot area = capacity · plants ≥ 1 MW; rooftop solar (most of Europe's solar) not shown · "
               "Data: powerplantmatching (PyPSA)"),
    "renewables_future": dict(
        out="europe_wind_and_solar_2030", t_end=2030.999, title="Wind and sun, to 2030",
        subtitle="Every wind and solar farm above 1 MW — and what the 2030 targets add",
        fuels=["wind", "solar"], r_scale=1.3, footer="focus", plants="data/plants_renew_future.csv", base="data/base.npz",
        noun="sites", ring_min=1e9,
        keys=[(2000.0, 0.0), (2010.0, 8.0), (2025.999, 28.0), (2030.999, 37.0)],
        captions=[
            (2000.3, 2004.5, "wind", "2000: wind power means Denmark and northern Germany"),
            (2005, 2009.5, "wind", "Spain joins: 20 GW of wind in a decade"),
            (2010, 2012.8, "solar", "First solar parks: Germany, Italy, Spain, Czechia"),
            (2013.3, 2017.5, "wind", "Wind moves offshore into the North Sea"),
            (2018.2, 2021.5, "solar", "Solar gets cheap. Spain takes off again"),
            (2022, 2024.3, "solar", "Poland, Greece, the Netherlands: solar everywhere"),
            (2024.7, 2025.99, "wind", "2025: 14 times the wind and solar capacity of 2005"),
            (2026.2, 2028.2, "solar", "Scenario: Europe hits its national 2030 targets"),
            (2028.4, 2030.2, "wind", "That means adding in 5 years nearly as much as in the last 25"),
            (2030.3, 2031, "wind", "2030: wind and solar both double from 2024. New sites are illustrative"),
        ],
        credit="Dot area = capacity · plants ≥ 1 MW, no rooftop solar · after 2025: growth implied by EU national plans (wind ×1.95, solar ×1.98 vs 2024), "
               "illustrative sites · Data: powerplantmatching, Ember"),
}
CFG = VARIANTS[os.environ.get("VARIANT", "all")]
T_END = CFG.get("t_end", 2025.999)
X_END = int(T_END) + 1
SHOW = CFG["fuels"]

# ------------------------------------------------------------------ timeline
PACE = float(os.environ.get("PACE", 1.5))            # stretches the whole timeline; 1.0 = the original fast cut
LONG = PACE >= 2.5 and "keys_long" in CFG
KEYS = CFG["keys_long"] if LONG else [(y, sec * PACE) for y, sec in CFG["keys"]]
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
T0 = KEYS[0][0]
INTRO = 0 if NARR else int(1.6 * FPS)            # final picture shown first (the thumbnail), then rewind
XFADE = 0 if NARR else int(0.7 * FPS)
HOLD0 = 0 if NARR else int(0.5 * FPS)
RUN = int(KEYS[-1][1] * FPS)
OUTRO = int(5.5 * FPS)
N_FRAMES = INTRO + XFADE + HOLD0 + RUN + OUTRO
RUN0 = INTRO + XFADE + HOLD0
B_FR, D_FR = 16, 26               # birth / death animation length in frames
_ky = np.array([k[0] for k in KEYS]); _kf = np.array([k[1] * FPS for k in KEYS])


def year_at(run_frame):
    return float(np.interp(run_frame, _kf, _ky))


def frame_of(year):
    return np.interp(year, _ky, _kf)


# each caption stays up until the next one takes over, so nothing flashes by
_c = CFG["captions_long"] if LONG else CFG["captions"]
CAPTIONS = [(y0, (_c[i + 1][0] if i + 1 < len(_c) else y1), fu, txt) for i, (y0, y1, fu, txt) in enumerate(_c)]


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

# ------------------------------------------------------------------ data
d = pd.read_csv(CFG["plants"])
d = d[d.fuel.isin(SHOW)]
d["px"] = (d.x - X0) / (X1 - X0) * W
d["py"] = (Y1 - d.y) / (Y1 - Y0) * H
if WIDE:
    d = d[(d.px > 0.36 * W) & (d.px < W + 20) & (d.py > -20) & (d.py < H + 20)].reset_index(drop=True)   # nothing under the text panel
else:
    d = d[(d.px > -20) & (d.px < W + 20) & (d.py > -20) & (d.py < 1228 * S)].reset_index(drop=True)   # nothing under the footer
t_in = d.t_in.values
t_out = np.where(np.isnan(d.t_out.values), 1e9, d.t_out.values)
cap = d.cap.values
fuel_idx = d.fuel.map({f: i for i, f in enumerate(FUELS)}).values
fb = frame_of(np.clip(t_in, T0, T_END))          # birth frame (run-relative, float)
fb = np.where(t_in < T0, -1e6, fb)
fd = np.where(t_out > 1e8, 1e12, frame_of(np.clip(t_out, T0, T_END)))
fd = np.where(t_out < T0, -1e6, fd)
ix = np.round(d.px.values).astype(int) + PAD
iy = np.round(d.py.values).astype(int) + PAD

# capacity time series for the scoreboard (GW)
TS_T = np.arange(T0, X_END + 0.001, 1 / 12)
TS_N = np.zeros((len(FUELS), len(TS_T)))   # operating count
TS_C = np.zeros((len(FUELS), len(TS_T)))   # cumulative closed count
TS = np.zeros((len(FUELS), len(TS_T)))
for i in range(len(FUELS)):
    m = fuel_idx == i
    a = np.searchsorted(np.sort(t_in[m]), TS_T, side="right")
    cin = np.concatenate([[0], np.cumsum(cap[m][np.argsort(t_in[m])])])[a]
    b = np.searchsorted(np.sort(t_out[m]), TS_T, side="right")
    cout = np.concatenate([[0], np.cumsum(cap[m][np.argsort(t_out[m])])])[b]
    TS[i] = (cin - cout) / 1e3
    TS_N[i] = a - b
    TS_C[i] = b
TS_MAX = max(TS.max(), 1e-9)
_all = pd.read_csv("data/plants.csv")
_fr = _all[(_all.fuel == "nuclear") & (_all.country == "France") & (_all.t_in >= 1977) & (_all.t_in < 1991)]
FR_N = len(_fr)

# ------------------------------------------------------------------ sprites
R_K = 0.128 * S * CFG["r_scale"]           # px radius per sqrt(MW) at render scale (W=2160 -> 0.29)
R_MIN = 0.95
NCLS = 30
RING_MIN = CFG.get("ring_min", 40)
R_CLS = np.geomspace(R_MIN, 46 * S / 2, NCLS)
r_true = R_K * np.sqrt(cap)
cls = np.clip(np.searchsorted(R_CLS, r_true), 0, NCLS - 1)
amp = np.clip((r_true / R_MIN) ** 2, 0.16, 1.0)


def make_sprite(r, kind="dot"):
    halo_s = 1.5 * r + 1.2
    half = int(math.ceil(max(r + 2, 3.2 * halo_s if kind == "dot" else r + 4)))
    yy, xx = np.mgrid[-half:half + 1, -half:half + 1]
    dd = np.hypot(xx, yy)
    if kind == "ring":
        w = max(1.3, 0.14 * r)
        return np.exp(-((dd - r) / w) ** 2).astype(np.float32)
    if r < 1.6:
        core = np.exp(-dd ** 2 / (2 * (r * 0.8) ** 2))
    else:
        core = np.clip((r + 0.6 - dd) / 1.2, 0, 1)
    return (1.25 * core + 0.13 * min(1.0, r / 4) * np.exp(-dd ** 2 / (2 * halo_s ** 2))).astype(np.float32)


SPR = [make_sprite(r) for r in R_CLS]
RING = [make_sprite(r, "ring") for r in R_CLS]
FLASH = [make_sprite(r * 2.0) for r in R_CLS]


def stamp(layer, idxs, sprites, weights):
    for j, wgt in zip(idxs, weights):
        s = sprites[cls[j]]
        h = s.shape[0] // 2
        y, x = iy[j], ix[j]
        if y - h < 0 or x - h < 0 or y + h + 1 > layer.shape[0] or x + h + 1 > layer.shape[1]:
            continue
        layer[y - h:y + h + 1, x - h:x + h + 1] += s * wgt


# ------------------------------------------------------------------ base + text
base = np.load(CFG["base"].replace(".npz", "_wide.npz") if WIDE else CFG["base"])["rgb"]
# scrims for header / footer
yy = np.arange(H)[:, None] / S
top = np.clip(1 - (yy - 120) / 130, 0, 1) ** 1.3 * 0.72
bot = np.clip((yy - 1205) / 60, 0, 1) ** 1.3 * 0.92
BG = np.array([0.030, 0.038, 0.054], np.float32)
if WIDE:
    side = (np.clip(1 - (np.arange(W)[None, :] / S - 560) / 300, 0, 1) ** 1.2 * 0.86)[..., None]
    base = base * (1 - side) + BG * side
else:
    base = base * (1 - top[..., None]) + BG * top[..., None]
    base = base * (1 - bot[..., None]) + BG * bot[..., None]
base = base.astype(np.float32)

FD = "/usr/share/fonts/opentype/inter/"


def font(name, size):
    return ImageFont.truetype(FD + name + ".otf", int(round(size * S)))


F_TITLE = font("InterDisplay-Bold", 43)
F_SUB = font("Inter-Regular", 22)
F_SUB2 = font("Inter-Regular", 19)
F_YEAR = font("InterDisplay-ExtraBold", 92)
F_CAP = font("Inter-SemiBold", 30)
F_LAB = font("Inter-Medium", 16.5)
F_NUM = font("InterDisplay-SemiBold", 29)
F_UNIT = font("Inter-Regular", 14)
F_BIG = font("InterDisplay-SemiBold", 40)
F_TINY = font("Inter-Regular", 11)
F_BODY = font("Inter-Regular", 21.5)
F_YEARW = font("InterDisplay-ExtraBold", 150)
F_LABW = font("Inter-Medium", 19)
N_PLANTS = int(round(len(d) / 1000) * 1000)


def P(v):
    return int(round(v * S))


def footer_board(dr, year):
    k = int(np.clip(np.searchsorted(TS_T, year, side="right") - 1, 0, len(TS_T) - 1))
    colw = (1080 - 2 * 40) / len(FUELS)
    sp_h, sp_top = 40, 1226
    for i, f in enumerate(FUELS):
        x0 = 40 + i * colw
        sw = colw - 18
        col = tuple(int(c * 255) for c in RGB[f])
        # sparkline: capacity so far, shared y-scale across fuels
        xs = x0 + (TS_T[:k + 1] - T0) / (2026 - T0) * sw
        ys = sp_top + sp_h - TS[i, :k + 1] / TS_MAX * sp_h
        dr.line((P(x0), P(sp_top + sp_h), P(x0 + sw), P(sp_top + sp_h)), fill=(255, 255, 255, 38), width=max(1, P(0.6)))
        if k > 0:
            poly = [(P(x0), P(sp_top + sp_h))] + [(x * S, y * S) for x, y in zip(xs, ys)] + [(xs[-1] * S, P(sp_top + sp_h))]
            dr.polygon(poly, fill=col + (70,))
            dr.line([(x * S, y * S) for x, y in zip(xs, ys)], fill=col + (255,), width=P(1.6), joint="curve")
            dr.ellipse((xs[-1] * S - P(2.6), ys[-1] * S - P(2.6), xs[-1] * S + P(2.6), ys[-1] * S + P(2.6)), fill=col + (255,))
        dr.ellipse((P(x0), P(1279), P(x0 + 10), P(1289)), fill=col + (255,))
        dr.text((P(x0 + 16), P(1284)), LABEL[f], font=F_LAB, fill=INK2, anchor="lm")
        num = f"{TS[i, k]:.0f}"
        dr.text((P(x0), P(1294)), num, font=F_NUM, fill=INK, features=["tnum"])
        wnum = dr.textlength(num, font=F_NUM, features=["tnum"])
        dr.text((P(x0) + wnum + P(4), P(1307)), "GW", font=F_UNIT, fill=INK3)


def footer_focus(dr, year):
    """Single-technology footer: stat tiles on the left, one wide capacity chart on the right."""
    k = int(np.clip(np.searchsorted(TS_T, year, side="right") - 1, 0, len(TS_T) - 1))
    idx = [FUELS.index(f) for f in SHOW]
    tiles = []
    if len(SHOW) == 1:
        i = idx[0]
        tiles = [(f"{TS_N[i, k]:.0f}", "", "operating " + CFG["noun"], None),
                 (f"{TS[i, k]:.0f}", "GW", "capacity", None),
                 (f"{TS_C[i, k]:.0f}", "", "closed", None)]
    else:
        for i, f in zip(idx, SHOW):
            tiles.append((f"{TS[i, k]:.0f}", "GW", LABEL[f].lower(), f))
        tiles.append((f"{sum(TS_N[i, k] for i in idx):,.0f}", "", CFG["noun"], None))
    x, ty, step = (60, 650, 190) if WIDE else (40, 1238, 158)
    for num, unit, lab, fu in tiles:
        dr.text((P(x), P(ty)), num, font=F_BIG, fill=INK, features=["tnum"])
        wn = dr.textlength(num, font=F_BIG, features=["tnum"]) / S
        if unit:
            dr.text((P(x + wn + 5), P(ty + 19)), unit, font=F_LAB, fill=INK3)
        lx = x
        if fu:
            dr.ellipse((P(x), P(ty + 51), P(x + 9), P(ty + 60)), fill=tuple(int(c * 255) for c in RGB[fu]) + (255,))
            lx = x + 15
        dr.text((P(lx), P(ty + 55.5)), lab, font=F_LAB, fill=INK2, anchor="lm")
        x += step
    # chart
    cx0, cx1, cy0, cy1 = (60, 610, 800, 940) if WIDE else (540, 1040, 1232, 1300)
    span = X_END - T0
    dr.line((P(cx0), P(cy1), P(cx1), P(cy1)), fill=(255, 255, 255, 46), width=max(1, P(0.6)))
    ymax = max(TS[i].max() for i in idx)
    for i, f in zip(idx, SHOW):
        col = tuple(int(c * 255) for c in RGB[f])
        xs = cx0 + (TS_T[:k + 1] - T0) / span * (cx1 - cx0)
        ys = cy1 - TS[i, :k + 1] / ymax * (cy1 - cy0)
        if k > 0:
            pts = [(a * S, b * S) for a, b in zip(xs, ys)]
            dr.polygon([(P(cx0), P(cy1))] + pts + [(pts[-1][0], P(cy1))], fill=col + (64,))
            dr.line(pts, fill=col + (255,), width=P(1.8), joint="curve")
            dr.ellipse((pts[-1][0] - P(3), pts[-1][1] - P(3), pts[-1][0] + P(3), pts[-1][1] + P(3)), fill=col + (255,))
    y0t = int(math.ceil(T0 / 10) * 10)
    for yt in range(y0t, X_END, 10 if span < 60 else 20):
        xt = cx0 + (yt - T0) / span * (cx1 - cx0)
        dr.line((P(xt), P(cy1), P(xt), P(cy1 + 4)), fill=(255, 255, 255, 60), width=max(1, P(0.6)))
        dr.text((P(xt), P(cy1 + 7)), str(yt), font=F_TINY, fill=INK3, anchor="ma")
    dr.text((P(cx0), P(cy0 - 2)), f"capacity, GW (peak {ymax:.0f})", font=F_TINY, fill=INK3, anchor="ls")
    if T_END > 2026 and year > 2026:
        xn = cx0 + (2026 - T0) / span * (cx1 - cx0)
        dr.line((P(xn), P(cy0), P(xn), P(cy1)), fill=(255, 255, 255, 150), width=max(1, P(0.8)))
        dr.text((P(xn + 4), P(cy0 + 9)), "scenario", font=F_TINY, fill=INK2, anchor="ls")
        px0, py0 = (470, 262) if WIDE else (936, 134)
        dr.rounded_rectangle((P(px0), P(py0), P(px0 + 104), P(py0 + 28)), radius=P(4), outline=(255, 240, 90, 255), width=max(1, P(1.2)))
        dr.text((P(px0 + 52), P(py0 + 14.5)), "SCENARIO", font=F_UNIT, fill=(255, 240, 90, 255), anchor="mm")


def wrapn(dr, txt, fnt, maxw):
    """Greedy wrap into as many lines as needed."""
    lines, line = [], ""
    for w in txt.split(" "):
        t = (line + " " + w).strip()
        if line and dr.textlength(t, font=fnt) > maxw:
            lines.append(line); line = w
        else:
            line = t
    return lines + [line]


def overlay_wide(dr, year):
    """16:9 layout: everything sits in a 560-unit column over the Atlantic."""
    X, WD = 60, 570
    y = 44
    for line in wrapn(dr, CFG["title"], F_TITLE, P(WD)):
        dr.text((P(X), P(y)), line, font=F_TITLE, fill=INK); y += 52
    y += 8
    for line in wrapn(dr, CFG["subtitle"].format(n=N_PLANTS), F_SUB, P(WD)):
        dr.text((P(X + 1), P(y)), line, font=F_SUB, fill=INK2); y += 29
    dr.text((P(X - 5), P(222)), str(int(min(year, int(T_END)))), font=F_YEARW, fill=INK, features=["tnum"])
    for y0, y1, fu, txt in CAPTIONS:
        if y0 <= year <= y1:
            fr_now, fr0, fr1 = frame_of(year), frame_of(y0), frame_of(y1)
            a = max(0, min(1, (fr_now - fr0) / 12, (fr1 - fr_now) / 9 if fr1 < RUN - 1 else 1))
            if year >= T_END - 0.01:
                a = 1
            head, _, body = txt.format(fr=FR_N).partition(" | ")
            lines = wrapn(dr, head, F_CAP, P(WD - 20))
            cy_ = 404
            dr.rounded_rectangle((P(X), P(cy_ + 5), P(X + 6), P(cy_ + 33 + 39 * (len(lines) - 1))), radius=P(3),
                                 fill=tuple(int(c * 255) for c in RGB[fu]) + (int(255 * a),))
            for j, line in enumerate(lines):
                dr.text((P(X + 18), P(cy_ + 39 * j)), line, font=F_CAP, fill=INK + (int(255 * a),))
            by = cy_ + 39 * len(lines) + 12
            for line in (wrapn(dr, body, F_BODY, P(WD - 20)) if body else []):
                dr.text((P(X + 18), P(by)), line, font=F_BODY, fill=INK2 + (int(255 * a),)); by += 29
    if CFG["footer"] == "board":
        k = int(np.clip(np.searchsorted(TS_T, year, side="right") - 1, 0, len(TS_T) - 1))
        for i, f in enumerate(FUELS):
            ry = 668 + i * 47
            col = tuple(int(c * 255) for c in RGB[f])
            dr.ellipse((P(X), P(ry - 6), P(X + 12), P(ry + 6)), fill=col + (255,))
            dr.text((P(X + 22), P(ry)), LABEL[f], font=F_LABW, fill=INK2, anchor="lm")
            sx0, sx1, sh = 215, 470, 34
            xs = sx0 + (TS_T[:k + 1] - T0) / (2026 - T0) * (sx1 - sx0)
            ys = ry + 14 - TS[i, :k + 1] / TS_MAX * sh
            dr.line((P(sx0), P(ry + 14), P(sx1), P(ry + 14)), fill=(255, 255, 255, 38), width=max(1, P(0.6)))
            if k > 0:
                pts = [(a_ * S, b_ * S) for a_, b_ in zip(xs, ys)]
                dr.polygon([(P(sx0), P(ry + 14))] + pts + [(pts[-1][0], P(ry + 14))], fill=col + (70,))
                dr.line(pts, fill=col + (255,), width=P(1.6), joint="curve")
            num = f"{TS[i, k]:.0f}"
            dr.text((P(X + WD - 36), P(ry + 1)), num, font=F_NUM, fill=INK, anchor="rm", features=["tnum"])
            dr.text((P(X + WD - 31), P(ry + 4)), "GW", font=F_UNIT, fill=INK3, anchor="lm")
    else:
        footer_focus(dr, year)
    yc = 1010
    for line in wrapn(dr, CFG["credit"], F_TINY, P(WD)):
        dr.text((P(X), P(yc)), line, font=F_TINY, fill=INK3); yc += 15
    if HANDLE:
        dr.text((P(1880), P(1050)), HANDLE, font=F_LAB, fill=INK2, anchor="ra")


def overlay(year, cap_alpha_override=None):
    """Transparent RGBA text layer for a given data year."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    if WIDE:
        overlay_wide(dr, year)
        return im
    # --- header
    dr.text((P(40), P(34)), CFG["title"], font=F_TITLE, fill=INK)
    sub = CFG["subtitle"].format(n=N_PLANTS)
    sl = wrap(dr, sub, F_SUB, P(740))
    if len(sl) > 1:
        sl = wrap(dr, sub, F_SUB2, P(740))
    for j, line in enumerate(sl):
        dr.text((P(41), P(88 + 26 * j)), line, font=F_SUB if len(sl) == 1 else F_SUB2, fill=INK2)
    cap_y = 134 + 22 * (len(sl) - 1)
    ytxt = str(int(min(year, int(T_END))))
    dr.text((P(1042), P(20)), ytxt, font=F_YEAR, fill=INK, anchor="ra", features=["tnum"])
    # --- caption (one line, fades)
    for y0, y1, fu, txt in CAPTIONS:
        if y0 <= year <= y1:
            fr_now, fr0, fr1 = frame_of(year), frame_of(y0), frame_of(y1)
            a = min(1, (fr_now - fr0) / 12, (fr1 - fr_now) / 9 if fr1 < RUN - 1 else 1)
            if year >= T_END - 0.01:
                a = 1
            a = max(0, a)
            txt = txt.format(fr=FR_N).split(" | ")[0]
            x, y = P(41), P(cap_y)
            lines = wrap(dr, txt, F_CAP, P(1080 - 41 - 17 - (150 if T_END > 2026 else 40)))
            dr.rounded_rectangle((x, y + P(5), x + P(6), y + P(33 + 39 * (len(lines) - 1))), radius=P(3),
                                 fill=tuple(int(c * 255) for c in RGB[fu]) + (int(255 * a),))
            for j, line in enumerate(lines):
                dr.text((x + P(18), y + P(39 * j)), line, font=F_CAP, fill=INK + (int(255 * a),))
    if CFG["footer"] == "board":
        footer_board(dr, year)
    else:
        footer_focus(dr, year)
    dr.text((P(40), P(1333)), CFG["credit"], font=F_TINY, fill=INK3)
    if HANDLE:
        dr.text((P(1040), P(1334)), HANDLE, font=F_TINY, fill=INK2, anchor="ra")
    return im


# ------------------------------------------------------------------ frame synthesis
class State:
    def __init__(self):
        self.steady = np.zeros((len(FUELS), H + 2 * PAD, W + 2 * PAD), np.float32)
        self.ghost = np.zeros((H + 2 * PAD, W + 2 * PAD), np.float32)
        self.is_steady = np.zeros(len(d), bool)
        self.is_ghost = np.zeros(len(d), bool)

    def advance(self, rf):
        """Bring cached layers to run-frame rf (float); return dynamic layers."""
        born = rf >= fb + B_FR
        dying = rf >= fd
        dead = rf >= fd + D_FR
        want_steady = born & ~dying
        for i in range(len(FUELS)):
            m = fuel_idx == i
            add = np.nonzero(want_steady & ~self.is_steady & m)[0]
            rem = np.nonzero(~want_steady & self.is_steady & m)[0]
            stamp(self.steady[i], add, SPR, amp[add])
            stamp(self.steady[i], rem, SPR, -amp[rem])
        self.is_steady = want_steady
        g = np.nonzero(dead & ~self.is_ghost & (cap >= RING_MIN))[0]
        stamp(self.ghost, g, RING, np.full(len(g), 0.8))
        self.is_ghost |= dead
        # dynamic
        dyn = np.zeros_like(self.steady)
        flash = np.zeros_like(self.ghost)
        gdyn = np.zeros_like(self.ghost)
        birthing = np.nonzero((rf >= fb) & ~born & ~dying)[0]
        u = (rf - fb[birthing]) / B_FR
        e = 1 - (1 - u) ** 3
        for i in range(len(FUELS)):
            m = fuel_idx[birthing] == i
            stamp(dyn[i], birthing[m], SPR, amp[birthing][m] * e[m])
        big = cap[birthing] >= 60
        fw = 0.5 * (1 - u) ** 2 * np.clip(u * 6, 0, 1)
        for i in range(len(FUELS)):
            m = (fuel_idx[birthing] == i) & big
            stamp(dyn[i], birthing[m], FLASH, fw[m])
        dy = np.nonzero(dying & ~dead & (rf >= fb))[0]
        v = (rf - fd[dy]) / D_FR
        for i in range(len(FUELS)):
            m = fuel_idx[dy] == i
            stamp(dyn[i], dy[m], SPR, amp[dy][m] * (1 - v[m]) ** 1.5)
        bigd = cap[dy] >= RING_MIN
        stamp(gdyn, dy[bigd], RING, 0.8 * v[bigd])
        stamp(flash, dy[bigd & (cap[dy] >= 200)], FLASH, 0.35 * np.sin(np.pi * np.clip(v[bigd & (cap[dy] >= 200)] * 2.5, 0, 1)))
        return dyn, flash, gdyn

    def image(self, rf):
        dyn, flash, gdyn = self.advance(rf)
        sl = (slice(PAD, PAD + H), slice(PAD, PAD + W))
        asum = np.zeros((H, W), np.float32)
        csum = np.zeros((H, W, 3), np.float32)
        trans = np.ones((H, W), np.float32)
        for f in [f for f in DRAW_ORDER if f in SHOW]:
            i = FUELS.index(f)
            L = np.maximum(self.steady[i][sl] + dyn[i][sl], 0)
            a = 1 - np.exp(-GAIN[f] * L)
            asum += a
            csum += a[..., None] * RGB[f]
            trans *= 1 - a
        alpha = (1 - trans)[..., None]
        color = csum / np.maximum(asum, 1e-6)[..., None]      # hue-preserving mix where fuels overlap
        crowd = np.clip((asum - 1.0) / 3.0, 0, 0.35)[..., None]  # only very dense clusters lift toward white
        color = color + (1 - color) * crowd
        gl = np.maximum(self.ghost[sl] + gdyn[sl], 0)
        ga = (1 - np.exp(-gl)) * 0.42
        fa = 1 - np.exp(-np.maximum(flash[sl], 0))
        glow = color * alpha
        img = base * (1 - 0.94 * alpha) + glow * 0.97
        # bloom: wide soft light around bright clusters, computed at 1/4 resolution
        small = glow.reshape(H // 4, 4, W // 4, 4, 3).mean(axis=(1, 3))
        bl = 0.55 * ndi.gaussian_filter(small, (3.0, 3.0, 0)) + 0.45 * ndi.gaussian_filter(small, (9.0, 9.0, 0))
        bl = np.asarray(Image.fromarray(to_u8(bl)).resize((W, H), Image.BILINEAR), np.float32) / 255
        img = 1 - (1 - img) * (1 - 0.55 * bl)
        img = img * (1 - ga[..., None]) + np.array([0.80, 0.78, 0.76], np.float32) * ga[..., None]
        img = 1 - (1 - img) * (1 - fa[..., None] * np.array([1.0, 0.98, 0.94], np.float32))
        return img


def to_u8(img):
    return (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)


def compose(img_u8, year):
    im = Image.fromarray(img_u8).convert("RGBA")
    im.alpha_composite(overlay(year))
    return im.convert("RGB")


def render_range(a, b, path):
    """Render global frames [a, b) to raw RGB file."""
    st = State()
    final = None
    with open(path, "wb") as fh:
        for k in range(a, b):
            if k < INTRO + XFADE:
                if final is None:
                    stf = State()
                    final = to_u8(stf.image(RUN + 10_000))
                    del stf
                    first = to_u8(st.image(0.0))
                    fin_im, first_im = compose(final, T_END), compose(first, T0)
                if k < INTRO:
                    im = fin_im
                else:
                    u = (k - INTRO + 1) / (XFADE + 1)
                    u = u * u * (3 - 2 * u)
                    im = Image.blend(fin_im, first_im, u)
            else:
                rf = float(np.clip(k - RUN0, 0, RUN))
                tail = k - RUN0 - RUN
                img = st.image(rf + max(0, tail))     # let last births/deaths finish in the outro
                im = compose(to_u8(img), year_at(rf))
            fh.write(im.tobytes())


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "still":
        year = float(sys.argv[2])
        st = State()
        rf = float(frame_of(year)) + (10_000 if year >= T_END - 0.1 else 0)
        compose(to_u8(st.image(rf)), year).save(sys.argv[3])
    elif mode == "range":
        render_range(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
    elif mode == "info":
        print(N_FRAMES, CFG["out"] + ("_wide" if WIDE else "") + ("_long" if PACE >= 2.5 else ""), N_FRAMES / FPS, len(d), FR_N)

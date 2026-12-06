"""Build one clean plant table: position, fuel group, capacity, date in, date out.

Sources (all open):
  - powerplantmatching (PyPSA) powerplants.csv      -> everything except nuclear
  - GeoNuclearData (IAEA PRIS / WNA derived)        -> nuclear, per reactor, real dates
  - WRI Global Power Plant Database                 -> Iceland only (not in powerplantmatching)
"""
import sys
import numpy as np
import pandas as pd
from pyproj import Transformer

RAW = sys.argv[1] if len(sys.argv) > 1 else "data/raw"
OUT = sys.argv[2] if len(sys.argv) > 2 else "data/plants.csv"
END = 2025.999
MIN_MW = 1.0

GROUP = {
    "Hydro": "hydro", "Hard Coal": "coal", "Lignite": "coal",
    "Natural Gas": "gas", "Oil": "gas",
    "Wind": "wind", "Solar": "solar",
    "Biogas": "bio", "Solid Biomass": "bio", "Waste": "bio",
    "Geothermal": "bio", "Other": "bio",
}


def frac(ids):
    """Deterministic pseudo-random fraction of a year, so plants with only a
    commissioning *year* don't all pop on January 1st."""
    h = (np.asarray(ids, dtype=np.uint64) * np.uint64(2654435761)) % np.uint64(2**32)
    return h.astype(np.float64) / 2**32


# ---------------------------------------------------------------- everything but nuclear
HYDRO_YEARS = {  # large hydro carrying the upstream placeholder year (1970): real first-power years
    "Dinorwig": 1984, "Dnister": 2009, "Grand Maison": 1987, "Psw Vianden Luxembourg": 1964, "Kvilldal": 1982,
    "Chiotas Entracque": 1982, "Psw Goldisthal Pss": 2003, "Roncovalgrande": 1971, "Presenzano": 1991,
    "Edolo": 1985, "Montezic": 1982, "Nant De Drance": 2022, "Kruonis": 1992, "Chaira": 1995, "Villarino": 1970,
    "Revin": 1976, "Cierny Vah": 1982, "Gabcikovo": 1992, "Sy Sima": 1980, "Saurdal": 1985, "Svartisen": 1993,
    "Alqueva": 2004, "Lotru": 1972, "Anapo": 1989, "Kaniv": 1972, "San Giacomo Sul Vomano": 1947,
    "Cheylas": 1979, "Veytaux": 1972, "Tashlytsky": 2006, "Capljina": 1979, "Riga": 1974, "Tyin": 1944,
    "Coche": 1977, "Belmeken": 1974, "Hausling": 1988, "Holen": 1981, "Mratinje": 1976, "Aguieira": 1981,
    "Altenworth": 1976, "Visegrad": 1989, "Skjomen": 1973, "Kobbelv": 1987, "Turlough Hill": 1974,
    "Aurland": 1973, "Jostedal": 1989, "Bargi Italy": 1975, "Mapragg": 1977, "Sonna": 1965, "San Fiorano": 1973,
    "Foz Tua": 2017, "Mauranger": 1974, "Sisteron": 1975, "Taloro": 1978, "Valeira": 1976, "Sestrimo": 1973,
    "Velebit": 1984, "Orlovac": 1973, "Kyivska": 1970, "Rosshag": 1972, "Fadalto": 1971, "Oksla": 1980,
    "Mariselu": 1977, "Borgund": 1974, "Pigae Aoos": 1990, "Salakovac": 1981, "Guillena": 1973, "Rendal": 1971,
    "New Vemork": 1971, "Carrapatelo": 1971, "Duge": 1979, "Solhom": 1974, "Liptovska Mara": 1975,
    "Itoiz": 2008, "Moglice": 2020, "Pocinho": 1983, "Avce": 2010, "Regua": 1973, "Steinsland": 1980,
    "Mucone": 1955, "Torpa": 1989, "Orfeus": 1975, "Hylen": 1980, "Sablons": 1977, "Caderousse": 1975,
    "Baixo Sabor Montante": 2016, "Alta": 1987, "Ana Sira": 1971, "Pont Ventoux": 2005, "Glendoe": 2009,
    "Iffezheim": 1978, "La Plate Taille": 1981, "Feldsee": 2009, "Torrao": 1988, "Avignon": 1973,
    "Gervans": 1971, "Gambsheim": 1974, "Sainte Croix": 1974, "Crestuma Lever": 1985, "Formin": 1978,
    "Vilarinho Das Furnas": 1972, "Taivalkoski": 1976, "Iron Gate": 1972,
}

p = pd.read_csv(f"{RAW}/powerplants.csv", low_memory=False)
p = p[p.Fueltype.isin(GROUP) & p.lat.notna() & p.Capacity.notna()]
p = p[p.Capacity >= MIN_MW]
p = p.assign(fuel=p.Fueltype.map(GROUP)).reset_index(drop=True)
floor = {"wind": 1980, "solar": 1990, "gas": 1900, "coal": 1900, "hydro": 1880, "bio": 1900}
p.loc[p.DateIn < p.fuel.map(floor), "DateIn"] = np.nan      # implausible years (matching artefacts)
p = p[~(p.DateIn > 2025)].reset_index(drop=True)             # not built yet

# --- 1. placeholder years -> undated.  The upstream file fills gaps with a single year per
#        country+fuel; they show up as an isolated spike (e.g. 38% of all hydro "opened in 1970").
yy = p.DateIn
placeholder = np.zeros(len(p), bool)
for (fu, co), s in p[yy.notna()].groupby(["fuel", "Country"]):
    vc = s.DateIn.value_counts()
    for y, cnt in vc.items():
        nb = max(vc.get(y - 1, 0), vc.get(y + 1, 0))
        if cnt >= 6 and cnt > 4 * nb + 2 and cnt / len(s) >= 0.12:
            placeholder[s.index[s.DateIn == y]] = True
placeholder |= ((p.fuel == "hydro") & (p.DateIn == 1970)).values
p.loc[placeholder, "DateIn"] = np.nan

# --- 2. recover real years: hand-checked large hydro, then WRI by location
m = p.DateIn.isna() & (p.fuel == "hydro") & p.Name.isin(HYDRO_YEARS)
p.loc[m, "DateIn"] = p.loc[m, "Name"].map(HYDRO_YEARS)
from scipy.spatial import cKDTree
w = pd.read_csv(f"{RAW}/wri.csv", low_memory=False)
w = w[w.commissioning_year.notna() & w.longitude.between(-12, 45) & w.latitude.between(34, 72)]
wfu = {"Hydro": "hydro", "Solar": "solar", "Wind": "wind", "Gas": "gas", "Coal": "coal", "Oil": "gas"}
for wf_, fu in wfu.items():
    ws = w[w.primary_fuel == wf_]
    sel = p.index[p.DateIn.isna() & (p.fuel == fu)]
    if len(ws) == 0 or len(sel) == 0:
        continue
    dist, idx = cKDTree(np.c_[ws.latitude, ws.longitude]).query(np.c_[p.lat[sel], p.lon[sel]])
    hit = dist < 0.03
    p.loc[sel[hit], "DateIn"] = np.floor(ws.commissioning_year.values[idx[hit]])
p.loc[p.DateIn < p.fuel.map(floor), "DateIn"] = np.nan

# --- 3. impute what is still undated from the dated build-out curve of the same country+fuel
rng = np.random.default_rng(7)
imputed = p.DateIn.isna().values.copy()
for (fu, co), s in p.groupby(["fuel", "Country"]):
    und = s.index[s.DateIn.isna()]
    if len(und) == 0:
        continue
    pool = s.DateIn.dropna().values
    if len(pool) < 10:
        pool = p.DateIn[(p.fuel == fu)].dropna().values
    p.loc[und, "DateIn"] = rng.choice(pool, size=len(und))
p["imputed"] = imputed
print("imputed share of capacity by fuel:")
print((p[p.imputed].groupby("fuel").Capacity.sum() / p.groupby("fuel").Capacity.sum()).round(3).to_dict())

f = frac(p.id.values)
t_in = p.DateIn.values + f
t_out = np.where(p.DateOut.notna() & (p.DateOut <= 2025), p.DateOut.values + frac(p.id.values + 7919), np.nan)
t_out = np.where(t_out <= t_in + 0.5, np.nan, t_out)
a = pd.DataFrame(dict(name=p.Name.values, country=p.Country.values, fuel=p.fuel.values,
                      sub=p.Fueltype.values, tech=p.Technology.values,
                      cap=p.Capacity.values, lat=p.lat.values, lon=p.lon.values,
                      t_in=t_in, t_out=t_out, imputed=p.imputed.values))

# ---------------------------------------------------------------- nuclear (per reactor)
n = pd.read_csv(f"{RAW}/nuc.csv")
ok_countries = set(a.country.unique()) | {"Czech Republic"}
n = n[n.Country.isin(ok_countries)].copy()


def yr(s):
    d = pd.to_datetime(s, errors="coerce")
    return d.dt.year + (d.dt.dayofyear - 1) / 365.25


n["t_in"] = yr(n.OperationalFrom)
n["t_out"] = yr(n.OperationalTo)
# patches for events after the dataset's last update
patch_in = {"Mochovce-3": 2023.08, "Flamanville-3": 2024.97}
patch_out = {"Doel-1": 2025.12, "Tihange-1": 2025.75, "Doel-2": 2025.92}
for k, v in patch_in.items():
    n.loc[n.Name == k, "t_in"] = v
for k, v in patch_out.items():
    n.loc[n.Name == k, "t_out"] = v
n = n[n.t_in.notna() & n.Capacity.notna()]
n.loc[n.t_out > END, "t_out"] = np.nan
b = pd.DataFrame(dict(name=n.Name.values, country=n.Country.values, fuel="nuclear", sub="Nuclear",
                      tech="", cap=n.Capacity.values, lat=n.Latitude.values, lon=n.Longitude.values,
                      t_in=n.t_in.values, t_out=n.t_out.values, imputed=False))

# ---------------------------------------------------------------- Iceland (WRI)
w = pd.read_csv(f"{RAW}/wri.csv", low_memory=False)
w = w[(w.country == "ISL") & w.commissioning_year.notna() & (w.capacity_mw >= MIN_MW)]
wf = {"Hydro": "hydro", "Geothermal": "bio", "Oil": "gas", "Wind": "wind"}
w = w[w.primary_fuel.isin(wf)]
c = pd.DataFrame(dict(name=w.name.values, country="Iceland", fuel=w.primary_fuel.map(wf).values,
                      sub=w.primary_fuel.values, tech="", cap=w.capacity_mw.values,
                      lat=w.latitude.values, lon=w.longitude.values,
                      t_in=np.floor(w.commissioning_year.values) + frac(np.arange(len(w)) + 13),
                      t_out=np.nan, imputed=False))

d = pd.concat([a, b, c], ignore_index=True)

# ---------------------------------------------------------------- manual vetting of the largest wind/solar entries
# (the upstream file carries a few unbuilt or double-counted mega-projects)
DROP = {"Sofia Wind Farm", "Inch Cape Wind Farm", "Hordavind Wind Farm", "Stip Wind Farm", "Vejo", "Falciu Wind Farm",
        "Ferme Eolienne De Vent Des Iles", "Parc Eolien En Mer De La Baie De St Brieuc",
        "Amazon Shell Hkn Offshore Wind Farm", "Abbey Fields Solar Farm"}
d = d[~(d.name.isin(DROP) & d.fuel.isin(["wind", "solar"]))]
d.loc[(d.name == "Dogger Bank Wind Farm"), ["cap", "t_in"]] = [1200.0, 2025.3]      # phase A only
d.loc[(d.name == "East Anglia Wind Farm") & (d.cap > 2000), "cap"] = 714.0           # EA ONE only
d.loc[(d.name == "Kasso Solar Farm"), "t_in"] = 2022.9
# coal: merged multi-unit sites inherit the closing year of their *first* retired unit. Fix the big ones
# that are still running, and don't present Ukrainian plants destroyed or occupied in the war as closures.
STILL_RUNNING = {"Polaniec", "Turow", "Opole", "Trianel Kohlekraftwerk Lunen"}
d.loc[d.name.isin(STILL_RUNNING) & (d.fuel == "coal"), "t_out"] = np.nan
d.loc[(d.name == "Trianel Kohlekraftwerk Lunen"), "t_in"] = 2013.9
m = (d.name == "Wilhelmshaven") & (d.fuel == "coal") & (d.cap > 1500)
d.loc[m, ["cap", "t_in", "t_out"]] = [731.0, 2015.9, np.nan]
d.loc[(d.name == "Drax Timepoint") & (d.fuel == "coal"), "cap"] = 2000.0   # four of six units had already moved to biomass
d.loc[(d.country == "Ukraine") & (d.t_out >= 2022), "t_out"] = np.nan
# undated (imputed) big wind is mostly unbuilt pipeline -> drop; big solar can't predate the utility-scale era
d = d[~((d.fuel == "wind") & d.imputed & (d.cap >= 200))]
early = (d.fuel == "solar") & (d.cap >= 150) & (d.t_in < 2018) & (d.name != "Cestas Solar Farm")
d.loc[early & d.imputed, "t_in"] = 2019 + 6 * frac(np.arange(early.sum())[d[early].imputed.values] + 99)
d = d[~(early & ~d.imputed)]
tr = Transformer.from_crs(4326, 3035, always_xy=True)
d["x"], d["y"] = tr.transform(d.lon.values, d.lat.values)
d = d.sort_values("t_in").reset_index(drop=True)
d.to_csv(OUT, index=False)

print(len(d), "plants")
print(d.groupby("fuel").agg(n=("cap", "size"), GW=("cap", lambda s: s.sum() / 1e3)).round(1))
for y in [1950, 1970, 1990, 2000, 2010, 2020, 2025]:
    act = d[(d.t_in <= y + .999) & ~(d.t_out <= y + .999)]
    print(y, (act.groupby("fuel").cap.sum() / 1e3).round(0).to_dict())

# ---------------------------------------------------------------- nuclear-only variant: every reactor in the frame,
# including countries (Russia, Belarus, Armenia) that have no data for the other fuels
na = pd.read_csv(f"{RAW}/nuc.csv")
na = na[na.Longitude.between(-25, 60) & na.Latitude.between(30, 72)].copy()
na["t_in"], na["t_out"] = yr(na.OperationalFrom), yr(na.OperationalTo)
for k, v in patch_in.items():
    na.loc[na.Name == k, "t_in"] = v
for k, v in patch_out.items():
    na.loc[na.Name == k, "t_out"] = v
na = na[na.t_in.notna() & na.Capacity.notna()]
na.loc[na.t_out > END, "t_out"] = np.nan
nx, ny = tr.transform(na.Longitude.values, na.Latitude.values)
pd.DataFrame(dict(name=na.Name.values, country=na.Country.values, fuel="nuclear", sub="Nuclear", tech="",
                  cap=na.Capacity.values, lat=na.Latitude.values, lon=na.Longitude.values,
                  t_in=na.t_in.values, t_out=na.t_out.values, imputed=False, x=nx, y=ny)
             ).sort_values("t_in").to_csv(OUT.replace(".csv", "_nuclear.csv"), index=False)

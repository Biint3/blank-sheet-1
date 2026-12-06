"""World reactor table from GeoNuclearData (IAEA PRIS / WNA derived) + manual updates through 2025.
-> world/reactors.csv : name,country,region,cap,lon,lat,x,y,t_in,t_out,idle0,idle1
"""
import numpy as np
import pandas as pd
from pyproj import Transformer
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from geo import PROJ

n = pd.read_csv("data/raw/nuc.csv")


def yr(s):
    d = pd.to_datetime(s, errors="coerce")
    return d.dt.year + (d.dt.dayofyear - 1) / 365.25


n["t_in"], n["t_out"] = yr(n.OperationalFrom), yr(n.OperationalTo)

# ---- events after (or missing from) the dataset's last update
T_IN = {
    "CEFR (China Experimental Fast Reactor)": 2011.55, "Kakrapar-3": 2021.03, "Mochovce-3": 2023.08,
    "Shin-Hanul-2": 2024.27, "Vogtle-4": 2024.25, "Barakah-4 (Braka)": 2024.23, "Kakrapar-4": 2024.14,
    "Fangchenggang-4": 2024.28, "Zhangzhou-1": 2024.91, "CAP1400-1": 2024.83, "Flamanville-3": 2024.97,
    "Rajasthan-7": 2025.21,
}
T_OUT = {
    "Kursk-2": 2024.08, "Maanshan-1": 2024.57, "Pickering-1": 2024.75, "Pickering-4": 2024.99,
    "Doel-1": 2025.12, "Maanshan-2": 2025.38, "Tihange-1": 2025.75, "Doel-2": 2025.92,
}
for k, v in T_IN.items():
    assert (n.Name == k).sum() == 1, k
    n.loc[n.Name == k, "t_in"] = v
for k, v in T_OUT.items():
    assert (n.Name == k).sum() == 1, k
    n.loc[n.Name == k, "t_out"] = v

n = n[n.t_in.notna() & n.Capacity.notna() & n.Latitude.notna()].copy()
n = n[n.t_in < 2026]
n.loc[n.t_out >= 2026, "t_out"] = np.nan

REGION = {}
for c in ["United States", "Canada", "Mexico"]:
    REGION[c] = "na"
for c in ["France", "United Kingdom", "Germany", "Spain", "Sweden", "Belgium", "Switzerland", "Finland",
          "Netherlands", "Italy"]:
    REGION[c] = "we"
for c in ["Russia", "Ukraine", "Belarus", "Armenia", "Kazakhstan", "Lithuania", "Bulgaria", "Czechia",
          "Slovakia", "Hungary", "Romania", "Slovenia"]:
    REGION[c] = "ee"
for c in ["Japan", "South Korea", "Taiwan"]:
    REGION[c] = "ea"
REGION["China"] = "cn"
n["region"] = n.Country.map(REGION).fillna("row")

# ---- Japan after Fukushima: reactors were taken offline between March 2011 and May 2012.
# Most never restarted; they stay "operable" in IAEA statistics but produce nothing.
RESTART = {"Sendai-1": 2015.61, "Sendai-2": 2015.79, "Takahama-3": 2017.43, "Takahama-4": 2017.38,
           "Ikata-3": 2016.62, "Ohi-3": 2018.20, "Ohi-4": 2018.36, "Genkai-3": 2018.23, "Genkai-4": 2018.46,
           "Mihama-3": 2021.48, "Takahama-1": 2023.58, "Takahama-2": 2023.71, "Onagawa-2": 2024.87,
           "Shimane-2": 2024.94}
rng = np.random.default_rng(3)
n["idle0"], n["idle1"] = np.nan, np.nan
jp = (n.Country == "Japan") & ~(n.t_out < 2011.25) & (n.t_in < 2011.2)
n.loc[jp, "idle0"] = 2011.2 + rng.random(jp.sum()) * 1.15
n.loc[jp, "idle1"] = n.loc[jp, "Name"].map(RESTART).fillna(9999.0)
for k in RESTART:
    assert ((n.Name == k) & jp).sum() == 1, k

tr = Transformer.from_crs(4326, PROJ, always_xy=True)
n["x"], n["y"] = tr.transform(n.Longitude.values, n.Latitude.values)
out = n.rename(columns={"Name": "name", "Country": "country", "Capacity": "cap", "Longitude": "lon", "Latitude": "lat"})[
    ["name", "country", "region", "cap", "lon", "lat", "x", "y", "t_in", "t_out", "idle0", "idle1"]].sort_values("t_in")
out.to_csv("world/reactors.csv", index=False)

to = out.t_out.fillna(1e9)
def op(y, m=True):
    return int(((out.t_in <= y) & (to > y) & ~((out.idle0 <= y) & (out.idle1 > y)) & m).sum())
print(len(out), "reactors ever;", out.t_out.notna().sum(), "shut")
for y in [1960, 1970, 1980, 1986, 1990, 2000, 2005, 2010.9, 2012.5, 2015, 2020, 2025.99]:
    print(y, op(y), {r: op(y, out.region == r) for r in ["na", "we", "ee", "ea", "cn", "row"]})
ys = np.arange(1954, 2026, 1 / 12); c = [op(y) for y in ys]; print("peak", max(c), ys[int(np.argmax(c))])
cn = out[out.region == "cn"]; print("china since 2010:", (cn.t_in >= 2010).sum(), "total", len(cn))
print("world opened since 2010:", (out.t_in >= 2010).sum(), "closed since 2010:", (out.t_out >= 2010).sum())
us = out[out.country == "United States"]; print("US opened 1969-1990:", ((us.t_in >= 1969) & (us.t_in < 1991)).sum(), "since 1997:", (us.t_in >= 1997).sum())
print("opened 1980-89 world:", ((out.t_in >= 1980) & (out.t_in < 1990)).sum(), "1970-79", ((out.t_in >= 1970) & (out.t_in < 1980)).sum(), "2015-25", ((out.t_in >= 2015)).sum())
print("idle japan now:", int(((out.idle1 > 9000) & out.t_out.isna()).sum()), "countries ever", out.country.nunique(), "now", out[out.t_out.isna()].country.nunique())
print("cap GW now", round(out[out.t_out.isna()].cap.sum() / 1e3))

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

n["t_con"] = yr(n.ConstructionStartAt)
n["future"] = False

# ---------------------------------------------------------------- scenario to 2035
# "What is already decided": every reactor now under construction is finished, and only
# officially announced closures happen.  Nothing merely planned is included.
SKIP = {"Baltic-1", "Khmelnitski-3", "Khmelnitski-4", "CAREM25", "Angra-3"}          # stalled for years
TARGET = {  # expected grid connection (operator targets where published, else typical build time)
    "Akkuyu-1": 2026.6, "Akkuyu-2": 2027.6, "Akkuyu-3": 2028.6, "Akkuyu-4": 2029.6,
    "Bushehr-2": 2029.5, "El Dabaa-1": 2028.5, "El Dabaa-2": 2029.5, "El Dabaa-3": 2030.3,
    "Hinkley Point-C1": 2030.5, "Hinkley Point-C2": 2031.5, "Kalpakkam (PFBR)": 2026.7,
    "Kudankulam-3": 2026.8, "Kudankulam-4": 2027.5, "Kudankulam-5": 2028.8, "Kudankulam-6": 2029.5,
    "Mochovce-4": 2026.7, "Ohma": 2030.8, "Shimane-3": 2030.5, "Rajasthan-8": 2026.4,
    "Saeul-3": 2026.4, "Saeul-4": 2026.9, "Rooppur-1": 2026.5, "Rooppur-2": 2027.4,
    "Kursk 2-1": 2026.1, "Kursk 2-2": 2027.6, "BREST-OD-300": 2028.5, "Zhangzhou-2": 2026.05,
    "CAP1400-2": 2026.1, "Taipingling-1": 2026.2, "Xiapu-1": 2026.6, "Changjiang SMR-1": 2026.3,
}
uc = n[(n.Status == "Under Construction") & n.t_in.isna() & ~n.Name.isin(SKIP)].copy()
est = uc.t_con + uc.Country.map({"China": 6.0}).fillna(8.0)
uc["t_in"] = uc.Name.map(TARGET).fillna(est).clip(lower=2026.2)
uc["future"] = True
# construction starts after the dataset's last update (site coordinates; approximate)
NEW = [("Lianjiang-1", "China", 21.55, 109.83, 2023.72, 1224), ("Lianjiang-2", "China", 21.55, 109.83, 2024.32, 1224),
       ("Zhangzhou-3", "China", 23.83, 117.49, 2024.14, 1126), ("Zhangzhou-4", "China", 23.83, 117.49, 2024.74, 1126),
       ("Ningde-5", "China", 27.046, 120.287, 2024.57, 1200), ("Xudabu-2", "China", 40.351, 120.546, 2024.55, 1000),
       ("Shidaowan-1", "China", 36.97, 122.53, 2024.57, 1134), ("Lufeng-1", "China", 22.75, 115.81, 2025.15, 1161),
       ("Leningrad 2-3", "Russia", 59.837, 29.039, 2024.2, 1085), ("El Dabaa-4", "Egypt", 31.044, 28.498, 2024.06, 1100)]
nw = pd.DataFrame(NEW, columns=["Name", "Country", "Latitude", "Longitude", "t_con", "Capacity"])
nw["t_in"] = (nw.t_con + nw.Country.map({"China": 6.0, "Russia": 7.0}).fillna(6.5))
nw["future"] = True
n = pd.concat([n, uc[n.columns], nw], ignore_index=True)

# announced closures and restarts after 2025
PLAN_OUT = {"Almaraz-1": 2027.84, "Almaraz-2": 2028.82, "Asco-1": 2030.8, "Cofrentes": 2030.9, "Asco-2": 2032.7,
            "Heysham-A1": 2028.2, "Heysham-A2": 2028.2, "Hartlepool-A1": 2028.2, "Hartlepool-A2": 2028.2,
            "Heysham-B1": 2030.2, "Heysham-B2": 2030.2, "Torness-1": 2030.2, "Torness-2": 2030.2,
            "Beznau-2": 2032.9, "Beznau-1": 2033.9}
for k, v in PLAN_OUT.items():
    assert (n.Name == k).sum() == 1, k
    n.loc[n.Name == k, "t_out"] = v

n = n[n.t_in.notna() & n.Capacity.notna() & n.Latitude.notna()].copy()
n = n[n.t_in < 2036]
n.loc[n.t_out >= 2036, "t_out"] = np.nan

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
           "Shimane-2": 2024.94, "Kashiwazaki Kariwa-6": 2026.08}
rng = np.random.default_rng(3)
n["idle0"], n["idle1"] = np.nan, np.nan
jp = (n.Country == "Japan") & ~(n.t_out < 2011.25) & (n.t_in < 2011.2) & ~n.future
n.loc[jp, "idle0"] = 2011.2 + rng.random(jp.sum()) * 1.15
n.loc[jp, "idle1"] = n.loc[jp, "Name"].map(RESTART).fillna(9999.0)
for k in RESTART:
    assert ((n.Name == k) & jp).sum() == 1, k

tr = Transformer.from_crs(4326, PROJ, always_xy=True)
n["x"], n["y"] = tr.transform(n.Longitude.values, n.Latitude.values)
out = n.rename(columns={"Name": "name", "Country": "country", "Capacity": "cap", "Longitude": "lon", "Latitude": "lat"})[
    ["name", "country", "region", "cap", "lon", "lat", "x", "y", "t_in", "t_out", "idle0", "idle1", "t_con", "future"]].sort_values("t_in")
out.to_csv("world/reactors.csv", index=False)

to = out.t_out.fillna(1e9)
def op(y, m=True):
    return int(((out.t_in <= y) & (to > y) & ~((out.idle0 <= y) & (out.idle1 > y)) & m).sum())
print(int((~out.future).sum()), "reactors ever;", int((out.t_out < 2026).sum()), "shut")
for y in [1960, 1970, 1980, 1986, 1990, 2000, 2005, 2010.9, 2012.5, 2015, 2020, 2025.99, 2030, 2035.99]:
    print(y, op(y), {r: op(y, out.region == r) for r in ["na", "we", "ee", "ea", "cn", "row"]})
ys = np.arange(1954, 2026, 1 / 12); print("future units", int(out.future.sum()), out[out.future].region.value_counts().to_dict(), out[out.future].country.value_counts().to_dict()); c = [op(y) for y in ys]; print("peak", max(c), ys[int(np.argmax(c))])
cn = out[(out.region == "cn") & ~out.future]; print("china since 2010:", (cn.t_in >= 2010).sum(), "total", len(cn))
print("world opened since 2010:", ((out.t_in >= 2010) & ~out.future).sum(), "closed since 2010:", ((out.t_out >= 2010) & (out.t_out < 2026)).sum())
us = out[out.country == "United States"]; print("US opened 1969-1990:", ((us.t_in >= 1969) & (us.t_in < 1991)).sum(), "since 1997:", (us.t_in >= 1997).sum())
print("opened 1980-89 world:", ((out.t_in >= 1980) & (out.t_in < 1990)).sum(), "1970-79", ((out.t_in >= 1970) & (out.t_in < 1980)).sum(), "2015-25", ((out.t_in >= 2015)).sum())
print("idle japan now:", int(((out.idle1 > 9000) & out.t_out.isna()).sum()), "countries ever", out.country.nunique(), "now", out[out.t_out.isna()].country.nunique())
print("cap GW now", round(out[out.t_out.isna()].cap.sum() / 1e3))

# ---------------------------------------------------------------- Europe frame (EPSG:3035) copy incl. the scenario,
# for VARIANT=nuclear_future of src/render.py
e = out[out.lon.between(-25, 60) & out.lat.between(30, 72)].copy()
ex, ey = Transformer.from_crs(4326, 3035, always_xy=True).transform(e.lon.values, e.lat.values)
pd.DataFrame(dict(name=e.name.values, country=e.country.values, fuel="nuclear", sub="Nuclear", tech="", cap=e.cap.values,
                  lat=e.lat.values, lon=e.lon.values, t_in=e.t_in.values, t_out=e.t_out.values, imputed=False,
                  x=ex, y=ey)).to_csv("data/plants_nuclear_future.csv", index=False)

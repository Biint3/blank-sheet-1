"""Every orbital launch attempt since Sputnik, from Jonathan McDowell's GCAT launch log.
-> rockets/launches.csv : tag,t (fractional year),year,site,lat,lon,x,y,cat,ok,agency,lv
Source file: data/raw/gcat/launchlog.tsv (mirror: github.com/sizhewang25/jonathon-space-archive)
"""
import os, sys, calendar
import numpy as np
import pandas as pd
from pyproj import Transformer
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "world"))
from geo import PROJ

d = pd.read_csv("data/raw/gcat/launchlog.tsv", sep="\t", skiprows=[1], dtype=str)
d.columns = [c.strip("#").strip() for c in d.columns]
for c in d.columns:
    d[c] = d[c].str.strip()
L = d.drop_duplicates("Launch_Tag").copy()
_p = d[d.Type.str.startswith("P")]                        # payload rows: satellites, probes, crew capsules
L["npay"] = L.Launch_Tag.map(_p.groupby("Launch_Tag").size()).fillna(0).astype(int)
L["nstar"] = L.Launch_Tag.map(_p[_p.PLName.str.contains("Starlink", na=False)].groupby("Launch_Tag").size()).fillna(0).astype(int)
L["Launch_Site"] = L.Launch_Site.str.rstrip("?")

# launch site code -> (lat, lon, name).  Air and sea launches use the drop / platform area.
SITES = {
    "NIIP-53": (62.93, 40.58, "Plesetsk"), "GIK-1": (62.93, 40.58, "Plesetsk"), "GNIIPV": (62.93, 40.58, "Plesetsk"),
    "GNIIP": (62.93, 40.58, "Plesetsk"),
    "NIIP-5": (45.96, 63.31, "Baikonur"), "GIK-5": (45.96, 63.31, "Baikonur"),
    "CC": (28.49, -80.58, "Cape Canaveral"), "KSC": (28.60, -80.62, "Cape Canaveral"),
    "SPFLA": (28.46, -80.53, "Cape Canaveral"), "SPFL": (28.46, -80.53, "Cape Canaveral"),
    "VS": (34.63, -120.61, "Vandenberg"), "V": (34.63, -120.61, "Vandenberg"), "VSFBS": (34.63, -120.61, "Vandenberg"),
    "VSFB": (34.63, -120.61, "Vandenberg"), "PA": (34.63, -120.61, "Vandenberg"),
    "CSG": (5.24, -52.77, "Kourou"), "JQ": (40.96, 100.29, "Jiuquan"), "XSC": (28.25, 102.03, "Xichang"),
    "TYSC": (38.85, 111.61, "Taiyuan"), "WEN": (19.61, 110.95, "Wenchang"), "HCSLS": (19.60, 110.93, "Wenchang"),
    "SHAR": (13.73, 80.23, "Sriharikota"), "SDSC": (13.73, 80.23, "Sriharikota"),
    "TNSC": (30.40, 130.97, "Tanegashima"), "KASC": (31.25, 131.08, "Uchinoura"), "USC": (31.25, 131.08, "Uchinoura"),
    "KII": (33.54, 135.89, "Kii"), "GTsP-4": (48.57, 46.25, "Kapustin Yar"), "GTsMP-4": (48.57, 46.25, "Kapustin Yar"),
    "MAHIA": (-39.26, 177.86, "Mahia"), "KLA": (0.0, -154.0, "Sea Launch"), "MARS": (37.84, -75.48, "Wallops"),
    "WI": (37.84, -75.48, "Wallops"), "WIMB": (37.0, -73.0, "Wallops"), "VOST": (51.88, 128.33, "Vostochny"),
    "GIK-2": (51.70, 128.00, "Svobodny"), "HHAI": (36.0, 121.6, "Yellow Sea"), "ECS": (34.5, 122.2, "Yellow Sea"),
    "YJ": (21.3, 112.0, "South China Sea"), "SEM": (35.23, 53.92, "Semnan"), "SHAHR": (36.20, 55.33, "Shahrud"),
    "STB": (25.997, -97.155, "Starbase"), "PALB": (31.88, 34.68, "Palmachim"), "KMR": (9.05, 167.74, "Kwajalein"),
    "YAS": (51.09, 59.84, "Yasny"), "SMLC": (-2.94, 40.21, "San Marco"), "NARO": (34.43, 127.54, "Naro"),
    "JEJU": (33.2, 126.5, "Jeju"), "SOHAE": (39.66, 124.71, "Sohae"), "TONGH": (40.86, 129.67, "Tonghae"),
    "WOO": (-30.96, 136.50, "Woomera"), "PSCA": (57.44, -152.34, "Kodiak"), "KLC": (57.44, -152.34, "Kodiak"),
    "NOTS": (33.5, -119.5, "Pacific air launch"), "EAFB": (36.0, -123.0, "Pacific air launch"),
    "MHV": (33.5, -120.8, "Pacific air launch"), "HMG": (30.78, -3.05, "Hammaguir"),
    "ALCA": (-2.37, -44.40, "Alcantara"), "BLA": (69.5, 35.0, "Barents Sea"), "AND": (69.11, 15.59, "Andoya"),
    "BOWEN": (-19.96, 148.11, "Bowen"), "NEWQ": (50.0, -9.0, "Atlantic air launch"), "GANC": (27.9, -15.4, "Canaries"),
    "KAU": (22.02, -159.79, "Kauai"),
}
code = L.Launch_Code.str[0]
L = L[code.isin(["O", "D"])].copy()          # orbital and deep-space attempts from Earth
missing = sorted(set(L.Launch_Site) - set(SITES))
print("unmapped sites (dropped; lunar ascents etc.):", {m: int((L.Launch_Site == m).sum()) for m in missing})
L = L[L.Launch_Site.isin(SITES)].copy()


def frac_year(s):
    p = s.split()
    y = int(p[0]); mo = list(calendar.month_abbr).index(p[1][:3]) if len(p) > 1 else 1
    dd = int("".join(ch for ch in p[2] if ch.isdigit()) or 1) if len(p) > 2 else 1
    hh = int(p[3][:2]) if len(p) > 3 and p[3][:2].isdigit() else 12
    doy = pd.Timestamp(y, mo, min(dd, calendar.monthrange(y, mo)[1])).dayofyear - 1 + hh / 24
    return y + doy / (366 if calendar.isleap(y) else 365)


L["t"] = L.Launch_Date.map(frac_year)
L["year"] = L.Launch_Date.str[:4].astype(int)
L["ok"] = L.Launch_Code.str[1] == "S"
EUR = {"F", "D", "UK", "I", "E", "I-ELDO", "I-ESA", "I-EU", "N", "S"}
st = L.LVState
L["cat"] = np.select([L.Agency == "SPX", st.isin(["SU", "RU"]), st == "US", st == "CN", st.isin(EUR)],
                     ["spx", "ru", "us", "cn", "eu"], "row")
L["lat"] = L.Launch_Site.map(lambda s: SITES[s][0]); L["lon"] = L.Launch_Site.map(lambda s: SITES[s][1])
L["site"] = L.Launch_Site.map(lambda s: SITES[s][2])
L["x"], L["y"] = Transformer.from_crs(4326, PROJ, always_xy=True).transform(L.lon.values, L.lat.values)
out = L.rename(columns={"Launch_Tag": "tag", "Agency": "agency", "LV_Type": "lv"})[
    ["tag", "t", "year", "site", "lat", "lon", "x", "y", "cat", "ok", "agency", "lv", "npay", "nstar"]].sort_values("t")
out.to_csv("rockets/launches.csv", index=False)

print(len(out), "launches;", (~out.ok).sum(), "failures; last:", L.Launch_Date.iloc[-1])
py = out.groupby("year").size()
print("per year:", py.to_dict())
print("by cat:", out.cat.value_counts().to_dict())
print("LVState in row:", L[L.cat == "row"].LVState.value_counts().to_dict(), "eu:", L[L.cat == "eu"].LVState.value_counts().to_dict())
pre = py[py.index < 2021]; print("max before 2021:", pre.idxmax(), pre.max(), "| min after 1961:", py[(py.index > 1961)].idxmin(), py[py.index > 1961].min())
ru = out[out.cat == "ru"].groupby("year").size(); print("USSR peak:", ru.idxmax(), ru.max(), "mean 1970-89:", round(float(ru.loc[1970:1989].mean())), "2025:", ru.get(2025), "2026:", ru.get(2026))
sp = out[out.cat == "spx"].groupby("year").size(); print("SpaceX:", sp.to_dict())
cn = out[out.cat == "cn"].groupby("year").size(); print("China:", cn.tail(12).to_dict())
print("sites:", out.site.value_counts().head(12).to_dict())
for y in (2025, 2026): print(y, out[out.year == y].cat.value_counts().to_dict())
print("first year China > Russia:", [y for y in range(1990, 2027) if cn.get(y, 0) > ru.get(y, 0)][:3], " US(all)>RU:", [y for y in range(1990, 2027) if (out[(out.year == y) & out.cat.isin(['us', 'spx'])].shape[0]) > ru.get(y, 0)][:5])
print("plesetsk share 1970-89:", (out[(out.year.between(1970, 1989))].site == "Plesetsk").mean().round(2), "countries/sites active 2026:", out[out.year == 2026].site.nunique())
print("fail rate by decade:", (1 - out.groupby(out.year // 10 * 10).ok.mean()).round(3).to_dict())

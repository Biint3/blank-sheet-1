"""Decode the simplified IBTrACS tracks into flat segment arrays. -> storms/segments.npz
Input: storms/data/tracks/<decade>.json and storms/data/storms.csv, from
github.com/Tristan-Hotham/hurricane-tracks (MIT), derived from NOAA IBTrACS v04r01 (public domain).
Each storm: [g, sid, name, season, basin, peak kt, source, peak cat, min hPa, start, end, countries,
delta-encoded lon/lat in tenths of a degree, one category character per vertex (0..6 or 'u')].
Category index: 0 depression, 1 tropical storm, 2..6 = Saffir-Simpson 1..5, -1 = wind not recorded.
"""
import glob, json
import numpy as np
import pandas as pd


def fy(s):
    t = pd.Timestamp(s)
    return t.year + (t.dayofyear - 1 + t.hour / 24) / (366 if t.is_leap_year else 365)


rows, seg = [], []
for fn in sorted(glob.glob("storms/data/tracks/*.json")):
    for s in json.load(open(fn))["s"]:
        g, sid, name, season, basin, kt, src, pc, hpa, d0, d1, hit, dl, cs = s
        xy = np.cumsum(np.asarray(dl, float).reshape(-1, 2), axis=0) / 10.0
        cat = np.array([-1 if c == "u" else int(c) for c in cs])
        assert len(cat) == len(xy), sid
        t0, t1 = fy(d0), fy(d1) + 1 / 365
        i = len(rows)
        rows.append((g, sid, name, season, basin, kt, pc, hpa, t0, t1, xy[0, 0], xy[0, 1], len(xy)))
        if len(xy) < 2:
            continue
        d = np.hypot(*np.diff(xy, axis=0).T)
        f = np.concatenate([[0], np.cumsum(d)]) / max(d.sum(), 1e-9)      # time along the track ~ distance
        tt = t0 + f * (t1 - t0)
        for k in range(len(xy) - 1):
            seg.append((xy[k, 0], xy[k, 1], xy[k + 1, 0], xy[k + 1, 1], max(cat[k], cat[k + 1]), tt[k + 1], i))
S = pd.DataFrame(rows, columns="g sid name season basin kt pcat hpa t0 t1 lon lat n".split())
G = np.asarray(seg, np.float64)
o = np.argsort(G[:, 5], kind="stable"); G = G[o]
np.savez_compressed("storms/segments.npz", seg=G.astype(np.float32), t=G[:, 5], storm=G[:, 6].astype(np.int32))
S.to_csv("storms/storms.csv", index=False)

print(len(S), "storms,", len(G), "segments,", S.season.min(), "-", S.season.max(), "last start", S.t0.max().round(3))
print("lon range", G[:, 0].min(), G[:, 0].max(), "lat", G[:, 1].min(), G[:, 1].max())
print("peak cat counts", S.pcat.value_counts().sort_index().to_dict())
print("basin", S.basin.value_counts().to_dict())
cross = [(r.name, r.season) for r in S.itertuples() if 0]  # placeholder
sgn = pd.DataFrame({"i": G[:, 6].astype(int), "a": G[:, 1], "b": G[:, 3]})
cr = sgn[(sgn.a * sgn.b) < 0].i.unique()
print("tracks crossing the equator:", len(cr), S.iloc[cr][["sid", "name", "season", "basin"]].values.tolist()[:12])
print("closest genesis to equator:", S.assign(a=S.lat.abs()).nsmallest(6, "a")[["name", "season", "basin", "lat", "pcat"]].values.tolist())
m = pd.DataFrame({"i": G[:, 6].astype(int), "a": np.minimum(np.abs(G[:, 1]), np.abs(G[:, 3])), "c": G[:, 4]})
ts = m[m.c >= 1].groupby("i").a.min().nsmallest(6)
print("closest to equator at TS strength:", [(S.name[i], S.season[i], round(v, 1)) for i, v in ts.items()])
print("South Atlantic:", S[S.basin == "SA"][["name", "season", "pcat", "kt"]].values.tolist())
ts34 = S[S.pcat >= 1]
print("TS+/yr 1980-2025:", ts34[ts34.season.between(1980, 2025)].groupby("season").size().mean().round(1),
      "share WP:", (ts34[ts34.season.between(1980, 2025)].basin == "WP").mean().round(3))
print("cat5 by decade:", S[S.pcat == 6].groupby(S.season // 10 * 10).size().to_dict())
print("strongest:", S.nlargest(6, "kt")[["name", "season", "kt", "hpa"]].values.tolist(), S[S.hpa > 0].nsmallest(4, "hpa")[["name", "season", "hpa"]].values.tolist())
print("per year TS+:", ts34.groupby("season").size().iloc[::10].to_dict(), "2025", (ts34.season == 2025).sum(), "2026", (ts34.season == 2026).sum())
for nm, yr in [("Katrina", 2005), ("Haiyan", 2013), ("Patricia", 2015), ("Tip", 1979), ("Andrew", 1992), ("Mitch", 1998), ("Nargis", 2008), ("Sandy", 2012), ("Maria", 2017), ("Ian", 2022), ("Tracy", 1974), ("Camille", 1969), ("Gilbert", 1988), ("Wilma", 2005), ("Idai", 2019), ("Dorian", 2019), ("Winston", 2016), ("Melissa", 2025), ("Vamei", 2001), ("Catarina", 2004), ("Freddy", 2023), ("Nancy", 1961), ("Bhola", 1970), ("Hugo", 1989), ("Irma", 2017), ("Mangkhut", 2018), ("Otis", 2023), ("Milton", 2024), ("Beryl", 2024), ("John", 1994), ("Vera", 1959), ("Hazel", 1954)]:
    q = S[(S.name.str.upper() == nm.upper()) & (S.season.between(yr - 1, yr + 1))]
    print(nm, yr, q[["season", "basin", "kt", "hpa", "pcat", "t0", "t1"]].round(2).values.tolist())

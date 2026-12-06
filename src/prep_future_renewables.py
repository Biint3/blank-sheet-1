"""Wind and solar to 2030: a scenario, not a forecast.

Europe's mapped wind and solar fleets grow by the same factor the EU's final national energy and
climate plans (NECPs) imply for 2024 -> 2030: wind 231 -> 450 GW, solar 338 -> 670 GW (Ember).
Every country grows by that same factor; the extra capacity is drawn as new farms placed near
that country's farms built since 2015.  Locations are illustrative.
-> data/plants_renew_future.csv
"""
import os, sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
from frame import W, H, X0, X1, Y0, Y1

GROW = {"wind": 450 / 231, "solar": 670 / 338}
d = pd.read_csv("data/plants.csv")
d = d[d.fuel.isin(["wind", "solar"])].copy()
d["future"] = 0
land = np.load("data/base.npz")["land"]
px = (X1 - X0) / W


def is_land(x, y):
    i = np.clip(((Y1 - y) / px).astype(int), 0, H - 1); j = np.clip(((x - X0) / px).astype(int), 0, W - 1)
    return land[i, j] > 0.5


rng = np.random.default_rng(2030)
new = []
for fuel, g in GROW.items():
    F = d[(d.fuel == fuel) & d.t_out.isna()]
    tot = 0.0
    for country, f in F.groupby("country"):
        c24, c25 = f[f.t_in < 2025].cap.sum(), f.cap.sum()
        need = g * c24 - c25
        tpl = f[(f.t_in >= 2015) & (f.cap <= 700)]
        if need <= 0 or len(tpl) < 5:
            continue
        tpl = tpl.reset_index(drop=True)
        tl = is_land(tpl.x.values, tpl.y.values)
        w = (tpl.cap / tpl.cap.sum()).values
        got = 0.0
        while got < need:
            k = rng.choice(len(tpl), p=w)
            r = tpl.iloc[k]
            sd = 28_000 if tl[k] else 40_000
            for _ in range(20):                            # stay on land (or at sea) like the template farm
                x = r.x + rng.normal(0, sd); y = r.y + rng.normal(0, sd)
                if is_land(np.array([x]), np.array([y]))[0] == tl[k]:
                    break
            else:
                continue
            new.append(dict(name="scenario", country=country, fuel=fuel, sub=r["sub"], tech=r.tech, cap=r.cap, lat=np.nan, lon=np.nan,
                            t_in=2026 + 5 * rng.random() ** 0.9, t_out=np.nan, imputed=0, x=x, y=y, future=1))
            got += r.cap
        tot += got
    print(fuel, f"2025 {F.cap.sum()/1e3:.0f} GW, 2030 {(F.cap.sum()+tot)/1e3:.0f} GW")
out = pd.concat([d, pd.DataFrame(new)], ignore_index=True)
out.to_csv("data/plants_renew_future.csv", index=False)
n = pd.DataFrame(new)
print((n.groupby(["country", "fuel"]).cap.sum().unstack().fillna(0) / 1e3).round(1).sort_values("wind", ascending=False).head(12))

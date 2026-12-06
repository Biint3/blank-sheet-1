# Posting kit

Five videos, all 4:5 (1080×1350, fills the mobile feed), 35–45 s, 30 fps.
Each opens on the finished 2025 picture for 1.6 s, so the autoplay thumbnail is the strongest frame, then rewinds and plays.

| # | File (`out/…_1080x1350.mp4`) | Scope | Best for |
|---|---|---|---|
| 1 | `europe_switches_on` | Europe, all fuels, 1900–2025 | the flagship; broadest appeal |
| 2 | `the_atomic_age` | World, every reactor, 1954–2025 | biggest audience (global), strongest single finding |
| 3 | `europe_nuclear_age` | Europe, reactors only | nuclear X; France vs Germany |
| 4 | `europe_coal_rise_and_fall` | Europe, coal only | climate X; the UK story |
| 5 | `europe_wind_and_solar` | Europe, wind + solar, 2000–2025 | renewables X; the most "wow" growth |

Suggested order: 1 first. If it lands, post 2 a few days later as "I did the whole world", then 3–5 as replies/quote-posts
to whichever argument breaks out under the first one. Don't post all five in one day.

---

## 1 · Europe switches on

**Post (pick one)**

> I mapped every power plant in Europe by the year it switched on.
>
> 125 years in 40 seconds. Watch what happens to coal at the end.

> Wind is now the biggest power fleet in Europe by capacity. Bigger than gas, coal or nuclear.
>
> I mapped 61,000 power plants by the year they opened, and closed, to see how we got here.

**Reply thread** (stills in `out/stills/`)

1. `all_1936.png` — Electricity started with water. By 1960 Europe had already built 38% of the hydro it has today, almost all of it in the Alps, the Pyrenees and Scandinavia.
2. `all_1968.png` — Then coal, built directly on the coalfields: the Ruhr, Silesia, the English Midlands. You can read the geology off the map.
3. `all_1988.png` — 1977–1990: France connects 50 reactors, 52 GW, in 14 years. Nothing else on this map happens that fast until solar in the 2020s.
4. `all_2008.png` — Gas arrives late and all at once: 78 GW in 1990, 220 GW by 2010.
5. `all_2025.png` — The last 15 years: wind goes from 76 GW to 271 GW, and utility-scale solar more than triples after 2019. The grey rings are closed plants: 253 coal sites and 118 reactors.
6. Crossovers in this dataset: wind capacity passed nuclear in 2015, coal in 2020, hydro in 2022, gas in late 2024.
7. Caveats (post these before someone else does):
   - Capacity is not generation. A GW of wind produces roughly a third of what a GW of nuclear does in a year.
   - Plants ≥ 1 MW only. Rooftop solar is missing, so solar is undercounted by more than half.
   - Plants demolished before ~2000 are mostly absent from open databases, so the early coal era is understated.
   - No plant-level data for Russia, Belarus or Turkey.
   - About 6% of capacity had no recorded opening year and was placed using its country's build-out curve.
8. Data: powerplantmatching (PyPSA), IAEA PRIS via GeoNuclearData, WRI Global Power Plant Database, Natural Earth, AWS Terrain Tiles.

---

## 2 · The atomic age (world)

**Post (pick one)**

> The world runs about as many nuclear reactors today as it did in 1990.
>
> I mapped all 651 ever connected to a grid, from first power to shutdown.

> I mapped every nuclear reactor ever built, by the day it switched on and the day it shut.
>
> Watch Japan in 2011. Then watch China.

**Reply thread** (`out/stills/world_*.png`)

1. `world_1972.png` — 1954–1970: a British, American and French project. 72 reactors by 1970.
2. `world_1988.png` — The 1980s: 228 reactors open, more than in any other decade. Three Mile Island (1979) and Chernobyl (1986) are marked on the chart. The build-out doesn't stop at either; it stops around 1990, when the orders placed before them run out.
3. `world_2014.png` — March 2011. Japan idles all of its reactors within 14 months. 19 are still offline today. They're drawn faint, and not counted while idle.
4. `world_2025.png` — Since 2010 the world has opened 94 reactors and closed 92. 48 of the 94 are in China.
5. Western Europe peaked at 162 reactors in 1990 and has 91 now. North America: 127 → 113. China: 0 → 59.
6. Caveats: counts are reactors, not output (new ones are 3–10× larger than 1960s units). Japan's idled units remain "operable" in IAEA statistics; I drop them while offline, which is why my 2012 dip is deeper than the IAEA's. Data is IAEA PRIS / WNA via GeoNuclearData, updated by hand through 2025, so a late-2025 grid connection or two may be missing.

---

## 3 · Europe's nuclear age

> France runs more than a third of Europe's nuclear reactors.
>
> I mapped every one on the continent, from the day it started to the day it shut.

Thread material:
- 286 power reactors have operated in the frame; 127 have closed (grey rings).
- France: 50 reactors in 14 years (1977–1990).
- The reactor count peaked in 1990. Since then, closures outnumber openings almost 3 to 1 (102 vs 38).
- Germany: 8 shut in 2011, the last 3 in April 2023.
- Since 2020: 22 closed, 6 opened.

## 4 · The rise and fall of coal

> Britain invented coal power. In 2024 it shut its last coal plant.
>
> I mapped every coal power station in Europe, by the year it opened and closed.

Thread material:
- Coal plants sit on coalfields: the Ruhr, Silesia, the English Midlands, Maritsa, Kozani.
- For twenty years (1990–2010) the fleet barely moved: ~245 GW.
- Since 2010 more than a third has closed: 242 GW → 150 GW. 253 of 466 sites are now rings.
- Spain 13 → 3 GW, Portugal 2 → 0, UK 32 → 0. Germany and Poland hold about half of what's left.
- Caveats: plants demolished before ~2000 are mostly missing, so the early decades are understated. Ukrainian plants destroyed or occupied since 2022 are left as operating rather than shown as "closed".

## 5 · 25 years of wind and sun

> In 2000, wind power in Europe meant Denmark and a strip of northern Germany.
>
> I mapped every wind and solar farm built since.

Thread material:
- Wind + solar farms (≥ 1 MW): 31 GW in 2005, 447 GW in 2025. Fourteen-fold.
- Spain added 20 GW of wind in the 2000s, stalled for a decade, then came back with solar.
- Offshore wind fills in the North Sea after 2013.
- Rooftop solar is *not* on this map. It is more than half of Europe's solar, so the yellow is an undercount.

---

## Practical notes

- Post video natively. Put the repo/data link in a reply, never in the main post.
- Alt text (flagship): "Animated map of Europe from 1900 to 2025. Dots appear as power plants open, coloured by fuel: blue hydro first in the mountains, red coal on the coalfields, purple nuclear across France in the 1980s, orange gas in the 2000s, then teal wind and yellow solar covering the continent while coal plants turn into grey rings."
- To stamp your handle bottom-right on every frame: `HANDLE=@yourname VARIANT=all ./make_video.sh` (and `HANDLE=@yourname world/make_video.sh`).
- The numbers above come from the mapped dataset, not official statistics. They match official totals closely for coal, nuclear, wind and hydro; solar is lower because rooftop is excluded.

# Posting kit — "Europe switches on"

Upload `out/europe_switches_on_1080x1350.mp4` (4:5, 41 s, fills the mobile feed).
The first 1.6 s shows the finished 2025 map, so the autoplay thumbnail is the strongest frame.

## Main post (pick one)

**A — mirrors the format that worked for the leaf-out map**

> I mapped every power plant in Europe by the year it switched on.
>
> 125 years in 40 seconds. Watch what happens to coal at the end.

**B — leads with the finding**

> Wind is now the biggest power fleet in Europe by capacity. Bigger than gas, coal or nuclear.
>
> I mapped 61,000 power plants by the year they opened, and closed, to see how we got here.

**C — leads with the argument-starter**

> France switched on 50 nuclear reactors in 14 years.
>
> I mapped every power plant in Europe by the year it opened. You can see it happen at 0:17.

A is the safest. C will get the most quote-posts (nuclear vs. renewables is the most reliable argument on energy X).

## Reply thread (post as replies to yourself, one image each from `out/stills/`)

1. `1936.png` — Electricity started with water. By 1960 Europe had already built 38% of the hydro it has today, almost all of it in the Alps, the Pyrenees and Scandinavia.

2. `1968.png` — Then coal, built directly on the coalfields: the Ruhr, Silesia, the English Midlands. You can read the geology off the map.

3. `1988.png` — 1977–1990: France connects 50 reactors, 52 GW, in 14 years. Nothing else on this map happens that fast until solar in the 2020s.

4. `2011.png` — Gas arrives late and all at once: 78 GW in 1990, 235 GW by 2010.

5. `2025.png` — The last 15 years. Wind goes from 76 GW to 271 GW. Utility-scale solar more than triples since 2019. The grey rings are closed plants: 274 coal sites and 118 reactors gone.

6. Crossover dates in this dataset — wind capacity passed nuclear in 2015, coal in 2020, hydro in 2022, gas in late 2024.

7. Caveats, because someone will ask:
   - Capacity is not generation. A GW of wind produces roughly a third of what a GW of nuclear does over a year.
   - Plants ≥ 1 MW only. Rooftop solar is missing, so solar is undercounted by more than half.
   - Plants demolished before ~2000 are mostly absent from open databases, so the early coal era is understated.
   - No plant-level data for Russia, Belarus or Turkey.
   - About 6% of capacity had no recorded opening year and was placed using its country's build-out curve.

8. Data: powerplantmatching (PyPSA), IAEA PRIS via GeoNuclearData, WRI Global Power Plant Database, Natural Earth, AWS Terrain Tiles. Code: (link to repo)

## Practical notes

- Post the video natively; don't link to it. Put the repo link in a reply, not the main post.
- Alt text: "Animated map of Europe from 1900 to 2025. Dots appear as power plants open, coloured by fuel: blue hydro first in the mountains, red coal on the coalfields, purple nuclear across France in the 1980s, orange gas in the 2000s, then teal wind and yellow solar covering the continent while coal plants turn into grey rings."
- To add your handle to the bottom-right of every frame: `HANDLE=@yourname ./make_video.sh`

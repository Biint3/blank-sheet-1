# Posting kit

Nine videos, all 4:5 (1080×1350, fills the mobile feed), 50–75 s, 30 fps.
Each opens on the finished picture for 1.6 s, so the autoplay thumbnail is the strongest frame, then rewinds and plays.

| # | File (`out/…_1080x1350.mp4`) | Scope | Best for |
|---|---|---|---|
| 1 | `europe_switches_on` | Europe, all fuels, 1900–2025 | the flagship; broadest appeal |
| 2 | `the_atomic_age` | World, every reactor, 1954–2025 | biggest audience (global), strongest single finding |
| 3 | `europe_nuclear_age` | Europe, reactors only | nuclear X; France vs Germany |
| 4 | `europe_coal_rise_and_fall` | Europe, coal only | climate X; the UK story |
| 5 | `europe_wind_and_solar` | Europe, wind + solar, 2000–2025 | renewables X; the most "wow" growth |
| 6 | `the_atomic_age_2035` | World reactors, 1954–2035 (scenario after 2025) | "what happens next"; the China story |
| 7 | `europe_nuclear_age_2035` | Europe reactors, 1954–2035 (scenario after 2025) | follow-up to 3 |
| 9 | `europe_wind_and_solar_2030` | Europe wind + solar, 2000–2030 (scenario after 2025) | follow-up to 5; "can Europe actually do this?" |
| 8 | `liftoff` | World, every orbital launch, 1957–2026 | space X; a different audience entirely |

Suggested order: 1 first. If it lands, post 2 a few days later as "I did the whole world", then 3–5 as replies/quote-posts
to whichever argument breaks out under the first one. Don't post everything in one day.
The scenario versions (6, 7, 9) work best as the reply to "so what happens next?" under 2 and 3. `liftoff` stands alone.

---

## 1 · Europe switches on

**Post (pick one)**

> I mapped every power plant in Europe by the year it switched on.
>
> 125 years in 60 seconds. Watch what happens to coal at the end.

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

## 6 · The atomic age, to 2035 (scenario)

> 421 reactors run today. 56 more are under construction, and half of them are in China.
>
> I extended my map of every reactor ever built to 2035. Not one of the 56 is in North America.

Thread material:
- What the scenario is: every unit under construction today finishes on its announced schedule (or about 6 years after first concrete in China, 8 elsewhere), and only closures that are already announced happen (Spain's phase-out, the UK's AGRs, Beznau). Nothing that is merely planned is drawn.
- Result: about 457 reactors in 2030 and 462 in 2035, above the 2003 peak of 446.
- 28 of the 56 are in China: 59 reactors today, 87 by 2035, closing in on the United States' 94 and well past France's 57.
- Say this before anyone else does: it is an optimistic schedule (nuclear builds usually slip) and a conservative fleet (no new orders, no unannounced closures, and it assumes US licence extensions hold). It is a scenario, not a forecast. The video marks it "SCENARIO" and draws the projected part of the chart faded.
- Units under construction are drawn as hollow coloured rings until they connect.

## 7 · Europe's nuclear age, to 2035 (scenario)

> Europe has closed 127 reactors. This is what the next ten years look like if everything under construction gets finished, and everything scheduled to close does.

Same assumptions as 6. The picture: Spain closes five of its seven reactors, Britain retires its eight AGR units and gains Hinkley Point C, and most of the new units are at the edges of the map: four in Turkey, four in Egypt, three in Russia.

---

## 9 · Wind and sun, to 2030 (scenario)

> Europe's governments have promised to double wind and solar by 2030.
>
> This is what that looks like on the map: nearly as much in five years as in the last 25.

Thread material:
- The scenario: the EU's final national energy and climate plans add up to 450 GW of wind and 670 GW of solar in 2030, from 231 and 338 GW in 2024 (Ember's tally). That is ×1.95 and ×1.98. The video grows every country's mapped fleet by those factors.
- On the map that is about 375 GW of new farms on top of 447 GW today (plants ≥ 1 MW; rooftop solar not shown).
- Be upfront: the new sites are illustrative. They are placed near farms each country has built since 2015, not at real project locations, and every country gets the same growth factor rather than its own target. The video says "SCENARIO" and the last caption says the sites are illustrative.
- The honest framing is a question, not a prediction: wind added about 12 GW on this map in 2025; the target needs about 47 GW a year.

---

## 8 · Liftoff (rocket launches)

**Post (pick one)**

> In 1967 the world launched 139 rockets to orbit. That record stood for 54 years.
>
> Last year SpaceX launched 170 by itself.
>
> Every orbital launch since Sputnik, mapped:

> I mapped all 7,450 orbital launches since Sputnik.
>
> Watch Kazakhstan and northern Russia for the first 40 seconds. Then watch Florida.

**Reply thread** (`out/stills/liftoff_*.png`)

1. `liftoff_1968.png` — 1957 to 1964: from 3 launches a year to 100. The 1967 total of 139 would not be beaten until 2021.
2. `liftoff_1983.png` — For twenty years the USSR flew about 93 rockets a year, half of them from Plesetsk, near the Arctic Circle. With 1,688 launches it is still the busiest spaceport in history.
3. `liftoff_2005.png` — After 1991 Russia's rate falls by two thirds. 2004: 54 launches worldwide, the fewest since 1961.
4. `liftoff_2017.png` — China passes Russia in 2016 and has stayed ahead in every year since 2018.
5. `liftoff_2026.png` — 2021: 146. 2023: 221. 2025: 329. SpaceX went from 25 launches in 2020 to 170 in 2025, more than the whole world managed in any year before 2022.
6. Satellites: those launches carried about 31,000 satellites and spacecraft. 13,000 of them are Starlink. 1967: 195 payloads. 2025: 4,570.
6b. Reliability: 57% of launch attempts in the 1950s failed. In the 2020s, 4%.
7. Caveats: these are launch attempts aimed at orbit or beyond (failures included, drawn grey; suborbital tests such as early Starship flights excluded). 2026 is a partial year, through 5 December. "Europe" is ESA/Arianespace plus national European launchers, so Kourou in French Guiana is European. "US (other)" is every US launcher except SpaceX. Data: Jonathan McDowell's General Catalog of Artificial Space Objects (planet4589.org), CC-BY.

Alt text: "Animated world map from 1957 to 2026. Sparks rise from launch sites each time a rocket flies: red from Baikonur and Plesetsk through the Cold War, blue from Florida and California, then yellow across China and a teal burst from Florida and California as SpaceX takes over. A bar chart below counts launches per year, flat near 100 for decades, then tripling after 2020."

---

## 10 · Every storm since 1851 (new project)

`out/storm_tracks_1920x1080.mp4` (16:9) and `out/storm_tracks_portrait_1080x1350.mp4` (4:5, two stacked half-worlds).

**Hook options**
> 13,289 hurricanes, typhoons and cyclones since 1851.
> Not one has crossed the equator.

> 175 years of storms in 60 seconds. Watch the equator stay empty.

**Thread**
1. Every tropical cyclone track in NOAA's archive, drawn in the order they happened and coloured by wind strength.
2. Grey tracks have no wind record at all. Before aircraft (1944) and satellites (1960) a storm only existed if a ship or a coast met it. The "rise" in storms to 1970 is a rise in observers.
3. Since 1980, when satellites cover every ocean: about 89 tropical storms a year, with no trend in the number.
4. The equator is empty because a storm needs the Earth's rotation to spin, and that force is zero there. The closest named storm on record, Vamei (2001), formed at 1.4°N.
5. The South Atlantic has three tracks in 175 years. One hurricane: March 2004, Brazil.
6. The western North Pacific makes 29% of the world's storms.
7. Data: NOAA IBTrACS v04r01; simplified tracks from Tristan Hotham's open repository. Winds are 1-minute, Saffir-Simpson scale.

**Caveats to keep if challenged**: early winds (1950s–60s) were often overestimated, so the Category 5 count
is not a trend; the time along each track is interpolated by distance.

## 11 · Wind at sea (offshore wind farms)

`out/offshore_wind_1080x1350.mp4` (4:5, X, 91 s), `out/offshore_wind_wide_1920x1080.mp4` (16:9, LinkedIn, 91 s) and
`out/offshore_wind_wide_long_1920x1080.mp4` (16:9 long cut, 2.5 min, more farms labelled). Every label names the farm's owner;
the 16:9 versions also rank capacity by owner.

**Hook options**
> In 1991 Denmark put 11 turbines in the sea. Total: 5 MW.
> Today one turbine at Moray West makes three times that.

> Every offshore wind farm in Europe, in the order they were built. 5 MW to 39 GW in 34 years.

**Thread**
1. 1991, Vindeby: the first offshore wind farm in the world. Eleven turbines of 0.45 MW. It was taken down in 2017.
2. 2002, Horns Rev 1: 80 turbines in the open North Sea, the first at the scale of a power station.
3. 2013, London Array: 630 MW in the Thames Estuary, the largest in the world until 2018.
4. Germany had to build far out, up to 100 km from shore in 40 m of water, to stay clear of the Wadden Sea.
5. 2017, Hywind Scotland: the first floating wind farm. The orange dots are floating.
6. Hornsea 1 (2020) was the first above 1 GW. Hornsea 2 followed: 165 turbines, 89 km from the coast.
7. 2023, Hollandse Kust Zuid: 1.5 GW, the first built without subsidy.
8. Dogger Bank, 130 km from land, will be 3.6 GW when all three phases are complete.
9. The sea colour is real depth. The farms sit on the shallow shelf: that is why the North Sea leads.

**LinkedIn copy**
> Europe's offshore wind, farm by farm.
> 1991: 11 turbines, 5 MW. 2025: about 39 GW across 111 operating wind farms, 44% of it in UK waters.
> The map follows the build-out: Denmark first, then Britain, the German Bight, the Dutch coast, France, and Dogger Bank.
> Turbine size went from 0.45 MW to 14.7 MW in one working lifetime.

**Caveats to keep if challenged**: the list is curated by hand from operator and public figures (farms above about 20 MW),
dated by year of full operation; projects still commissioning at the end of 2025 are left out and only phase A of Dogger Bank is counted,
so the total is a little below industry totals. Turbine positions inside each farm are illustrative, not surveyed layouts.
Owners are the main developers or operators, not full shareholder lists, and stakes change hands; the owner ranking counts each
whole farm for its first-named owner, so it overstates lead partners (Ørsted most of all) and is not an equity ranking.

## LinkedIn (16:9, `*_wide_1920x1080.mp4`)

Upload the video natively (no link in the post; put the source in the first comment). LinkedIn
autoplays muted, which suits these: the captions carry the story.

**Europe switches on**
> 125 years of Europe's power stations, one dot per plant, in 60 seconds.
>
> Three things I did not expect when I mapped it:
> 1. More than a third of today's hydro was already built by 1960.
> 2. France switched on 50 reactors in 14 years. Nothing else moved that fast until solar in the 2020s.
> 3. Wind is now the largest fleet by capacity, but a GW of wind yields about a third of a GW of nuclear over a year.
>
> Data: Global Energy Monitor, open. Method and code in the comments.

**Liftoff**
> Every orbital launch since Sputnik: 7,000+ rockets in 60 seconds.
>
> The 1967 record (139 launches) stood for 54 years. In 2025 one company flew 170 times.
> The chart at the end is the whole story of reusability.
>
> Data: Jonathan McDowell's GCAT.

**Wind and sun to 2030 / The atomic age to 2035**: use the copy from sections 9 and 6, and keep the
word "scenario" in the first line.

## YouTube (narrated long cuts, `*_wide_long_1920x1080.mp4`)

Three videos of about three minutes, cut to an ElevenLabs voiceover (scripts in `narration/`).
Each caption carries a headline plus a line of historical context.

| Video | Title | Length |
|---|---|---|
| Europe | How Europe switched on: 125 years of power plants, mapped | 3:27 |
| Rockets | Every rocket launch since Sputnik, mapped (1957–2026) | 3:15 |
| Reactors | The atomic age: every nuclear reactor on Earth, 1954–2035 | 2:45 |

Description template:
> Every dot is a real power plant / launch / reactor, placed where it stands and switched on in the year it opened.
> Chapters: paste the caption years from `narration/<name>.json` (starts are in seconds).
> Data: Global Energy Monitor · IAEA PRIS via GEM · GCAT (J. McDowell). Code: this repository.
> The 2030/2035 segments are scenarios, not forecasts.

Chapters come straight from the json: `starts` are the timestamps, the caption headline is the title.
Add 3–5 tags (energy transition, data visualization, nuclear power, spaceflight, map animation) and
use a late frame (2025) as the thumbnail, since it is the most colourful.

## Practical notes

- Post video natively. Put the repo/data link in a reply, never in the main post.
- Alt text (flagship): "Animated map of Europe from 1900 to 2025. Dots appear as power plants open, coloured by fuel: blue hydro first in the mountains, red coal on the coalfields, purple nuclear across France in the 1980s, orange gas in the 2000s, then teal wind and yellow solar covering the continent while coal plants turn into grey rings."
- To stamp your handle bottom-right on every frame: `HANDLE=@yourname VARIANT=all ./make_video.sh` (likewise `world/make_video.sh`, `FUTURE=1 world/make_video.sh` and `rockets/make_video.sh`).
- The numbers above come from the mapped dataset, not official statistics. They match official totals closely for coal, nuclear, wind and hydro; solar is lower because rooftop is excluded.

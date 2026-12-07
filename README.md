# Europe switches on

An animated map of ~61,000 European power plants, 1900–2025: each one lights up in the year it
opened and turns into a grey ring in the year it closed. Dot area is proportional to capacity,
colour is fuel, and the strip along the bottom tracks installed capacity per fuel.

Outputs (`out/`, each as feed-ready `_1080x1350.mp4` and a `_2160x2700.mp4` master):

| Video | What it shows |
|---|---|
| `europe_switches_on` | all fuels, Europe, 1900–2025 |
| `europe_nuclear_age` | reactors only, Europe incl. Russia/Belarus, 1954–2025 |
| `europe_coal_rise_and_fall` | coal only, 1950–2025 |
| `europe_wind_and_solar` | wind and solar farms, 2000–2025 |
| `the_atomic_age` | every power reactor on Earth, 1954–2025, with a stacked chart by region |
| `the_atomic_age_2035` | the same, continued to 2035 as a scenario (units under construction + announced closures) |
| `europe_nuclear_age_2035` | Europe's reactors continued to 2035 under the same scenario |
| `europe_wind_and_solar_2030` | wind and solar continued to 2030 if Europe meets its national targets (illustrative sites) |
| `liftoff` | every orbital launch attempt since Sputnik, 1957–2026, with launches per year by operator |

`out/stills/` has key frames as PNG. `POST.md` has post copy, reply threads and caveats for each.

## Rebuild

```bash
pip install numpy pandas scipy pillow pyproj pyshp requests
./fetch_data.sh                       # open datasets -> data/raw
python3 src/prep_data.py              # -> data/plants.csv, data/plants_nuclear.csv
python3 src/basemap.py                # -> data/base.npz (shaded relief, EPSG:3035)
FULL=1 python3 src/basemap.py         # -> data/base_full.npz (for the nuclear variant)
VARIANT=all ./make_video.sh           # all | nuclear | nuclear_future | coal | renewables  (needs ffmpeg; ~15 min on 4 cores)
VARIANT=all python3 src/render.py still 1988 out/stills/all_1988.png

python3 src/prep_future_renewables.py # -> data/plants_renew_future.csv (then VARIANT=renewables_future ./make_video.sh)
python3 world/prep.py                 # -> world/reactors.csv, data/plants_nuclear_future.csv
python3 world/basemap.py              # -> world/base.npz (Equal Earth)
world/make_video.sh                   # -> out/the_atomic_age_*.mp4
FUTURE=1 world/make_video.sh          # -> out/the_atomic_age_2035_*.mp4

python3 rockets/prep.py               # -> rockets/launches.csv (needs world/base.npz for the map)
rockets/make_video.sh                 # -> out/liftoff_*.mp4
```

### Every storm since 1851 (`storms/`)

A separate project: all 13,289 tropical cyclone tracks in NOAA IBTrACS, animated in order.

    python3 storms/prep.py            # decode storms/data/tracks/*.json -> storms/segments.npz
    storms/make_video.sh              # 16:9  -> out/storm_tracks_1920x1080.mp4
    LAYOUT=portrait storms/make_video.sh   # 4:5 -> out/storm_tracks_portrait_1080x1350.mp4

Track data: NOAA IBTrACS v04r01 (public domain), simplified tracks from
github.com/Tristan-Hotham/hurricane-tracks (MIT, licence in `storms/data/`). Colour is the mean
intensity of the tracks through a pixel, brightness their number; tracks without a wind record are grey.

### Wind at sea (`offshore/`)

Offshore wind farms in Europe, 1991 to 2025, with a camera that travels to each milestone farm.

```bash
python3 offshore/base.py          # sea-depth and relief basemap from the cached terrain tiles -> offshore/base.npz
offshore/make_video.sh            # 4:5; LAYOUT=wide for 16:9; LAYOUT=wide PACE=1.8 for the long cut
```

- `offshore/farms.csv` is a hand-curated table (name, country, MW, year of full operation, position, floating, closed, turbines, owner).
  `owner` names the main developers or operators, not every shareholder; the owner bars in the 16:9 layout count a whole farm for its first-named owner.
  It holds farms above about 20 MW that were fully operating by the end of 2025; only phase A of Dogger Bank is counted.
- Turbine dots inside a farm are an illustrative hex grid at about 5.5 MW/km², not surveyed positions.
- The camera tour, captions and featured farms are the `SCENES` list in `offshore/render.py`.

### Formats

Every renderer takes two environment variables:

- `LAYOUT=wide` renders 16:9 (2560×1440 master, 1920×1080 copy) for LinkedIn and YouTube. Build the
  wide Europe basemaps first: `LAYOUT=wide python3 src/basemap.py` and `LAYOUT=wide FULL=1 python3 src/basemap.py`.
- `PACE` stretches the timeline. The default 1.5 gives 50–75 s; `PACE=3.5` gives the 2–3 minute
  long cut (file names get `_long`), `PACE=1.0` the original fast cut.

Example: `LAYOUT=wide PACE=3.5 VARIANT=all ./make_video.sh` → `out/europe_switches_on_wide_long_*.mp4`.

- `NARR=narration/<name>.json` fits a long cut to a voiceover: each caption appears as the narrator
  reaches it, the intro is dropped so the audio starts at 0:00, and the video runs one second past
  the audio before the outro. `narration/*.txt` are the scripts, `narration/*.json` the paragraph
  start times (from a transcription of the generated audio).

Narrated example: `LAYOUT=wide PACE=3.5 NARR=narration/europe.json VARIANT=all ./make_video.sh`, then
add the audio: `ffmpeg -i out/europe_switches_on_wide_long_1920x1080.mp4 -i europe.mp3 -c:v copy -c:a aac -b:a 192k out/europe_narrated.mp4`.

## Data

| Source | Used for |
|---|---|
| [powerplantmatching](https://github.com/PyPSA/powerplantmatching) (PyPSA, CC BY 4.0) | all plants except nuclear |
| [GeoNuclearData](https://github.com/cristianst85/GeoNuclearData) (from IAEA PRIS / WNA) | reactors, with real grid dates |
| [WRI Global Power Plant Database](https://github.com/wri/global-power-plant-database) | Iceland; recovering missing hydro dates |
| [GCAT](https://planet4589.org/space/gcat/) launch log (Jonathan McDowell, CC BY) | rocket launches |
| Natural Earth 10m, AWS Terrain Tiles | borders, lakes, relief |

## What was cleaned, and what to be honest about

- **Placeholder years.** The upstream file fills unknown opening years with a single year per
  country and fuel (38% of hydro capacity "opened in 1970"). Those spikes are detected and treated
  as undated. ~100 large hydro plants were re-dated by hand, more by matching to WRI by location,
  and the remainder (about 6% of total capacity, 10% of plants) were assigned a year drawn from the
  dated build-out curve of the same country and fuel.
- **Nuclear** is taken per reactor from PRIS-derived data instead, because merged multi-unit sites
  carried the date of the oldest unit. Closures after the dataset's last update were added by hand.
- **Unbuilt mega-projects** and double-counted offshore wind phases in the largest entries were
  removed or trimmed by hand (see `DROP` in `src/prep_data.py`).
- **Not shown:** plants under 1 MW (so rooftop solar, more than half of Europe's solar), plants
  demolished before roughly 2000 (open databases mostly track today's fleet plus recent closures),
  and anything in Russia, Belarus or Turkey (no plant-level data; drawn darker on the map).
- **Capacity is not generation.** The GW figures are nameplate capacity of the mapped plants.
- **Coal closures.** Merged multi-unit sites inherit the closing year of their first retired unit;
  the large ones still running (Opole, Turów, Połaniec, Lünen, Wilhelmshaven) were corrected by hand.
  Ukrainian plants destroyed or occupied since 2022 are left as operating, not shown as closures.
- **World reactors.** Grid connections and shutdowns after the source's last update (2024) were
  added by hand through 2025; a late-2025 connection may be missing. Japan's reactors idled after
  Fukushima are drawn faint and not counted while offline, although IAEA statistics keep them "operable".
- **2035 scenario.** Not a forecast. Units under construction connect on their announced date, or
  6 years (China) / 8 years (elsewhere) after construction start; ten construction starts newer than
  the dataset were added by hand. Only announced closures are applied (Spain, UK AGRs, Beznau).
  Planned-but-unstarted reactors and unannounced retirements are left out, and builds usually slip.
- **Rocket launches.** One event per launch attempt aimed at orbit or beyond, failures included
  (drawn grey); suborbital flights are excluded. Launch sites were mapped by hand from GCAT site
  codes, sea and air launches are placed at their approximate release point. Categories: SpaceX,
  other US launchers, USSR/Russia, China, Europe (ESA/Arianespace and national launchers, so Kourou
  counts as Europe), rest of world. The final year is partial.
- **Wind and solar 2030 scenario.** Not a forecast. Each country's mapped wind and solar capacity is
  grown by the factor the EU's final national plans imply in aggregate for 2024-2030 (wind 231 to
  450 GW, solar 338 to 670 GW, per Ember). The added farms are synthetic: sizes copied from, and
  positions jittered around, that country's farms built since 2015. Per-country targets are not used.

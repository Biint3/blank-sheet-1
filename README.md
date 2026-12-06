# Europe switches on

An animated map of ~61,000 European power plants, 1900–2025: each one lights up in the year it
opened and turns into a grey ring in the year it closed. Dot area is proportional to capacity,
colour is fuel, and the strip along the bottom tracks installed capacity per fuel.

- `out/europe_switches_on_1080x1350.mp4` — feed-ready 4:5 video
- `out/europe_switches_on_2160x2700.mp4` — 2x master
- `out/stills/` — key frames as PNG
- `POST.md` — post copy, reply thread and caveats

## Rebuild

```bash
pip install numpy pandas scipy pillow pyproj pyshp requests
./fetch_data.sh               # open datasets -> data/raw
python3 src/prep_data.py      # -> data/plants.csv
python3 src/basemap.py        # -> data/base.npz (shaded relief, EPSG:3035)
./make_video.sh               # -> out/*.mp4   (needs ffmpeg, ~12 min on 4 cores)
python3 src/render.py still 1988 out/stills/1988.png
```

## Data

| Source | Used for |
|---|---|
| [powerplantmatching](https://github.com/PyPSA/powerplantmatching) (PyPSA, CC BY 4.0) | all plants except nuclear |
| [GeoNuclearData](https://github.com/cristianst85/GeoNuclearData) (from IAEA PRIS / WNA) | reactors, with real grid dates |
| [WRI Global Power Plant Database](https://github.com/wri/global-power-plant-database) | Iceland; recovering missing hydro dates |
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

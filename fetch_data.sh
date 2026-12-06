#!/usr/bin/env bash
# Download the open datasets used by src/prep_data.py and src/basemap.py
set -euo pipefail
mkdir -p data/raw && cd data/raw
curl -sL -o powerplants.csv https://raw.githubusercontent.com/PyPSA/powerplantmatching/master/powerplants.csv
curl -sL -o nuc.csv https://raw.githubusercontent.com/cristianst85/GeoNuclearData/master/data/csv/denormalized/nuclear_power_plants.csv
curl -sL -o wri.csv https://raw.githubusercontent.com/wri/global-power-plant-database/master/output_database/global_power_plant_database.csv
curl -sL -o ne10.zip https://naturalearth.s3.amazonaws.com/10m_cultural/ne_10m_admin_0_countries.zip
curl -sL -o lakes.zip https://naturalearth.s3.amazonaws.com/10m_physical/ne_10m_lakes.zip
mkdir -p gcat
curl -fsSL -o gcat/launchlog.tsv https://planet4589.org/space/gcat/tsv/launch/launchlog.tsv

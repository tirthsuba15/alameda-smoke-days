#!/bin/sh
# Downloads the EPA AirData "Daily AQI by County" files used by analysis.py (about 50 MB).
mkdir -p data/raw && cd data/raw
for y in $(seq 2000 2024); do
  curl -sfO "https://aqs.epa.gov/aqsweb/airdata/daily_aqi_by_county_$y.zip" && echo "got $y"
done

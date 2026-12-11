# Smoke Days at School

**How wildfire smoke changed Alameda County's air, 2000–2024**
Tirth Suba · Bay Area Winter Research Showcase · December 11, 2026

📄 **Slides:** [`slides/Smoke_Days_at_School.pdf`](slides/Smoke_Days_at_School.pdf) (editable: [`.pptx`](slides/Smoke_Days_at_School.pptx))

## Research question

How much has wildfire smoke increased unhealthy air days in Alameda County, and how many school days has it affected?

## Key findings (2015–2024 compared with 2000–2014)

| | 2000–2014 | 2015–2024 | Test |
|---|---|---|---|
| Smoke days per year | 0.3 | 3.9 | Mann-Whitney U, p = 0.008 |
| Wildfire smoke events per year | 0.13 | 0.90 | Poisson rate test, p = 0.003 |
| Share of bad-air days caused by smoke | 2% | 34% | Fisher exact, p < 0.001* |

- The **3 worst air days in 25 years** were all wildfire smoke: the 2018 Camp Fire (AQI 248, 228) and the 2020 SCU/LNU fires (AQI 243).
- **27 school days** had unhealthy smoky air, and all of them came after fall 2017. On 16 of them the AQI was above 150 (unhealthy for everyone).
- Bay Area-controlled pollution improved: winter wood-burning days fell from 4.7 to 0.9 per year, in line with the Bay Area's 2008 wood-burning rules.

\*Days inside one fire event are not independent, so the event-level Poisson test is the more trustworthy one.

![Unhealthy days by year](figures/1_unhealthy_days_by_year.png)
![Worst AQI heatmap](figures/2_worst_aqi_heatmap.png)
![Unhealthy school days](figures/3_unhealthy_school_days.png)

## Data

- **U.S. EPA AirData, Daily AQI by County**, 2000–2024: https://aqs.epa.gov/aqsweb/airdata/download_files.html
  Public domain. One row per county per day: date, AQI (worst monitor in the county), and the pollutant that set the AQI. EPA has not published 2025 data for Alameda County yet.
- **CAL FIRE incident records** (https://www.fire.ca.gov/incidents), used to check fire dates.

## Method

1. Keep Alameda County, 2000–2024 (9,132 days). Flag days with AQI above 100 (309 days).
2. Label each one by its likely cause:
   - PM2.5 or PM10 in June–October → **wildfire smoke**
   - PM2.5 in November–February → **winter wood burning** (the Bay Area's Spare the Air season)
   - Ozone → **summer smog**
   - Exceptions: the Camp Fire (Nov 8–25, 2018, per CAL FIRE) counts as smoke, and July 4–5 counts as fireworks.
3. Group smoke days within 7 days of each other into **fire events** (`data/smoke_events.csv`). Check that the worst ones match real fires.
4. Mark approximate Tri-Valley **school days**: weekdays from Aug 15 to Jun 5, minus Thanksgiving week, winter break and spring break.
5. Compare 2000–2014 with 2015–2024 using Mann-Whitney U, Spearman, Poisson rate and Fisher exact tests (SciPy).

## Limitations

- County AQI is the worst monitor that day, not every neighborhood's air.
- "Smoke" is inferred from season and pollutant, not measured directly. NOAA HMS satellite smoke maps would confirm it.
- The school calendar is approximate.
- Smoke comes in a few large events (2017, 2018, 2020), so a 10-year comparison is a short window.

## Run it yourself

```sh
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
./download_data.sh            # ~50 MB from EPA
.venv/bin/python analysis.py  # prints results (see results.txt), writes data/*.csv and figures/
.venv/bin/python build_slides.py
```

## Files

| File | What it is |
|---|---|
| `analysis.py` | Loads EPA data, labels causes, runs tests, makes the 3 charts |
| `build_slides.py` | Builds the slide deck (PDF + PPTX) |
| `results.txt` | Full printed output of `analysis.py` |
| `data/*.csv` | Cleaned daily data and summary tables |
| `AI_USE_STATEMENT.md` | How AI was used and checked |

"""
Wildfire smoke and unhealthy air days in Alameda County, 2000-2024.

Data: U.S. EPA AirData "Daily AQI by County" files
      https://aqs.epa.gov/aqsweb/airdata/download_files.html
Run:  python analysis.py   (reads data/raw/*.zip, writes data/ and figures/)
"""
import glob
import zipfile

import matplotlib.pyplot as plt
from matplotlib import patheffects
import numpy as np
import pandas as pd
from scipy import stats

COUNTY = "Alameda"
FIRST, LAST = 2000, 2024          # full years available (EPA has no 2025 Alameda data yet)
UNHEALTHY = 100                   # AQI above 100 = unhealthy for sensitive groups
FIRE_MONTHS = [6, 7, 8, 9, 10]   # June-October = California fire season
# November is normally winter wood-burning season in the Bay Area (Spare the Air starts Nov 1),
# but the 2018 Camp Fire burned Nov 8-25, 2018 (CAL FIRE) and sent smoke here.
KNOWN_NOV_FIRES = [("2018-11-08", "2018-11-25")]

# Colors (colorblind-safe)
SMOKE, WINTER, OZONE, GREY = "#D55E00", "#0072B2", "#E69F00", "#999999"


# 1. Load ----------------------------------------------------------------
def load():
    frames = []
    for path in sorted(glob.glob("data/raw/daily_aqi_by_county_*.zip")):
        with zipfile.ZipFile(path) as z:
            df = pd.read_csv(z.open(z.namelist()[0]), dtype=str)
        frames.append(df[(df["State Name"] == "California") & (df["county Name"] == COUNTY)])
    df = pd.concat(frames)
    df["Date"] = pd.to_datetime(df["Date"])
    df["AQI"] = df["AQI"].astype(int)
    df = df[df["Date"].dt.year.between(FIRST, LAST)].sort_values("Date")
    return df.rename(columns={"Defining Parameter": "Pollutant"})[["Date", "AQI", "Category", "Pollutant"]]


# 2. Label each unhealthy day by its likely cause --------------------------
def cause(row):
    if row.AQI <= UNHEALTHY:
        return "OK"
    particles = row.Pollutant in ("PM2.5", "PM10")
    if particles and (row.Date.month, row.Date.day) in [(7, 4), (7, 5)]:
        return "Other (NO2 or fireworks)"
    in_known_fire = any(pd.Timestamp(a) <= row.Date <= pd.Timestamp(b) for a, b in KNOWN_NOV_FIRES)
    if particles and (row.Date.month in FIRE_MONTHS or in_known_fire):
        return "Smoke (fire-season particles)"
    if row.Pollutant in ("PM2.5", "PM10"):
        return "Winter particles (wood burning)"
    if row.Pollutant == "Ozone":
        return "Ozone (summer smog)"
    return "Other (NO2 or fireworks)"


# 3. Approximate Tri-Valley school calendar --------------------------------
def is_school_day(d):
    """Weekday between ~Aug 15 and ~Jun 5, minus the usual breaks.
    An approximation: real district calendars shift a few days each year."""
    if d.weekday() >= 5:
        return False
    md = (d.month, d.day)
    if (6, 5) < md < (8, 15):                       # summer
        return False
    if md >= (12, 20) or md <= (1, 3):              # winter break
        return False
    thanksgiving = pd.Timestamp(d.year, 11, 1) + pd.offsets.WeekOfMonth(week=3, weekday=3)
    if d.month == 11 and thanksgiving.day - 3 <= d.day <= thanksgiving.day + 1:
        return False
    if d.month == 4 and d.day <= 7:                 # spring break (approx.)
        return False
    return True


def school_year(d):
    return f"{d.year}-{str(d.year + 1)[2:]}" if d.month >= 8 else f"{d.year - 1}-{str(d.year)[2:]}"


def main():
    df = load()
    df["Cause"] = df.apply(cause, axis=1)
    df["Year"] = df.Date.dt.year
    df["SchoolDay"] = df.Date.apply(is_school_day)
    df.to_csv("data/alameda_daily_aqi_2000_2024.csv", index=False)

    bad = df[df.Cause != "OK"]
    by_year = (bad.pivot_table(index="Year", columns="Cause", values="AQI", aggfunc="count")
                  .reindex(range(FIRST, LAST + 1)).fillna(0).astype(int))
    by_year.to_csv("data/unhealthy_days_by_year.csv")

    print(f"Days of data: {len(df)}  ({df.Date.min().date()} to {df.Date.max().date()})")
    print(f"Unhealthy days (AQI>{UNHEALTHY}): {len(bad)}")
    print(bad.Cause.value_counts().to_string(), "\n")

    # --- Check: the worst days should match known fires ---
    print("Top 12 worst days (check against known fires):")
    print(df.nlargest(12, "AQI")[["Date", "AQI", "Pollutant", "Cause"]].to_string(index=False), "\n")

    # --- Test: more smoke days in 2015-2025 than 2000-2014? ---
    smoke_col = "Smoke (fire-season particles)"
    smoke = by_year.get(smoke_col, pd.Series(0, index=by_year.index))
    early, late = smoke.loc[2000:2014], smoke.loc[2015:2024]
    u = stats.mannwhitneyu(late, early, alternative="greater")
    rho = stats.spearmanr(smoke.index, smoke.values)
    print(f"Smoke days/year: 2000-14 mean {early.mean():.1f} | 2015-24 mean {late.mean():.1f}")
    print(f"Totals: 2000-14 {early.sum()} | 2015-24 {late.sum()}")
    print(f"Mann-Whitney U (late > early): U={u.statistic:.0f}, p={u.pvalue:.3f}")
    print(f"Spearman trend: rho={rho.statistic:.2f}, p={rho.pvalue:.3f}")
    share_late = late.sum() / bad[bad.Year >= 2015].shape[0]
    share_early = early.sum() / max(1, bad[bad.Year < 2015].shape[0])
    print(f"Share of unhealthy days caused by smoke: 2000-14 {share_early:.0%} | 2015-24 {share_late:.0%}")
    n_early, n_late = (bad.Year < 2015).sum(), (bad.Year >= 2015).sum()
    table = [[late.sum(), n_late - late.sum()], [early.sum(), n_early - early.sum()]]
    odds, p_share = stats.fisher_exact(table, alternative="greater")
    print(f"Fisher exact test on share (days not fully independent!): odds ratio={odds:.1f}, p={p_share:.2g}")

    # Group smoke days into fire EVENTS: smoke days within 7 days of each other = one event
    sd = bad[bad.Cause == smoke_col].Date.sort_values()
    event_id = (sd.diff().dt.days > 7).cumsum()
    events = sd.groupby(event_id).agg(["min", "max", "count"])
    events.columns = ["start", "end", "smoke_days"]
    events["peak_AQI"] = [bad[(bad.Date >= a) & (bad.Date <= b)].AQI.max() for a, b in zip(events.start, events.end)]
    events.to_csv("data/smoke_events.csv", index=False)
    print(f"\nSmoke EVENTS: {len(events)} total | 2000-14: {(events.start.dt.year < 2015).sum()} "
          f"| 2015-24: {(events.start.dt.year >= 2015).sum()}")
    print(events.to_string(index=False))
    k1, k2 = (events.start.dt.year >= 2015).sum(), (events.start.dt.year < 2015).sum()
    pt = stats.poisson_means_test(k1, 10, k2, 15, alternative="greater")
    print(f"Fire events per year: 2000-14 {k2/15:.2f} | 2015-24 {k1/10:.2f}  "
          f"(Poisson rate test p={pt.pvalue:.3f})\n")

    # --- School days ---
    school_bad = bad[bad.SchoolDay]
    sy = school_bad.assign(SY=school_bad.Date.apply(school_year))
    sy_counts = sy.pivot_table(index="SY", columns="Cause", values="AQI", aggfunc="count").fillna(0).astype(int)
    all_sy = [f"{y}-{str(y + 1)[2:]}" for y in range(FIRST, LAST)]
    sy_counts = sy_counts.reindex(all_sy).fillna(0).astype(int)
    sy_counts.to_csv("data/unhealthy_school_days_by_school_year.csv")
    smoke_school = school_bad[school_bad.Cause == smoke_col]
    print(f"Unhealthy school days total: {len(school_bad)}; from smoke: {len(smoke_school)}")
    print(f"Smoke school days AQI>150 (unhealthy for everyone): {(smoke_school.AQI > 150).sum()}")
    print("Worst school years for smoke:")
    print(sy_counts.get(smoke_col, pd.Series(dtype=int)).sort_values(ascending=False).head(5).to_string())

    figures(df, by_year, sy_counts, smoke_col)


def style(ax, title, subtitle):
    ax.set_title(title, loc="left", fontsize=17, fontweight="bold", pad=28)
    ax.text(0, 1.02, subtitle, transform=ax.transAxes, fontsize=11.5, color="#555")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.tick_params(labelsize=11)


def figures(df, by_year, sy_counts, smoke_col):
    plt.rcParams["font.family"] = "Helvetica"
    order = [smoke_col, "Ozone (summer smog)", "Winter particles (wood burning)", "Other (NO2 or fireworks)"]
    colors = [SMOKE, OZONE, WINTER, GREY]

    # Figure 1: unhealthy days per year by cause
    fig, ax = plt.subplots(figsize=(11, 6))
    bottom = np.zeros(len(by_year))
    for c, col in zip(order, colors):
        if c in by_year:
            ax.bar(by_year.index, by_year[c], bottom=bottom, color=col, label=c, width=0.8)
            bottom += by_year[c].values
    for x, total in zip(by_year.index, bottom):
        if total >= 8:
            ax.text(x, total + 0.4, int(total), ha="center", fontsize=10)
    ax.set_ylabel("Days with AQI above 100", fontsize=12)
    ax.set_xticks(range(FIRST, LAST + 1, 5))
    ax.set_ylim(0, bottom.max() * 1.3)
    totals = dict(zip(by_year.index, bottom))
    for yr, label in [(2008, "Lightning\nfires"), (2017, "Tubbs"), (2018, "Camp\nFire"), (2020, "SCU/LNU\nfires")]:
        ax.text(yr, totals[yr] + 1.4, label, ha="center", va="bottom", fontsize=9.5,
                color=SMOKE, fontweight="bold", linespacing=0.95)
    ax.legend(frameon=False, fontsize=11, loc="upper center", bbox_to_anchor=(0.5, -0.07), ncol=4)
    style(ax, "Since 2015, wildfire smoke has become a major cause of bad-air days",
          "Days per year with AQI above 100 (unhealthy for sensitive groups), by likely cause. Source: U.S. EPA AirData")
    fig.tight_layout()
    fig.savefig("figures/1_unhealthy_days_by_year.png", dpi=200)

    # Figure 2: month x year heatmap of worst AQI
    worst = df.pivot_table(index=df.Date.dt.month, columns="Year", values="AQI", aggfunc="max")
    fig, ax = plt.subplots(figsize=(11, 5.2))
    from matplotlib.colors import BoundaryNorm, ListedColormap
    cmap = ListedColormap(["#00E400", "#FFFF00", "#FF7E00", "#FF0000", "#8F3F97", "#7E0023"])
    norm = BoundaryNorm([0, 51, 101, 151, 201, 301, 500], cmap.N)
    im = ax.imshow(worst.values, aspect="auto", cmap=cmap, norm=norm)
    ax.set_yticks(range(12), ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])
    ax.set_xticks(range(0, len(worst.columns), 5), worst.columns[::5])
    cb = fig.colorbar(im, ax=ax, ticks=[25, 75, 125, 175, 250, 400], pad=0.01)
    cb.ax.set_yticklabels(["Good", "Moderate", "Sensitive", "Unhealthy", "Very unhealthy", "Hazardous"], fontsize=10)
    for (yr, mo), label in {(2018, 11): "Camp Fire", (2020, 9): "SCU/LNU", (2017, 10): "Tubbs"}.items():
        ax.text(list(worst.columns).index(yr), mo - 1, label, ha="center", va="center", fontsize=8,
                color="white", fontweight="bold",
                path_effects=[patheffects.withStroke(linewidth=2.5, foreground="black")])
    style(ax, "Summer smog has faded; the worst recent days are fall wildfire smoke",
          "Worst single-day AQI in each month. Uses official EPA AQI colors. Source: U.S. EPA AirData")
    fig.tight_layout()
    fig.savefig("figures/2_worst_aqi_heatmap.png", dpi=200)

    # Figure 2, ink-saving print version: only unhealthy months are colored
    fig, ax = plt.subplots(figsize=(11, 5.2))
    cmap_p = ListedColormap(["#FFFFFF", "#FDBF6F", "#E31A1C", "#6A3D9A"])
    norm_p = BoundaryNorm([0, 101, 151, 201, 500], cmap_p.N)
    im = ax.imshow(worst.values, aspect="auto", cmap=cmap_p, norm=norm_p)
    ax.set_xticks(np.arange(-0.5, len(worst.columns)), minor=True)
    ax.set_yticks(np.arange(-0.5, 12), minor=True)
    ax.grid(which="minor", color="#DDDDDD", linewidth=0.6)
    ax.tick_params(which="minor", length=0)
    ax.set_yticks(range(12), ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])
    ax.set_xticks(range(0, len(worst.columns), 5), worst.columns[::5])
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(facecolor=c, edgecolor="#999", label=l) for c, l in
                       zip(["#FFFFFF", "#FDBF6F", "#E31A1C", "#6A3D9A"],
                           ["AQI 100 or less", "101–150 Sensitive", "151–200 Unhealthy", "201+ Very unhealthy"])],
              loc="upper center", bbox_to_anchor=(0.5, -0.07), ncol=4, frameon=False, fontsize=10.5)
    for (yr, mo), label in {(2018, 11): "Camp Fire", (2020, 9): "SCU/LNU", (2017, 10): "Tubbs"}.items():
        ax.text(list(worst.columns).index(yr), mo - 1, label, ha="center", va="center", fontsize=8,
                color="white", fontweight="bold",
                path_effects=[patheffects.withStroke(linewidth=2.5, foreground="black")])
    style(ax, "Summer smog has faded; the worst recent days are fall wildfire smoke",
          "Worst single-day AQI in each month; only months above AQI 100 are colored. Source: U.S. EPA AirData")
    for s in ("left", "bottom"):
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    fig.savefig("figures/2_worst_aqi_heatmap_print.png", dpi=200)

    # Figure 3: school days with unhealthy air
    fig, ax = plt.subplots(figsize=(11, 6))
    smoke = sy_counts.get(smoke_col, pd.Series(0, index=sy_counts.index))
    other = sy_counts.sum(axis=1) - smoke
    x = np.arange(len(sy_counts))
    ax.bar(x, smoke, color=SMOKE, label="Smoke", width=0.8)
    ax.bar(x, other, bottom=smoke, color=GREY, label="Other causes", width=0.8)
    for i, (s, o) in enumerate(zip(smoke, other)):
        if s + o >= 3:
            ax.text(i, s + o + 0.2, int(s + o), ha="center", fontsize=10)
    ax.set_xticks(x[::3], sy_counts.index[::3], fontsize=10)
    ax.set_ylabel("School days with AQI above 100", fontsize=12)
    ax.set_ylim(0, (smoke + other).max() * 1.12)
    ax.legend(frameon=False, fontsize=11, loc="upper left")
    style(ax, "Every smoke school day in 25 years happened since 2017",
          "Approximate Tri-Valley school days with AQI above 100, by school year. Source: U.S. EPA AirData")
    fig.tight_layout()
    fig.savefig("figures/3_unhealthy_school_days.png", dpi=200)
    print("\nSaved 3 figures to figures/")


if __name__ == "__main__":
    import os
    os.makedirs("figures", exist_ok=True)
    main()

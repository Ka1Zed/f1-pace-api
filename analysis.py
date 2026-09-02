"""
F1 Hungarian GP 2026 - race pace and tyre degradation.

Laps only, no telemetry. Produces degradation.png and, if F1_DB_URL is set,
a laps table in PostgreSQL for the queries in queries.sql.
"""

# %% Setup
import os

import fastf1
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

# FastF1 does not create the cache directory itself.
os.makedirs("cache", exist_ok=True)
fastf1.Cache.enable_cache("cache")

session = fastf1.get_session(2026, "Hungary", "R")
session.load(telemetry=False, weather=False, messages=False)

laps = session.laps.copy()
laps["LapTimeSec"] = laps["LapTime"].dt.total_seconds()

# %% Explore
laps.info()
print(laps[["LapTime", "LapTimeSec"]].head())
print("missing lap times:", laps["LapTimeSec"].isna().sum())
print(laps["Compound"].value_counts())
print(laps["Team"].value_counts())
print(laps["Stint"].value_counts())
print(laps["LapTimeSec"].describe())

# 'None' compound is a literal string, not a null - and it coincides
# exactly with the missing TyreLife values.
print((laps["Compound"] == "None").sum())
print(((laps["Compound"] == "None") & laps["TyreLife"].isna()).sum())

# Fastest laps: check they are measured, not reconstructed by FastF1.
print(
    laps.nsmallest(5, "LapTimeSec")[
        ["Driver", "LapNumber", "LapTimeSec", "FastF1Generated", "TrackStatus"]
    ]
)

# TrackStatus concatenates codes when the status changes mid-lap:
# '12', '2671' etc. No '4' here, so there was no safety car.
print(laps["TrackStatus"].value_counts())


# %% Clean
def report(df, name):
    # Print how many laps survive a filter. Catches silent mistakes.
    print(f"{name:<25} {len(df):>5}")
    return df


clean = laps.copy()
report(clean, "raw")

clean = clean[clean["LapTimeSec"].notna()]
report(clean, "has lap time")

clean = clean[clean["Compound"] != "None"]
report(clean, "known compound")

clean = clean[(clean["PitInTime"].isna()) & (clean["PitOutTime"].isna())]
report(clean, "no pit laps")

# Standing start is a different kind of lap and is not flagged as a pit out.
clean = clean[clean["LapNumber"] != 1]
report(clean, "no first lap")

# Exact match: a lap where a VSC started halfway gets a concatenated status
# and is dropped whole.
clean = clean[clean["TrackStatus"] == "1"]
report(clean, "green flag")

# 107% is computed last, on already-clean data - otherwise slow laps
# inflate the median and loosen the threshold.
med = clean.groupby("Driver")["LapTimeSec"].transform("median")
clean = clean[clean["LapTimeSec"] <= med * 1.07]
report(clean, "within 107%")

# FastF1's own quality flag, for reference. Ours is stricter.
print("IsAccurate:", laps["IsAccurate"].sum(), " ours:", len(clean))

# The 107% step removed nothing - confirm the data really is that tight.
ratio = clean["LapTimeSec"] / clean.groupby("Driver")["LapTimeSec"].transform("median")
print(ratio.describe())

clean = clean.copy()

# %% Race pace
# transform() broadcasts the group median back onto every row.
# SQL equivalent: percentile_cont(0.5) WITHIN GROUP (ORDER BY lap_time_sec)
#                 OVER (PARTITION BY driver)
clean["DriverMedian"] = clean.groupby("Driver")["LapTimeSec"].transform("median")
clean["DeltaToMedian"] = clean["LapTimeSec"] - clean["DriverMedian"]

pace = (
    clean.groupby("Driver")["LapTimeSec"]
    .agg(["min", "median", "count"])
    .sort_values("median")
)
print(pace)

# Signs are inconsistent across drivers because this mixes fuel load
# and race phase, not just rubber. Kept to motivate the per-stint fit.
pivot = clean.pivot_table(
    index="Driver", columns="Compound", values="LapTimeSec", aggfunc="median"
)
print(pivot)

# %% Degradation
# Pooled fit: one line per compound across all drivers.
# Partly fits the gap between cars rather than wear within a stint.
for comp in ["SOFT", "MEDIUM", "HARD"]:
    sub = clean[clean["Compound"] == comp]
    slope = np.polyfit(sub["TyreLife"], sub["LapTimeSec"], 1)[0]
    print(f"pooled  {comp:<8} {slope:+.3f} s/lap  n={len(sub)}")

# Per-stint fit: one line per (Driver, Stint), then median across stints.
# Fuel still contaminates the slope, but identically for every stint.
rows = []
for (drv, stint), g in clean.groupby(["Driver", "Stint"]):
    if len(g) < 6:  # 3-4 points give noise, not a slope
        continue
    rows.append(
        {
            "Driver": drv,
            "Stint": stint,
            "Compound": g["Compound"].iloc[0],
            "Slope": np.polyfit(g["TyreLife"], g["LapTimeSec"], 1)[0],
            "Laps": len(g),
        }
    )

deg = pd.DataFrame(rows)
print(deg.groupby("Compound")["Slope"].describe())
print(deg.groupby("Compound")["Laps"].describe())
print(
    deg[deg["Laps"] >= 10].groupby("Compound")["Slope"].agg(["median", "std", "count"])
)

# Same fit on DeltaToMedian. Slopes must come out identical - subtracting
# a per-group constant moves the intercept, not the angle. Self-check.
rows = []
for (drv, stint), g in clean.groupby(["Driver", "Stint"]):
    if len(g) < 10:
        continue
    rows.append(
        {
            "Driver": drv,
            "Compound": g["Compound"].iloc[0],
            "Slope": np.polyfit(g["TyreLife"], g["DeltaToMedian"], 1)[0],
            "Laps": len(g),
        }
    )

deg2 = pd.DataFrame(rows)
print(deg2.groupby("Compound")["Slope"].agg(["median", "std", "count"]))

# The long-tyre-life tail belongs to two midfield drivers on a one-stop,
# so their pace, not their rubber, lifts the HARD slope.
print(
    clean[clean["TyreLife"] > 35]
    .groupby("Driver")
    .agg(laps=("TyreLife", "count"), median_time=("LapTimeSec", "median"))
)

# %% Plot
fig, ax = plt.subplots(figsize=(8, 5))
for comp, color in [("SOFT", "red"), ("MEDIUM", "gold"), ("HARD", "grey")]:
    sub = clean[clean["Compound"] == comp]
    ax.scatter(
        sub["TyreLife"], sub["LapTimeSec"], s=8, alpha=0.3, color=color, label=comp
    )

ax.set_xlabel("Tyre life, laps")
ax.set_ylabel("Lap time, s")
ax.set_title("Hungarian GP 2026 - clean laps by compound")
ax.legend()
plt.savefig("degradation.png", dpi=150, bbox_inches="tight")
plt.close(fig)

# %% Export to PostgreSQL
# timedelta columns do not map to SQL, so export only what queries need.
# Columns are renamed to snake_case: PostgreSQL folds unquoted identifiers
# to lower case, so a column created as 'LapTimeSec' would have to be
# double-quoted in every query. snake_case keeps queries.sql readable.
export = clean[
    [
        "Driver",
        "Team",
        "LapNumber",
        "Stint",
        "Compound",
        "TyreLife",
        "LapTimeSec",
        "DeltaToMedian",
    ]
].rename(
    columns={
        "Driver": "driver",
        "Team": "team",
        "LapNumber": "lap_number",
        "Stint": "stint",
        "Compound": "compound",
        "TyreLife": "tyre_life",
        "LapTimeSec": "lap_time_sec",
        "DeltaToMedian": "delta_to_median",
    }
)

db_url = os.environ.get("F1_DB_URL")
if db_url:
    from sqlalchemy import create_engine

    engine = create_engine(db_url)
    export.to_sql("laps", engine, if_exists="replace", index=False)
    engine.dispose()
    print(f"exported {len(export)} laps to PostgreSQL")
else:
    export.to_csv("clean_laps.csv", index=False)
    print(f"F1_DB_URL not set - wrote {len(export)} laps to clean_laps.csv instead")

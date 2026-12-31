"""Draw the README chart: the highest water level of each year."""
# Just to see the results, not part of the ETL pipeline.
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from config import KAGGLE_CONFIG, STATION_CONFIG

CHART_PATH = Path("docs/water_levels.png")
LABELLED_YEARS = [1910, 1924, 1955, 1982, 2016]

df = pd.read_csv(KAGGLE_CONFIG.output_csv_path, parse_dates=["record_date"])

# Highest level per year, in metres
yearly_max = df.groupby(df["record_date"].dt.year)["water_level_mm"].max() / 1000
threshold = STATION_CONFIG.flood_threshold_mm / 1000
colors = ["#257de0" if level > threshold else "#c3c2b7" for level in yearly_max]

fig, ax = plt.subplots(figsize=(11, 4.8), dpi=160)
ax.bar(yearly_max.index, yearly_max, color=colors, width=0.75)
ax.axhline(threshold, color="#52514e", linewidth=1, linestyle="--")
ax.text(yearly_max.index.max() + 1.5, threshold, f"Flood alert\n{threshold:g} m",
        va="center", color="#52514e")

for year in LABELLED_YEARS:
    ax.text(year, yearly_max[year] + 0.12, f"{year}\n{yearly_max[year]:.2f} m",
            ha="center", va="bottom", color="#191919", fontsize=9,
            bbox={"facecolor": "white", "edgecolor": "none", "pad": 1})

ax.set_title("Highest water level of the Seine in Paris, per year",
             loc="left", fontsize=14, fontweight="bold", pad=14)
ax.set_ylabel("Water level (m)")
ax.set_xlim(yearly_max.index.min() - 1, yearly_max.index.max() + 1)
ax.set_ylim(0, 10)
ax.spines[["top", "right", "left"]].set_visible(False)
ax.tick_params(length=0)
ax.set_axisbelow(True)
ax.grid(axis="y", color="#e1e0d9", linewidth=0.8)
fig.text(0.01, 0.01, "Data: Hub'Eau hydrometry API", color="#52514e", fontsize=8)
fig.tight_layout(rect=(0, 0.03, 1, 1))

CHART_PATH.parent.mkdir(exist_ok=True)
fig.savefig(CHART_PATH)
print(f"Saved chart to {CHART_PATH}")
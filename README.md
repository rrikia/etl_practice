# Learning about ETL pipeline

This project is based on a tutorial about a Python ETL pipeline that downloads daily water levels of the Seine in Paris, cleans them, and saves them as one dataset from 1900 to today.

![Highest water level of the Seine in Paris per year](docs/water_levels.png)

In 12 of the 127 years from 1900 to 2026, the river rose above the 6 m alert level. The highest value is 8.62 m on 28 January 1910.

## How it works

```text
Hub'Eau API ──► Extract ──► Transform ──► Load (CSV)
                   ▲                         │
                   └── next run reads it ◄───┘
```

1. **Extract:** reads the saved CSV, finds the last date, and downloads only newer days.
2. **Transform:** converts types, translates French columns and values to English, adds a `flood_alert` column, and sorts the data.
3. **Load:** saves the result as a CSV file.

| File | Purpose |
| --- | --- |
| `config.py` | Settings: API, stations, file paths |
| `extract.py` | Loads saved data and calls the API |
| `transform.py` | Cleans, translates and removes duplicates |
| `load.py` | Creates the output folder |
| `pipeline.py` | Runs all steps in order |
| `plot_water_levels.py` | Draws the chart above |
| `pipeline.ipynb` | My learning notebook with notes and checks |

## Run it

You need [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/rrikia/paris-flood-etl.git
cd paris-flood-etl
uv sync

uv run python pipeline.py          # practice run with mock data
uv run python pipeline.py --real   # real data from the API
uv run python plot_water_levels.py # chart, needs a real run first
```

The CSV files are not in this repository, because the pipeline creates them:

- Mock run: `mock_output/mock_flood_dataset.csv`
- Real run: `kaggle/working/kaggle_dataset/paris_flood_dataset.csv`

## Result

The run on 31 December 2026 saved 53,943 records with 15 columns. Example rows (4 of 15 columns):

| station_code | record_date | water_level_mm | flood_alert |
| --- | --- | --- | --- |
| F700000109 | 1910-01-27 | 8483.0 | True |
| F700000109 | 1910-01-28 | 8620.0 | True |
| F700000109 | 1910-01-29 | 8610.0 | True |

The five station codes belong to one measuring site in Paris. Most of them replaced each other over time, and two have run in parallel since 2006.

## What I changed from the tutorial

This project is based on [The ETL Pipeline Handbook](https://www.freecodecamp.org/news/the-etl-pipeline-handbook-how-to-build-a-production-grade-pipeline-in-python/) by freeCodeCamp. I built it to learn how data pipelines work. My changes:

- Split the notebook into Python modules.
- Made it run locally without a Kaggle account. Each run continues from its own last output.
- Added a `--real` option, so the default run is a safe practice run.
- Added checks for the extract, transform and load steps in the notebook.
- Added the chart of yearly peaks to visualize the resulting dataset.

## Known limitations

- **Duplicates:** the duplicate check looks for French column names, but the saved data has English ones, so it doesn't find duplicates across runs. The current data has none, because each run only requests new days.
- **Unusual values:** some levels are negative, for example -1,253 mm in September 1946. They are kept and not flagged. -> Must fix these anomalies / outlier for a better chart
- **Network errors:** a failed request is not retried. That station is skipped for the run.

## Next steps

- [ ] Fix the duplicate check and add a test for it
- [ ] Move the notebook checks into pytest
- [ ] Retry failed requests
- [ ] Flag unusual water levels

## Data source

[Hub'Eau](https://hubeau.eaufrance.fr/) hydrometry API, daily maximum water level (`HIXnJ`).
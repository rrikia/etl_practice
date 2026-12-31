# Part 4: Extract data
import os
import random
from datetime import date, timedelta
from typing import Dict, List, Optional, Tuple

import pandas as pd
import requests

from config import API_CONFIG, STATION_CONFIG

# Load the saved data from CSV if it exists, otherwise return an empty DataFrame
def load_csv(path: str) -> pd.DataFrame:
    """Load CSV file or return empty DataFrame if file does not exist.

    Args:
        path (str): Full path to the CSV file.

    Returns:
        pd.DataFrame: Loaded data, or empty DataFrame if file not found.

    Raises:
        pd.errors.ParserError: If the CSV is malformed.
    """
    if os.path.exists(path):
        return pd.read_csv(path, low_memory=False, parse_dates=True, delimiter=",")
    return pd.DataFrame()

# Decide what to fetch 
def determine_update_range(existing: pd.DataFrame) -> Tuple[bool, Optional[str]]:
    # Case 1: nothing saved yet
    if existing.empty:
        return True, STATION_CONFIG.earliest_date

    if "date_obs_elab" in existing.columns:
        record_colname = "date_obs_elab"
    elif "record_date" in existing.columns:
        record_colname = "record_date"
    else:
        raise KeyError(
            "Missing date column: expected 'date_obs_elab' or 'record_date'")

    s = pd.to_datetime(existing[record_colname], errors="coerce")
    last_day = s.max().date()
    yesterday = date.today() - timedelta(days=1)

    # Case 2: already up to date
    if last_day >= yesterday:
        return False, None

    # Case 3: fetch from the day after the last saved date
    next_day = (last_day + pd.Timedelta(days=1))
    return True, next_day.isoformat()

# Generate mock data 
def generate_mock_api_data(station_code: str, start_date: str, num_days: int = 10) -> List[Dict]:
    start = pd.to_datetime(start_date).date()
    records = []

    validation_statuses = ["Donnée validée", "Donnée brute", "Donnée pré-validée"]
    qualities = ["Bonne", "Non qualifiée", "Douteuse"]
    methods = ["Mesurée", "Calculée", "Expertisée"]

    for i in range(num_days):
        obs_date = start + timedelta(days=i)
        base_level = 5500 + int(station_code[-2:])
        noise = random.randint(-200, 200)
        water_level = base_level + noise

        record = {
            "code_site": "mock_" + station_code[1:],
            "code_station": "mock_" + station_code,
            "date_obs_elab": obs_date.isoformat(),
            "resultat_obs_elab": water_level,
            "date_prod": (obs_date + timedelta(days=1)).isoformat(),
            "code_statut": "1",
            "libelle_statut": random.choice(validation_statuses),
            "code_methode": "1",
            "libelle_methode": random.choice(methods),
            "code_qualification": "1",
            "libelle_qualification": random.choice(qualities),
            "longitude": 2.3522 + random.uniform(-0.01, 0.01),
            "latitude": 48.8566 + random.uniform(-0.01, 0.01),
            "grandeur_hydro_elab": "mock_HIXnJ",
        }
        records.append(record)

    return records


# Fetch one station
def fetch_single_station_data(station_code: str, start_date: str, use_mock: bool = True) -> pd.DataFrame:
    if use_mock:
        data = generate_mock_api_data(station_code, start_date, num_days=7)
        page_df = pd.DataFrame(data)
        page_df["date_obs_elab"] = pd.to_datetime(
            page_df["date_obs_elab"], errors="coerce").dt.normalize()
        return page_df
    else:
        session = requests.Session()
    frames = []
    cursor = start_date

    while True:
        params = {
            "code_entite": station_code,
            "grandeur_hydro_elab": API_CONFIG.metric,
            "date_debut_obs_elab": cursor,
            "size": API_CONFIG.max_per_page,
        }

        try:
            response = session.get(
                API_CONFIG.base_url,
                params=params,
                timeout=API_CONFIG.timeout_seconds
            )
            response.raise_for_status()
        except requests.RequestException as e:
            print(f"Error fetching data for station {station_code}: {e}")
            break

        data = response.json().get("data", [])
        if not data: # Empty response: we've exhausted this station
            break

        page_df = pd.DataFrame(data)
        page_df["date_obs_elab"] = pd.to_datetime(
            page_df["date_obs_elab"], errors="coerce").dt.normalize()
        frames.append(page_df)

        last_page_date = page_df["date_obs_elab"].max()
        yesterday = date.today() - timedelta(days=1)

        # Prevent infinite loop
        if pd.isna(last_page_date) or last_page_date.date() >= yesterday:
            break

        cursor = (last_page_date + pd.Timedelta(days=1)).strftime("%Y-%m-%d")

        if len(data) < API_CONFIG.max_per_page:
            break

    if frames:
        return pd.concat(frames, ignore_index=True)
    return pd.DataFrame()

# Fetch all stations
def fetch_all_data(start_date: str, use_mock: bool = True) -> pd.DataFrame:
    frames = []

    for station_code in STATION_CONFIG.codes:
        print(f"Fetching data for station {station_code}...")
        df_station = fetch_single_station_data(
            station_code, start_date, use_mock=use_mock)

        if not df_station.empty:
            print(f"  Got {len(df_station)} records")
            frames.append(df_station)
        else:
            print("  (no data)")

    if frames:
        return pd.concat(frames, ignore_index=True)
    return pd.DataFrame()
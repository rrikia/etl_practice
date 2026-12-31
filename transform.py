# Part 5: Transform data
#
#     (EXTRACT)
#     Raw API data
#         ↓
#     (TRANSFORM)
# 1. Type parsing (datetime, numeric)
# 2. Column renaming (French → English)
# 3. Categorical mapping (validation status, quality, method)
# 4. Derived columns computation (flood alert flag)
# 5. Column reordering (logical grouping)
# 6. Sorting & index reset
#         ↓
#     (LOAD)
#     Publication-ready dataset
#
# postprocess() at the bottom runs steps 1-6.
# remove_duplicates() runs before them, in pipeline.py.
from typing import List

import pandas as pd

from config import STATION_CONFIG


# ---------- Step 1: Type parsing (datetime, numeric) ----------

# Helper: convert the given columns to dates
def convert_to_date(df: pd.DataFrame, columns: List[str]) -> pd.DataFrame:
    """Convert the given columns to dates. Bad values become NaT."""
    df = df.copy()
    for col in columns:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce").dt.normalize()
    return df


# Helper: convert the given columns to numbers
def convert_to_numeric(df: pd.DataFrame, columns: List[str]) -> pd.DataFrame:
    """Convert the given columns to numbers. Bad values become NaN."""
    df = df.copy()
    for col in columns:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


# Guess which text columns hold dates or numbers, then convert them with the helpers
def auto_convert_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Find text columns that hold dates or numbers and convert them."""
    datetime_cols = []
    numeric_cols = []

    for col in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[col]):
            continue
        if pd.api.types.is_numeric_dtype(df[col]):
            continue

        if pd.api.types.is_object_dtype(df[col]) or pd.api.types.is_string_dtype(df[col]):
            sample = df[col].dropna().head(10)
            if len(sample) == 0:
                continue

            try:
                pd.to_datetime(sample, errors="raise", format="mixed")
                datetime_cols.append(col)
                continue
            except (ValueError, TypeError):
                pass

            try:
                pd.to_numeric(sample, errors="raise")
                numeric_cols.append(col)
                continue
            except (ValueError, TypeError):
                pass

    df = convert_to_date(df, datetime_cols)
    df = convert_to_numeric(df, numeric_cols)
    return df


# ---------- Step 2: Column renaming (French → English) ----------

# Column names: French (API) -> English
API_TO_EN = {
    "code_site": "location_code",
    "code_station": "station_code",
    "date_obs_elab": "record_date",
    "resultat_obs_elab": "water_level_mm",
    "date_prod": "data_production_date",
    "code_statut": "validation_status_code",
    "libelle_statut": "validation_status",
    "code_methode": "production_method_code",
    "libelle_methode": "production_method",
    "code_qualification": "quality_code",
    "libelle_qualification": "quality_assessment",
    "longitude": "longitude",
    "latitude": "latitude",
    "grandeur_hydro_elab": "hubeau_elab_code",
}

# English -> French, built automatically
EN_TO_API = {v: k for k, v in API_TO_EN.items()}


def rename_to_api_schema(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df.copy()
    columns_to_rename = {k: v for k, v in EN_TO_API.items() if k in df.columns}
    return df.rename(columns=columns_to_rename)


def rename_to_english(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df.copy()
    columns_to_rename = {}
    for src, dst in API_TO_EN.items():
        if src in df.columns and dst not in df.columns:
            columns_to_rename[src] = dst
    return df.rename(columns=columns_to_rename)

# ---------- Step 3: Categorical mapping (validation status, quality, method) ----------

# Values inside the columns: French -> English
CATEGORICAL_MAPPINGS = {
    "validation_status": {
        "Donnée validée": "validated",
        "Donnée brute": "raw",
        "Donnée pré-validée": "pre-validated",
    },
    "quality_assessment": {
        "Bonne": "good",
        "Non qualifiée": "unqualified",
        "Douteuse": "dubious",
    },
    "production_method": {
        "Calculée": "calculated",
        "Mesurée": "measured",
        "Expertisée": "expert-reviewed",
    },
}


# Translate known values and keep unknown ones as they are
def apply_categorical_mappings(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    for col_name, mapping in CATEGORICAL_MAPPINGS.items():
        if col_name in df.columns:
            df[col_name] = df[col_name].map(mapping).fillna(df[col_name])
    return df


# ---------- Step 4: Derived columns computation (flood alert flag) ----------

def add_derived_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Add columns computed from the raw data."""
    df = df.copy()
    if "water_level_mm" in df.columns:
        df["flood_alert"] = df["water_level_mm"] > STATION_CONFIG.flood_threshold_mm
    return df


# ---------- Step 5: Column reordering (logical grouping) ----------

COLUMN_ORDER = [
    # Identifiers and measurements
    "station_code", "record_date", "water_level_mm", "flood_alert",
    # Metadata about the observation
    "hubeau_elab_code", "data_production_date",
    "validation_status_code", "validation_status",
    "production_method_code", "production_method",
    "quality_code", "quality_assessment",
    # Location
    "location_code", "longitude", "latitude",
]


# Preferred columns first, all others stay at the end
def order_columns(df: pd.DataFrame) -> pd.DataFrame:
    present_cols = [c for c in COLUMN_ORDER if c in df.columns]
    other_cols = [c for c in df.columns if c not in present_cols]
    return df[present_cols + other_cols]


# ---------- Before steps 1-6: Remove duplicates (called in pipeline.py) ----------

# A record is identified by station + date + water level
# TODO: only knows the French column names, so it finds no duplicates in the saved (English) data
def create_dedup_key(df: pd.DataFrame) -> pd.Series:
    """Create unique deduplication key from station, day, and water level value.

    Key format: "station_code_YYYY-MM-DD_value"
    Example: "F700000109_2024-01-15_5800.0"
    """
    parts = []
    if "code_station" in df.columns:
        parts.append(df["code_station"].astype(str))
    if "date_obs_elab" in df.columns:
        parts.append(df["date_obs_elab"].dt.strftime("%Y-%m-%d"))
    if "resultat_obs_elab" in df.columns:
        parts.append(df["resultat_obs_elab"].astype(str))

    if not parts:
        return pd.Series(index=df.index, dtype="object")

    return pd.Series(
        ["_".join(row) for row in zip(*parts)],
        index=df.index
    )


# Keep only the new rows whose key is not saved yet
def remove_duplicates(existing: pd.DataFrame, new: pd.DataFrame) -> pd.DataFrame:
    if existing.empty or new.empty:
        return new.copy()

    existing_std = auto_convert_columns(existing)
    new_std = auto_convert_columns(new)

    existing_keys = set(create_dedup_key(existing_std).dropna())
    new_keys = create_dedup_key(new_std)

    mask = ~new_keys.isin(existing_keys)
    result = new.iloc[new_keys[mask].index].copy()
    return result


# ---------- Run steps 1-6 in order ----------

def postprocess(df: pd.DataFrame) -> pd.DataFrame:
    """Apply all post-processing transformations."""
    if df.empty:
        return df

    df = df.copy()

    # Step 1: Type parsing
    print("  1. Converting types...")
    df = auto_convert_columns(df)

    # Step 2: Column renaming (French → English), needed before step 4
    print("  2. Renaming columns (French → English)...")
    df = rename_to_english(df)

    # Step 3: Categorical mapping
    print("  3. Mapping categorical values...")
    df = apply_categorical_mappings(df)

    # Step 4: Derived columns computation
    print("  4. Adding derived columns...")
    df = add_derived_columns(df)

    # Step 5: Column reordering
    print("  5. Reordering columns...")
    df = order_columns(df)

    # Step 6: Sorting & index reset
    print("  6. Sorting and resetting index...")
    df = df.sort_values(["record_date", "station_code"]).reset_index(drop=True)

    return df
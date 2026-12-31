# Running the pipeline 

import sys

import pandas as pd

from config import KAGGLE_CONFIG
from extract import determine_update_range, fetch_all_data, generate_mock_api_data, load_csv
from load import create_output_dir
from transform import postprocess, remove_duplicates, rename_to_english

# The "existing" data in mock mode
mock_api_response = generate_mock_api_data("F700000109", "2026-01-15", num_days=5)

def run_etl_pipeline(use_mock: bool = True) -> pd.DataFrame:
    """Run the complete ETL pipeline: Extract → Transform → Load to CSV."""
    # 1. Load existing data
    if use_mock:
        loaded_df = pd.DataFrame(mock_api_response)
        loaded_df["date_obs_elab"] = pd.to_datetime(loaded_df["date_obs_elab"])
        loaded_df = rename_to_english(loaded_df)
    else:
        loaded_df = load_csv(KAGGLE_CONFIG.input_csv)
    print(f"Loaded {len(loaded_df)} existing records")

    # 2. Decide what to fetch
    should_update, start_date = determine_update_range(loaded_df)
    if not should_update or start_date is None:
        print("Dataset is current. Returning existing data.")
        return loaded_df

    # 3. Extract
    fetched_data = fetch_all_data(start_date, use_mock=use_mock)
    print(f"Extracted {len(fetched_data)} raw records")

    # 4. Transform 1: remove duplicates
    deduped_fetched_data = remove_duplicates(loaded_df, fetched_data)
    print(f"Removed {len(fetched_data) - len(deduped_fetched_data)} duplicates")

    # 5. Transform 2: merge with existing data
    new_df_english = rename_to_english(deduped_fetched_data)
    merged_historical_and_new = pd.concat([loaded_df, new_df_english], ignore_index=True)

    # 6. Transform 3: clean
    processed_records = postprocess(merged_historical_and_new)

    # 7. Load: save as CSV
    create_output_dir(use_mock=use_mock)
    if use_mock:
        output_path = KAGGLE_CONFIG.mock_output_csv_path
    else:
        output_path = KAGGLE_CONFIG.output_csv_path
    processed_records.to_csv(output_path, index=False)
    print(f"Saved {len(processed_records)} records to {output_path}")

    return processed_records

if __name__ == "__main__":
    use_real_api = "--real" in sys.argv
    run_etl_pipeline(use_mock=not use_real_api)
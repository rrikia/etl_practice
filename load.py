# Part 6: Load data 
from config import KAGGLE_CONFIG

def create_output_dir(use_mock: bool = False) -> None:
    """Create the output folder for mock or real data."""
    output_dir = KAGGLE_CONFIG.mock_output_dir if use_mock else KAGGLE_CONFIG.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
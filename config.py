# 3 config classes for the ETL pipeline
from dataclasses import dataclass, field
from pathlib import Path
from typing import List

@dataclass
class APIConfig:
    """API configuration for HubEau data fetching, similar to an "address book" for the API.
    """
    use_mock: bool = True
    base_url: str = "https://hubeau.eaufrance.fr/api/v2/hydrometrie/obs_elab"
    metric: str = "HIXnJ"  # Daily max water level (elaborated observations)
    # Pagination: fetch 20k records per request (API Limit)
    max_per_page: int = 20000
    timeout_seconds: int = 60  # Network timeout

    def __post_init__(self):
        """Validate configuration after initialization."""
        if self.max_per_page <= 0:
            raise ValueError("max_per_page must be positive")
        if self.timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be positive")


@dataclass
class StationConfig:
    """Station monitoring configuration.

    The 'what' of data collection: which stations, what's a flood?

    P.-S. There are five monitoring stations, three are historic and two are contemporary.
    """
    codes: List[str] = field(default_factory=lambda: [
        "F700000109",
        "F700000110",
        "F700000111",
        "F700000102",
        "F700000103",
    ])
    flood_threshold_mm: int = 6000  # Flood alert threshold
    earliest_date: str = "1900-01-01"  # How far back to go


@dataclass
class KaggleConfig:
    """Kaggle dataset publishing configuration.

    The 'destination' config: where to publish, what metadata to attach.

    #TODO: this can be optimized.
    """
    dataset_slug: str = "grimespoint/paris-flood-dataset" # Dataset address on Kaggle
    input_csv: str = "kaggle/working/kaggle_dataset/paris_flood_dataset.csv" # Different from the referenced notebook
    output_dir: Path = field(default_factory=lambda: Path(
        "kaggle/working/kaggle_dataset")) # Real results
    mock_output_dir: Path = field(default_factory=lambda: Path("mock_output")) # Practice result
    output_filename: str = "paris_flood_dataset.csv" # Real results
    mock_output_filename: str = "mock_flood_dataset.csv" # Practice result
    metadata_filename: str = "dataset-metadata.json"

    # Metadata
    title: str = "Paris flood dataset"
    keywords: list = field(default_factory=lambda: [
        "tabular", "weather and climate", "environment", "europe", "time series analysis"
    ])
    geospatial_coverage: str = "Paris, France"
    update_frequency: str = "Weekly"
    license_name: str = "CC0-1.0"

    # Computed fields (set in __post_init__)
    # init=False means these fields are not expected to be passed during initialization
    output_csv_path: Path = field(init=False)
    metadata_path: Path = field(init=False)
    mock_output_csv_path: Path = field(init=False)

    def __post_init__(self):
        """Compute derived paths after initialization."""
        """ Derived attributes: compute once here, use everywhere"""
        self.output_csv_path = self.output_dir / self.output_filename
        self.metadata_path = self.output_dir / self.metadata_filename
        self.mock_output_csv_path = self.mock_output_dir / self.mock_output_filename


# Initialize configs
API_CONFIG = APIConfig()
STATION_CONFIG = StationConfig()
KAGGLE_CONFIG = KaggleConfig()

""" print("Configurations initialized")
print(f"  - Monitoring {len(STATION_CONFIG.codes)} stations")
print(f"  - Flood alert at: {STATION_CONFIG.flood_threshold_mm}mm")
print(f"  - Saving to: {KAGGLE_CONFIG.output_csv_path}") """
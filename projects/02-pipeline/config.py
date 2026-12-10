
"""Configuration profiles for the reusable data pipeline."""

import os
from pathlib import Path


# Project directories
PROJECT_DIR = Path(__file__).resolve().parent
DATA_DIR = PROJECT_DIR / "data"
OUTPUT_DIR = PROJECT_DIR / "output"
CACHE_DIR = PROJECT_DIR / "cache"


# Select the active dataset profile.
# Penguins remains the default for backwards compatibility.
PIPELINE_PROFILE = (
    os.getenv("PIPELINE_PROFILE", "penguins")
    .strip()
    .lower()
)


# Supported dataset profiles.
SUPPORTED_PROFILES = ["penguins", "github"]

if PIPELINE_PROFILE not in SUPPORTED_PROFILES:
    raise ValueError(
        f"Unknown pipeline profile: '{PIPELINE_PROFILE}'. "
        f"Supported profiles: {SUPPORTED_PROFILES}"
    )


# GitHub API configuration
API_URL = "https://api.github.com/orgs/pandas-dev/repos"

API_PARAMS = {
    "per_page": 10,
    "page": 1,
}

API_CACHE_PATH = CACHE_DIR / "github_repos.json"

API_TIMEOUT = 10
API_RETRIES = 3

# Reuse the cached response unless a refresh is requested.
API_REFRESH = (
    os.getenv("API_REFRESH", "false").strip().lower()
    == "true"
)


# --------------------------------------------------
# PROFILE 1: PENGUINS
# --------------------------------------------------

if PIPELINE_PROFILE == "penguins":

    DATA_SOURCE = "csv"

    INPUT_PATH = DATA_DIR / "penguins.csv"
    OUTPUT_PATH = OUTPUT_DIR / "species_summary.csv"

    # Row-level engineered dataset for future machine learning.
    ENGINEERED_OUTPUT_PATH = OUTPUT_DIR / "penguins_engineered.csv"

    REQUIRED_COLUMNS = [
        "species",
        "island",
        "body_mass_g",
        "flipper_length_mm",
    ]

    NUMERIC_COLUMNS = [
        "body_mass_g",
        "flipper_length_mm",
    ]

    TEXT_COLUMNS = [
        "species",
        "island",
    ]

    GROUP_COLUMN = "species"

    MASS_COLUMN = "body_mass_g"
    LENGTH_COLUMN = "flipper_length_mm"

    MASS_CONVERSION_FACTOR = 1000

    MASS_KG_COLUMN = "mass_kg"
    MASS_PER_FLIPPER_COLUMN = "mass_per_flipper"

    COUNT_COLUMN = "count"
    MEAN_MASS_COLUMN = "mean_mass_kg"
    MEAN_RATIO_COLUMN = "mean_ratio"


# --------------------------------------------------
# PROFILE 2: GITHUB REPOSITORIES
# --------------------------------------------------

elif PIPELINE_PROFILE == "github":

    DATA_SOURCE = "api"

    INPUT_PATH = None
    OUTPUT_PATH = OUTPUT_DIR / "github_summary.csv"

    # Session 9 row-level feature export is penguins-specific.
    ENGINEERED_OUTPUT_PATH = None

    REQUIRED_COLUMNS = [
        "name",
        "language",
        "stargazers_count",
        "size",
    ]

    NUMERIC_COLUMNS = [
        "stargazers_count",
        "size",
    ]

    # Preserve the original spelling of repository names.
    # Only standardise the programming language.
    TEXT_COLUMNS = [
        "language",
    ]

    GROUP_COLUMN = "language"

    MASS_COLUMN = "stargazers_count"
    LENGTH_COLUMN = "size"

    # Convert the number of stars into thousands.
    MASS_CONVERSION_FACTOR = 1000

    MASS_KG_COLUMN = "stars_in_thousands"
    MASS_PER_FLIPPER_COLUMN = "stars_per_kb"

    COUNT_COLUMN = "count"
    MEAN_MASS_COLUMN = "mean_stars_in_thousands"
    MEAN_RATIO_COLUMN = "mean_stars_per_kb"


# Shared numeric precision for calculated features.
ROUND_DECIMALS = 2

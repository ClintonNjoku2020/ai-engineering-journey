
"""Run the reusable pipeline using a local CSV or external API."""

import logging

from config import (
    PIPELINE_PROFILE,
    DATA_SOURCE,
    INPUT_PATH,
    OUTPUT_PATH,
    ENGINEERED_OUTPUT_PATH,
    API_URL,
    API_PARAMS,
    API_CACHE_PATH,
    API_REFRESH,
    API_RETRIES,
    API_TIMEOUT,
)

from cleaning import load_data, validate_data, clean_data
from features import (
    add_features,
    engineer_features,
    summarise,
)
from fetch import fetch_dataset


def run_pipeline():
    """Run the complete data processing pipeline."""

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )

    logger = logging.getLogger(__name__)

    logger.info("Starting data pipeline")
    logger.info("Active profile: %s", PIPELINE_PROFILE)
    logger.info("Data source: %s", DATA_SOURCE)

    # Step 1: Acquire data from the configured source.
    if DATA_SOURCE == "csv":

        df = load_data(INPUT_PATH)

    elif DATA_SOURCE == "api":

        df = fetch_dataset(
            url=API_URL,
            cache_path=API_CACHE_PATH,
            params=API_PARAMS,
            refresh=API_REFRESH,
            retries=API_RETRIES,
            timeout=API_TIMEOUT,
        )

    else:
        raise ValueError(
            f"Unsupported data source: {DATA_SOURCE}"
        )

    # Step 2: Validate data.
    df = validate_data(df)

    # Step 3: Clean data.
    cleaned_df = clean_data(df)


    # Step 4: Generate existing profile-based derived features.
    featured_df = add_features(cleaned_df)

    # Step 4A: Engineer additional penguin features for modelling.
    # Keep profile-specific transformations separate so the
    # existing GitHub API workflow remains unchanged.
    if PIPELINE_PROFILE == "penguins":
        featured_df = engineer_features(featured_df)

        # Save row-level observations for future machine learning.
        if ENGINEERED_OUTPUT_PATH is not None:
            ENGINEERED_OUTPUT_PATH.parent.mkdir(
                parents=True,
                exist_ok=True,
            )

            featured_df.to_csv(
                ENGINEERED_OUTPUT_PATH,
                index=False,
            )

            logger.info(
                "Engineered dataset saved to %s",
                ENGINEERED_OUTPUT_PATH,
            )

    # Step 5: Generate summary statistics.
    summary = summarise(featured_df)

    # Step 6: Save output.
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    summary.to_csv(OUTPUT_PATH)

    logger.info("Pipeline completed successfully")
    logger.info("Output saved to %s", OUTPUT_PATH)

    return summary


if __name__ == "__main__":
    run_pipeline()

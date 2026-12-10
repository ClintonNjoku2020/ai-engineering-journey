import logging

import numpy as np
import pandas as pd

from config import (
    GROUP_COLUMN,
    MASS_COLUMN,
    LENGTH_COLUMN,
    MASS_CONVERSION_FACTOR,
    MASS_KG_COLUMN,
    MASS_PER_FLIPPER_COLUMN,
    COUNT_COLUMN,
    MEAN_MASS_COLUMN,
    MEAN_RATIO_COLUMN,
    ROUND_DECIMALS,
)

logger = logging.getLogger(__name__)


def add_features(df: pd.DataFrame) -> pd.DataFrame:
    """Add two derived features using configured measurement columns."""
    required = [MASS_COLUMN, LENGTH_COLUMN]

    missing = [
        column for column in required
        if column not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Missing columns required for features: {missing}"
        )

    if df[required].isna().any().any():
        raise ValueError(
            "Missing measurements found. Clean the data first."
        )

    if (df[LENGTH_COLUMN] == 0).any():
        raise ValueError(
            f"{LENGTH_COLUMN} contains zeros; cannot calculate mass ratio."
        )

    result = df.copy()

    result[MASS_KG_COLUMN] = (
        result[MASS_COLUMN] / MASS_CONVERSION_FACTOR
    ).round(ROUND_DECIMALS)

    # NumPy vectorised division across all measurement rows.
    mass_values = result[MASS_COLUMN].to_numpy(dtype=float)
    length_values = result[LENGTH_COLUMN].to_numpy(dtype=float)

    result[MASS_PER_FLIPPER_COLUMN] = np.round(
    np.divide(mass_values, length_values),
    decimals=ROUND_DECIMALS,
    )

    logger.info("Added 2 derived features")

    return result

def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """Add deterministic features for penguin species classification.

    The function creates derived, binary, one-hot encoded and
    binned features without learning statistical parameters
    from the dataset.

    Args:
        df: Cleaned penguin observations containing the required
            physical measurements and categorical columns.

    Returns:
        A copy of the DataFrame with six additional features.

    Raises:
        ValueError: If required columns are missing, measurements
            are invalid, categories are unsupported, or body mass
            falls outside the configured bin boundaries.
    """
    required_columns = [
        "body_mass_g",
        "flipper_length_mm",
        "bill_length_mm",
        "bill_depth_mm",
        "sex",
        "island",
    ]

    missing_columns = [
        column
        for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing columns required for feature engineering: "
            f"{missing_columns}"
        )

    # Work on a copy to preserve the original DataFrame.
    result = df.copy()
    original_column_count = result.shape[1]

    # Validate physical measurements before calculating features.
    numeric_columns = [
        "body_mass_g",
        "flipper_length_mm",
        "bill_length_mm",
        "bill_depth_mm",
    ]

    for column in numeric_columns:
        try:
            numeric = pd.to_numeric(
                result[column],
                errors="raise",
            )
        except (ValueError, TypeError) as error:
            raise ValueError(
                f"Column '{column}' contains non-numeric values."
            ) from error

        values = numeric.to_numpy(
            dtype=float,
            na_value=np.nan,
        )

        if not np.isfinite(values).all():
            raise ValueError(
                f"Column '{column}' contains missing "
                "or infinite measurements."
            )

        if (values <= 0).any():
            raise ValueError(
                f"Column '{column}' contains non-positive "
                "measurements."
            )

        result[column] = numeric

    # 1. DERIVED FEATURE
    # Bill proportions may distinguish species because different
    # feeding adaptations can produce different bill shapes.
    result["bill_ratio"] = (
        result["bill_length_mm"] /
        result["bill_depth_mm"]
    ).round(ROUND_DECIMALS).astype("float64")

    # 2. BINARY ENCODING
    # Sexual dimorphism may explain variation in physical size
    # within species and help distinguish measurement patterns.
    sex = (
        result["sex"]
        .astype("string")
        .str.strip()
        .str.lower()
    )

    sex_mapping = {
        "male": 1,
        "female": 0,
    }

    invalid_sex = sex.notna() & ~sex.isin(sex_mapping)

    if invalid_sex.any():
        invalid_values = sex[invalid_sex].unique().tolist()

        raise ValueError(
            f"Unsupported sex categories: {invalid_values}"
        )

    # Preserve missing sex information rather than treating it
    # as female or learning an imputation value from all data.
    result["is_male"] = (
        sex.map(sex_mapping).astype("Int64")
    )

    # 3. ONE-HOT ENCODING
    # Island of observation may carry information about habitat
    # preferences and the geographical distribution of species.
    island_categories = [
        "Biscoe",
        "Dream",
        "Torgersen",
    ]

    island = (
        result["island"]
        .astype("string")
        .str.strip()
        .str.title()
    )

    if island.isna().any():
        raise ValueError(
            "Island contains missing values."
        )

    invalid_island = ~island.isin(island_categories)

    if invalid_island.any():
        invalid_values = (
            island[invalid_island].unique().tolist()
        )

        raise ValueError(
            f"Unsupported island categories: {invalid_values}"
        )

    # Use a predefined category schema so that the same feature
    # columns are produced even when a category is absent.
    island_categorical = pd.Series(
        pd.Categorical(
            island,
            categories=island_categories,
        ),
        index=result.index,
        name="island",
    )

    island_encoded = pd.get_dummies(
        island_categorical,
        prefix="island",
        dtype="int64",
    )

    for column in island_encoded.columns:
        result[column] = island_encoded[column]

    # 4. FIXED-BOUNDARY BINNING
    # Broad body mass groups may capture differences in typical
    # species size and simplify non-linear measurement patterns.
    mass_bins = [0, 3500, 4500, 5500, 10000]

    mass_labels = [
        "light",
        "medium",
        "heavy",
        "very heavy",
    ]

    result["mass_band"] = pd.cut(
        result["body_mass_g"],
        bins=mass_bins,
        labels=mass_labels,
        right=True,
        ordered=True,
    )

    if result["mass_band"].isna().any():
        raise ValueError(
            "Body mass falls outside the supported bin boundaries."
        )

    logger.info(
        "Feature engineering added %d columns; "
        "output contains %d rows and %d columns",
        result.shape[1] - original_column_count,
        result.shape[0],
        result.shape[1],
    )

    return result


def summarise(
    df: pd.DataFrame,
    group_column: str | None = None,
) -> pd.DataFrame:
    """Calculate counts and mean measurements for each configured group."""
    if group_column is None:
        group_column = GROUP_COLUMN

    required = [
        group_column,
        MASS_KG_COLUMN,
        MASS_PER_FLIPPER_COLUMN,
    ]

    missing = [
        column for column in required
        if column not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Missing columns required for summary: {missing}"
        )

    summary = df.groupby(group_column).agg(
        **{
            COUNT_COLUMN: (group_column, "size"),
            MEAN_MASS_COLUMN: (MASS_KG_COLUMN, "mean"),
            MEAN_RATIO_COLUMN: (MASS_PER_FLIPPER_COLUMN, "mean"),
        }
    ).round(ROUND_DECIMALS)

    logger.info("Created summary for %d groups", len(summary))

    return summary

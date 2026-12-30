"""Session 11: Prepare a fixed training and test data partition."""

import json
from io import BytesIO

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from train_model import FORBIDDEN_FEATURES

from evaluation_utils import (
    DATA_PATH,
    REPO_ROOT,
    TRAIN_PATH,
    TEST_PATH,
    MANIFEST_PATH,
    ROW_ID,
    TARGET,
    HOLDOUT_RANDOM_STATE,
    TEST_SIZE,
    NUMERICAL_FEATURES,
    ALL_FEATURES,
    REQUIRED_COLUMNS,
    sha256_bytes,
)


def prepare_dataset(df):
    """Validate the source data and retain complete observations."""

    if FORBIDDEN_FEATURES.intersection(ALL_FEATURES):
        raise ValueError("Target leakage detected in predictors.")

    missing_columns = set(REQUIRED_COLUMNS) - set(df.columns)

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {sorted(missing_columns)}"
        )

    # Retain only explicitly approved features and the target.
    selected = df[list(REQUIRED_COLUMNS)].copy()

    # Use the same complete-case cohort for every experiment.
    complete = selected.dropna().copy()

    numeric_columns = list(NUMERICAL_FEATURES) + [TARGET]

    if not np.isfinite(
        complete[numeric_columns].to_numpy(dtype=float)
    ).all():
        raise ValueError("Non-finite numerical values detected.")

    # Preserve the original source row identifier.
    complete.insert(
        0,
        ROW_ID,
        complete.index.to_numpy(),
    )

    return complete


def create_partitions(df):
    """Create a reproducible, non-overlapping holdout partition."""

    training, testing = train_test_split(
        df,
        test_size=TEST_SIZE,
        random_state=HOLDOUT_RANDOM_STATE,
    )

    training_ids = set(training[ROW_ID])
    testing_ids = set(testing[ROW_ID])

    if not training_ids.isdisjoint(testing_ids):
        raise ValueError("Training and test partitions overlap.")

    if training_ids.union(testing_ids) != set(df[ROW_ID]):
        raise ValueError("Partition coverage is incomplete.")

    if len(training) + len(testing) != len(df):
        raise ValueError("Incorrect partition sizes.")

    return training, testing


def write_artifacts(artifacts):
    """Create missing artifacts without overwriting a frozen partition."""

    # Verify every existing artifact before writing anything.
    for path, content in artifacts.items():
        if path.exists() and path.read_bytes() != content:
            raise ValueError(
                f"Existing evaluation artifact differs: {path}. "
                "Do not overwrite the frozen evaluation partition."
            )

    # Only create files that do not already exist.
    for path, content in artifacts.items():
        path.parent.mkdir(parents=True, exist_ok=True)

        if path.exists():
            print(f"Verified existing artifact: {path.name}")
        else:
            path.write_bytes(content)
            print(f"Created artifact: {path.name}")


def main():
    """Prepare evaluation partitions and record their provenance."""

    print("=" * 70)
    print("SESSION 11 - EVALUATION DATA PREPARATION")
    print("=" * 70)

    source_bytes = DATA_PATH.read_bytes()

    df = pd.read_csv(BytesIO(source_bytes))

    complete = prepare_dataset(df)

    training, testing = create_partitions(complete)

    training_bytes = training.to_csv(
        index=False,
        lineterminator="\n",
    ).encode("utf-8")

    testing_bytes = testing.to_csv(
        index=False,
        lineterminator="\n",
    ).encode("utf-8")

    manifest = {
        "source_dataset": DATA_PATH.relative_to(
            REPO_ROOT
        ).as_posix(),
        "source_sha256": sha256_bytes(source_bytes),
        "source_rows": len(df),
        "eligible_rows": len(complete),
        "excluded_rows": len(df) - len(complete),
        "missing_value_policy": "complete_case",
        "required_columns": list(REQUIRED_COLUMNS),
        "row_identifier": ROW_ID,
        "row_identifier_definition": (
            "Zero-based row position in the source CSV"
        ),
        "holdout_random_state": HOLDOUT_RANDOM_STATE,
        "test_size": TEST_SIZE,
        "training_rows": len(training),
        "test_rows": len(testing),
        "training_sha256": sha256_bytes(training_bytes),
        "test_sha256": sha256_bytes(testing_bytes),
    }

    manifest_bytes = (
        json.dumps(
            manifest,
            indent=2,
            sort_keys=True,
        )
        + "\n"
    ).encode("utf-8")

    artifacts = {
        TRAIN_PATH: training_bytes,
        TEST_PATH: testing_bytes,
        MANIFEST_PATH: manifest_bytes,
    }

    write_artifacts(artifacts)

    print("\nPARTITION SUMMARY")
    print(f"Source observations:    {len(df)}")
    print(f"Eligible observations:  {len(complete)}")
    print(f"Excluded observations:  {len(df) - len(complete)}")
    print(f"Training observations:  {len(training)}")
    print(f"Held-out observations:  {len(testing)}")
    print(f"Holdout random state:   {HOLDOUT_RANDOM_STATE}")

    print("\nTraining/test separation: PASS")
    print("Partition coverage:       PASS")

    print(f"\nManifest: {MANIFEST_PATH}")

    print(
        "\nThe test partition is reserved for final evaluation."
    )

    print("Evaluation data preparation completed successfully.")


if __name__ == "__main__":
    main()

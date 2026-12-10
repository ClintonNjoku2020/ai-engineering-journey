
"""Session 9 Task D: Compare numerical feature scaling."""

from pathlib import Path

import numpy as np
import pandas as pd

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import (
    StandardScaler,
    MinMaxScaler,
)


PROJECT_DIR = Path(__file__).resolve().parent

INPUT_PATH = (
    PROJECT_DIR / "output" / "penguins_engineered.csv"
)

FEATURE_COLUMNS = [
    "body_mass_g",
    "flipper_length_mm",
]

TARGET_COLUMN = "species"

TEST_SIZE = 0.20

RANDOM_STATE = 42


def load_experiment_data():
    """Load and validate numerical predictors and target."""

    df = pd.read_csv(INPUT_PATH)

    required_columns = (
        FEATURE_COLUMNS + [TARGET_COLUMN]
    )

    missing_columns = [
        column
        for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    X = df[FEATURE_COLUMNS].copy()
    y = df[TARGET_COLUMN].copy()

    X = X.apply(
        pd.to_numeric,
        errors="raise",
    )

    if X.isna().any().any():
        raise ValueError(
            "Numerical predictors contain missing values."
        )

    if not np.isfinite(
        X.to_numpy(dtype=float)
    ).all():
        raise ValueError(
            "Numerical predictors contain non-finite values."
        )

    if (X.std(ddof=0) == 0).any():
        raise ValueError(
            "Numerical predictors contain constant features."
        )

    if y.isna().any():
        raise ValueError(
            "Target contains missing values."
        )

    return X, y


def calculate_statistics(
    df: pd.DataFrame,
) -> pd.DataFrame:
    """Calculate comparable numerical feature statistics."""

    return pd.DataFrame({
        "mean": df.mean(),
        "std": df.std(ddof=0),
        "minimum": df.min(),
        "maximum": df.max(),
    })


def scale_features(
    X_train: pd.DataFrame,
    X_test: pd.DataFrame,
    scaler,
):
    """Fit on training data and transform both partitions."""

    train_values = scaler.fit_transform(X_train)

    test_values = scaler.transform(X_test)

    scaled_train = pd.DataFrame(
        train_values,
        columns=X_train.columns,
        index=X_train.index,
    )

    scaled_test = pd.DataFrame(
        test_values,
        columns=X_test.columns,
        index=X_test.index,
    )

    return scaled_train, scaled_test


def compare_statistics(
    raw: pd.DataFrame,
    standardised: pd.DataFrame,
    normalised: pd.DataFrame,
) -> pd.DataFrame:
    """Compare raw and scaled feature statistics."""

    return pd.concat(
        {
            "Raw": calculate_statistics(raw),
            "StandardScaler": calculate_statistics(
                standardised
            ),
            "MinMaxScaler": calculate_statistics(
                normalised
            ),
        },
        names=["representation", "feature"],
    )


def run_experiment():
    """Execute and validate the scaling comparison."""

    X, y = load_experiment_data()

    original_X = X.copy(deep=True)

    print("===== TASK D: SCALING COMPARISON =====")

    print("\n===== COMPLETE RAW DATASET STATISTICS =====")

    print(
        calculate_statistics(X)
        .round(6)
        .to_string()
    )

    # Split before fitting statistical transformations.
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE,
        stratify=y,
    )

    original_train = X_train.copy(deep=True)
    original_test = X_test.copy(deep=True)

    print("\n===== DATASET PARTITIONS =====")

    print("Complete predictors:", X.shape)
    print("Training predictors:", X_train.shape)
    print("Test predictors:", X_test.shape)

    print("\n===== TRAINING TARGET DISTRIBUTION =====")

    print(y_train.value_counts().to_string())

    print("\n===== TEST TARGET DISTRIBUTION =====")

    print(y_test.value_counts().to_string())

    # Standardisation centres training values around
    # zero and scales them to unit population variance.
    standard_scaler = StandardScaler()

    standard_train, standard_test = scale_features(
        X_train,
        X_test,
        standard_scaler,
    )

    # Min-max normalisation maps the training features
    # into the interval [0, 1].
    minmax_scaler = MinMaxScaler(
        feature_range=(0, 1),
    )

    minmax_train, minmax_test = scale_features(
        X_train,
        X_test,
        minmax_scaler,
    )

    training_statistics = compare_statistics(
        X_train,
        standard_train,
        minmax_train,
    )

    test_statistics = compare_statistics(
        X_test,
        standard_test,
        minmax_test,
    )

    print("\n===== TRAINING STATISTICS COMPARISON =====")

    print(
        training_statistics
        .round(6)
        .to_string()
    )

    print("\n===== TEST STATISTICS COMPARISON =====")

    print(
        test_statistics
        .round(6)
        .to_string()
    )

    parameters = pd.DataFrame({
        "feature": FEATURE_COLUMNS,
        "training_mean": standard_scaler.mean_,
        "training_std": standard_scaler.scale_,
        "training_min": minmax_scaler.data_min_,
        "training_max": minmax_scaler.data_max_,
    })

    print("\n===== LEARNED SCALER PARAMETERS =====")

    print(
        parameters
        .round(6)
        .to_string(index=False)
    )

    print("\n===== FIRST FIVE TRAINING OBSERVATIONS =====")

    sample_comparison = pd.concat(
        {
            "Raw": X_train.head(),
            "StandardScaler": standard_train.head(),
            "MinMaxScaler": minmax_train.head(),
        },
        axis=1,
    )

    print(
        sample_comparison
        .round(6)
        .to_string()
    )

    print("\n===== SCALING VALIDATION =====")

    # Check 1: Expected dimensions.
    assert X_train.shape == (273, 2)
    assert X_test.shape == (69, 2)

    print("PASS: Expected train-test dimensions.")

    # Check 2: Independent row partitions.
    assert set(X_train.index).isdisjoint(
        X_test.index
    )

    print("PASS: No overlapping row indices.")

    # Check 3: Target excluded from predictors.
    assert TARGET_COLUMN not in X.columns

    print("PASS: Target excluded from predictors.")

    # Check 4: Training-only StandardScaler parameters.
    np.testing.assert_allclose(
        standard_scaler.mean_,
        X_train.mean().to_numpy(),
    )

    np.testing.assert_allclose(
        standard_scaler.scale_,
        X_train.std(ddof=0).to_numpy(),
    )

    print("PASS: StandardScaler uses training statistics.")

    # Check 5: Standardised training means.
    np.testing.assert_allclose(
        standard_train.mean().to_numpy(),
        np.zeros(len(FEATURE_COLUMNS)),
        atol=1e-10,
    )

    print("PASS: Standardised training means equal zero.")

    # Check 6: Standardised training deviations.
    np.testing.assert_allclose(
        standard_train.std(ddof=0).to_numpy(),
        np.ones(len(FEATURE_COLUMNS)),
        atol=1e-10,
    )

    print("PASS: Standardised training deviations equal one.")

    # Check 7: Training-only MinMaxScaler parameters.
    np.testing.assert_allclose(
        minmax_scaler.data_min_,
        X_train.min().to_numpy(),
    )

    np.testing.assert_allclose(
        minmax_scaler.data_max_,
        X_train.max().to_numpy(),
    )

    print("PASS: MinMaxScaler uses training boundaries.")

    # Check 8: Normalised training minimum.
    np.testing.assert_allclose(
        minmax_train.min().to_numpy(),
        np.zeros(len(FEATURE_COLUMNS)),
        atol=1e-10,
    )

    print("PASS: Normalised training minima equal zero.")

    # Check 9: Normalised training maximum.
    np.testing.assert_allclose(
        minmax_train.max().to_numpy(),
        np.ones(len(FEATURE_COLUMNS)),
        atol=1e-10,
    )

    print("PASS: Normalised training maxima equal one.")

    # Check 10: Finite values in every scaled partition.
    scaled_partitions = [
        standard_train,
        standard_test,
        minmax_train,
        minmax_test,
    ]

    for partition in scaled_partitions:
        assert np.isfinite(
            partition.to_numpy()
        ).all()

    print("PASS: All transformed values are finite.")

    # Check 11: Row and column alignment.
    for transformed, original in [
        (standard_train, X_train),
        (standard_test, X_test),
        (minmax_train, X_train),
        (minmax_test, X_test),
    ]:
        assert transformed.shape == original.shape

        assert transformed.index.equals(
            original.index
        )

        assert transformed.columns.equals(
            original.columns
        )

    print("PASS: All row indices and feature names preserved.")

    # Check 12: Inverse StandardScaler transformation.
    np.testing.assert_allclose(
        standard_scaler.inverse_transform(
            standard_train
        ),
        X_train.to_numpy(),
    )

    np.testing.assert_allclose(
        standard_scaler.inverse_transform(
            standard_test
        ),
        X_test.to_numpy(),
    )

    print("PASS: StandardScaler inverse transformation.")

    # Check 13: Inverse MinMaxScaler transformation.
    np.testing.assert_allclose(
        minmax_scaler.inverse_transform(
            minmax_train
        ),
        X_train.to_numpy(),
    )

    np.testing.assert_allclose(
        minmax_scaler.inverse_transform(
            minmax_test
        ),
        X_test.to_numpy(),
    )

    print("PASS: MinMaxScaler inverse transformation.")

    # Check 14: Original data remains unchanged.
    pd.testing.assert_frame_equal(
        X,
        original_X,
    )

    pd.testing.assert_frame_equal(
        X_train,
        original_train,
    )

    pd.testing.assert_frame_equal(
        X_test,
        original_test,
    )

    print("PASS: All original predictor data remains unchanged.")

    # Check 15: Both transformations preserve ordering.
    for original, transformed in [
        (X_train, standard_train),
        (X_train, minmax_train),
        (X_test, standard_test),
        (X_test, minmax_test),
    ]:
        for column in FEATURE_COLUMNS:
            np.testing.assert_array_equal(
                np.argsort(
                    original[column].to_numpy(),
                    kind="stable",
                ),
                np.argsort(
                    transformed[column].to_numpy(),
                    kind="stable",
                ),
            )

    print("PASS: Both scaling methods preserve feature ordering.")

    print("\n===== TEST VALUES OUTSIDE MIN-MAX RANGE =====")

    outside_range = (
        (minmax_test < -1e-10)
        | (minmax_test > 1 + 1e-10)
    ).sum()

    print(outside_range.to_string())

    print(
        "Test values may fall outside [0, 1] "
        "when they exceed the training boundaries."
    )

    print("\n===== EXPERIMENT CONCLUSION =====")

    print(
        "StandardScaler produces approximately zero "
        "training means and unit population deviations."
    )

    print(
        "MinMaxScaler maps training feature values "
        "into the interval [0, 1]."
    )

    print(
        "Both scalers were fitted exclusively on "
        "training observations."
    )

    print(
        "Decision trees generally do not require "
        "feature scaling because increasing linear "
        "transformations preserve feature ordering "
        "and equivalent split partitions."
    )

    print("\nAll 15 scaling experiment checks passed.")

    return {
        "X_train": X_train,
        "X_test": X_test,
        "y_train": y_train,
        "y_test": y_test,
        "standard_train": standard_train,
        "standard_test": standard_test,
        "minmax_train": minmax_train,
        "minmax_test": minmax_test,
        "standard_scaler": standard_scaler,
        "minmax_scaler": minmax_scaler,
        "training_statistics": training_statistics,
        "test_statistics": test_statistics,
    }


if __name__ == "__main__":
    run_experiment()

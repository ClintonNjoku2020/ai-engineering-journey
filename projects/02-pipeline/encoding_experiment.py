
"""Session 9 Task B: Demonstrate incorrect nominal encoding."""

from pathlib import Path

import numpy as np
import pandas as pd


PROJECT_DIR = Path(__file__).resolve().parent

INPUT_PATH = (
    PROJECT_DIR / "output" / "penguins_engineered.csv"
)

ISLAND_CATEGORIES = [
    "Biscoe",
    "Dream",
    "Torgersen",
]

ISLAND_COLUMNS = [
    "island_Biscoe",
    "island_Dream",
    "island_Torgersen",
]

# Deliberately incorrect numerical representation.
INCORRECT_MAPPING = {
    "Biscoe": 0,
    "Dream": 1,
    "Torgersen": 2,
}

# Alternative arbitrary mapping used to demonstrate
# that numerical relationships depend on assigned labels.
ALTERNATIVE_MAPPING = {
    "Biscoe": 1,
    "Dream": 2,
    "Torgersen": 0,
}


def compare_encodings(df: pd.DataFrame) -> pd.DataFrame:
    """Compare incorrect numerical and correct one-hot encoding."""

    if "island" not in df.columns:
        raise ValueError("Missing required column: island")

    island = (
        df["island"]
        .astype("string")
        .str.strip()
        .str.title()
    )

    if island.isna().any():
        raise ValueError("Island contains missing values.")

    if not island.isin(ISLAND_CATEGORIES).all():
        raise ValueError("Unsupported island categories.")

    result = pd.DataFrame(
        {"island": island},
        index=df.index,
    )

    # Incorrect: introduces an artificial order and distance.
    result["island_numeric"] = (
        island.map(INCORRECT_MAPPING).astype("int64")
    )

    result["island_numeric_alternative"] = (
        island.map(ALTERNATIVE_MAPPING).astype("int64")
    )

    # Correct: represent each nominal category independently.
    island_categorical = pd.Series(
        pd.Categorical(
            island,
            categories=ISLAND_CATEGORIES,
        ),
        index=df.index,
    )

    one_hot = pd.get_dummies(
        island_categorical,
        prefix="island",
        dtype="int64",
    )

    return pd.concat(
        [result, one_hot],
        axis=1,
    )


def calculate_distance_matrix(
    values: np.ndarray,
    labels: list,
) -> pd.DataFrame:
    """Calculate pairwise Euclidean distances."""

    values = np.asarray(
        values,
        dtype=float,
    )

    if values.ndim == 1:
        values = values.reshape(-1, 1)

    differences = (
        values[:, np.newaxis, :]
        - values[np.newaxis, :, :]
    )

    distances = np.linalg.norm(
        differences,
        axis=2,
    )

    return pd.DataFrame(
        distances,
        index=labels,
        columns=labels,
    )


def run_experiment():
    """Execute and display the encoding comparison."""

    df = pd.read_csv(INPUT_PATH)

    print("===== TASK B: THE ENCODING MISTAKE =====")

    print("\n===== ORIGINAL DATASET SHAPE =====")
    print(df.shape)

    print("\n===== ORIGINAL ISLAND DISTRIBUTION =====")
    print(df["island"].value_counts().to_string())

    comparison = compare_encodings(df)

    print("\n===== FIRST TEN ENCODED OBSERVATIONS =====")
    print(
        comparison.head(10).to_string(index=False)
    )

    # Select one representative row for each island.
    representatives = (
        comparison
        .drop_duplicates(subset=["island"])
        .set_index("island")
        .loc[ISLAND_CATEGORIES]
    )

    print("\n===== SIDE-BY-SIDE ENCODING COMPARISON =====")
    print(representatives.to_string())

    # Distances introduced by the original numeric mapping.
    numeric_distances = calculate_distance_matrix(
        representatives["island_numeric"].to_numpy(),
        ISLAND_CATEGORIES,
    )

    # Distances introduced by the alternative numeric mapping.
    alternative_distances = calculate_distance_matrix(
        representatives[
            "island_numeric_alternative"
        ].to_numpy(),
        ISLAND_CATEGORIES,
    )

    # Distances using full one-hot encoding.
    one_hot_distances = calculate_distance_matrix(
        representatives[ISLAND_COLUMNS].to_numpy(),
        ISLAND_CATEGORIES,
    )

    print("\n===== INCORRECT NUMERICAL DISTANCES =====")
    print(numeric_distances.round(4).to_string())

    print("\n===== ALTERNATIVE NUMERICAL DISTANCES =====")
    print(alternative_distances.round(4).to_string())

    print("\n===== CORRECT ONE-HOT DISTANCES =====")
    print(one_hot_distances.round(4).to_string())

    print("\n===== EXPERIMENT VALIDATION =====")

    assert len(comparison) == len(df)
    print("PASS: All observations preserved.")

    assert comparison.shape == (342, 6)
    print("PASS: Expected comparison dimensions.")

    assert comparison.isna().sum().sum() == 0
    print("PASS: No missing encoded values.")

    assert (
        comparison[ISLAND_COLUMNS].sum(axis=1) == 1
    ).all()
    print("PASS: Exactly one active island indicator.")

    np.testing.assert_array_equal(
        comparison[ISLAND_COLUMNS].to_numpy(),
        df[ISLAND_COLUMNS].to_numpy(),
    )
    print("PASS: One-hot encoding matches Task A.")

    assert numeric_distances.loc[
        "Biscoe", "Dream"
    ] == 1.0

    assert numeric_distances.loc[
        "Biscoe", "Torgersen"
    ] == 2.0
    print("PASS: Artificial numerical distances demonstrated.")

    assert not np.array_equal(
        numeric_distances.to_numpy(),
        alternative_distances.to_numpy(),
    )
    print("PASS: Arbitrary remapping changes distances.")

    off_diagonal = ~np.eye(
        len(ISLAND_CATEGORIES),
        dtype=bool,
    )

    np.testing.assert_allclose(
        one_hot_distances.to_numpy()[off_diagonal],
        np.sqrt(2),
    )
    print("PASS: All distinct one-hot categories are equidistant.")

    print("\n===== EXPERIMENT CONCLUSION =====")

    print(
        "Numerical encoding imposes an artificial ordering "
        "and unequal distances on nominal categories."
    )

    print(
        "Changing the arbitrary numerical mapping changes "
        "these relationships without changing the original data."
    )

    print(
        "Full one-hot encoding avoids imposing this "
        "artificial ordering and unequal category distances."
    )

    print("\nAll encoding experiment checks passed.")

    return comparison


if __name__ == "__main__":
    run_experiment()

"""Session 11 Task A: Investigate train-test split instability."""

from pathlib import Path

import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split

from train_model import (
    FEATURES,
    TARGET,
    TEST_SIZE,
    RANDOM_STATE,
    load_dataset,
    split_data,
)


RANDOM_STATES = (0, 1, RANDOM_STATE, 7, 2024)

OUTPUT_PATH = (
    Path(__file__).resolve().parent
    / "output"
    / "split_instability.csv"
)


def evaluate_splits(df):
    """Evaluate the original regression model across five splits."""

    # Reuse Session 10 validation and its original split.
    original_split = split_data(df)

    X = df[list(FEATURES)]
    y = df[TARGET]

    results = []

    for state in RANDOM_STATES:

        if state == RANDOM_STATE:
            X_train, X_test, y_train, y_test = original_split
        else:
            X_train, X_test, y_train, y_test = train_test_split(
                X,
                y,
                test_size=TEST_SIZE,
                random_state=state,
            )

        # Ensure that training and test observations do not overlap.
        if not set(X_train.index).isdisjoint(X_test.index):
            raise ValueError(
                f"Training and test sets overlap for random state {state}."
            )

        # Ensure all observations are accounted for.
        if len(X_train) + len(X_test) != len(df):
            raise ValueError(
                f"Incorrect partition size for random state {state}."
            )

        # Fit a fresh model for each random split.
        model = LinearRegression()
        model.fit(X_train, y_train)

        predictions = model.predict(X_test)

        results.append(
            {
                "random_state": state,
                "training_rows": len(X_train),
                "testing_rows": len(X_test),
                "train_r2": model.score(X_train, y_train),
                "test_r2": r2_score(y_test, predictions),
                "test_mae_g": mean_absolute_error(y_test, predictions),
            }
        )

    return pd.DataFrame(results)


def report_results(results):
    """Report split instability and the original Session 10 score."""

    scores = results["test_r2"]

    lowest = scores.min()
    highest = scores.max()
    spread = highest - lowest
    mean = scores.mean()
    median = scores.median()
    standard_deviation = scores.std(ddof=0)

    original_score = results.loc[
        results["random_state"] == RANDOM_STATE,
        "test_r2",
    ].iloc[0]

    print("\nSPLIT INSTABILITY RESULTS")
    print("-" * 82)

    print(
        f"{'Random state':>12}"
        f"{'Train rows':>12}"
        f"{'Test rows':>12}"
        f"{'Train R2':>12}"
        f"{'Test R2':>12}"
        f"{'MAE (g)':>12}"
    )

    print("-" * 82)

    for row in results.itertuples(index=False):
        print(
            f"{row.random_state:>12}"
            f"{row.training_rows:>12}"
            f"{row.testing_rows:>12}"
            f"{row.train_r2:>12.4f}"
            f"{row.test_r2:>12.4f}"
            f"{row.test_mae_g:>12.2f}"
        )

    print("-" * 82)

    print("\nSUMMARY STATISTICS")
    print(f"Lowest test R2:          {lowest:.4f}")
    print(f"Highest test R2:         {highest:.4f}")
    print(f"R2 spread:               {spread:.4f}")
    print(f"Mean test R2:            {mean:.4f}")
    print(f"Median test R2:          {median:.4f}")
    print(f"Standard deviation:      {standard_deviation:.4f}")

    print("\nSESSION 10 COMPARISON")
    print(f"Original random state:   {RANDOM_STATE}")
    print(f"Original test R2:        {original_score:.4f}")
    print(f"Difference from mean:    {original_score - mean:+.4f}")
    print(f"Difference from median:  {original_score - median:+.4f}")

    print(
        "Number of higher scores:",
        int((scores > original_score).sum()),
    )

    print(
        "Number of lower scores: ",
        int((scores < original_score).sum()),
    )

    print(
        "\nNote: These retrospective experiments demonstrate split "
        "instability and must not be used to select the final test split."
    )


def main():
    """Run the split instability experiment and save its results."""

    print("=" * 82)
    print("SESSION 11 - TASK A: TRAIN-TEST SPLIT INSTABILITY")
    print("=" * 82)

    df = load_dataset()

    print(f"\nDataset shape: {df.shape}")
    print(f"Target: {TARGET}")
    print(f"Features: {list(FEATURES)}")
    print(f"Test proportion: {TEST_SIZE}")
    print(f"Random states: {list(RANDOM_STATES)}")

    results = evaluate_splits(df)

    report_results(results)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    results.to_csv(
        OUTPUT_PATH,
        index=False,
        float_format="%.10f",
    )

    print(f"\nResults saved to: {OUTPUT_PATH}")
    print("\nSession 11 Task A completed successfully.")


if __name__ == "__main__":
    main()

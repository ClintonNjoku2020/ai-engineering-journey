"""Supplementary analysis of bill measurement contributions."""

import pandas as pd

from evaluation_utils import (
    BASE_FEATURES,
    NUMERICAL_FEATURES,
    TARGET,
    OUTPUT_DIR,
    load_training_data,
    evaluate_cv,
)


REDUCED_FEATURES = tuple(
    feature
    for feature in BASE_FEATURES
    if feature not in (
        "bill_length_mm",
        "bill_depth_mm",
    )
)


def main():
    """Investigate bill measurements using training data only."""

    print("=" * 75)
    print("SESSION 11 - TASK D: BILL MEASUREMENT DIAGNOSTICS")
    print("=" * 75)

    df = load_training_data()

    print(f"\nTraining observations: {len(df)}")

    print(f"Full model predictors: {list(BASE_FEATURES)}")
    print(f"Reduced predictors: {list(REDUCED_FEATURES)}")

    # Use the verified M4 benchmark from Task B.
    full = pd.read_csv(
        OUTPUT_DIR / "cross_validation_scores.csv"
    )

    reduced = evaluate_cv(
        df,
        features=REDUCED_FEATURES,
    )

    structural_columns = [
        "fold",
        "training_rows",
        "validation_rows",
    ]

    pd.testing.assert_frame_equal(
        full[structural_columns],
        reduced[structural_columns],
    )

    print("\nFold structure consistency: PASS")

    comparison = full[
        ["fold", "encoded_columns", "validation_r2",
         "validation_mae_g"]
    ].merge(
        reduced[
            ["fold", "encoded_columns", "validation_r2",
             "validation_mae_g"]
        ],
        on="fold",
        suffixes=("_with_bill", "_without_bill"),
        validate="one_to_one",
    )

    comparison["delta_r2_without_bill"] = (
        comparison["validation_r2_without_bill"]
        - comparison["validation_r2_with_bill"]
    )

    comparison["delta_mae_without_bill_g"] = (
        comparison["validation_mae_g_without_bill"]
        - comparison["validation_mae_g_with_bill"]
    )

    print("\nFOLD-LEVEL COMPARISON")

    print(comparison.round(4).to_string(index=False))

    print("\nSUMMARY")

    for name, scores in (
        ("M4 with bill measurements", full),
        ("Reduced M4 without bill measurements", reduced),
    ):

        print(f"\n{name}")

        print(
            f"Mean R2: {scores['validation_r2'].mean():.4f}"
        )

        print(
            f"R2 SD: {scores['validation_r2'].std(ddof=0):.4f}"
        )

        print(
            f"Mean MAE: "
            f"{scores['validation_mae_g'].mean():.2f} g"
        )

        print(
            f"MAE SD: "
            f"{scores['validation_mae_g'].std(ddof=0):.2f} g"
        )

    print("\nEFFECT OF REMOVING BILL MEASUREMENTS")

    print(
        f"Mean R2 difference: "
        f"{comparison['delta_r2_without_bill'].mean():+.4f}"
    )

    print(
        f"Mean MAE difference: "
        f"{comparison['delta_mae_without_bill_g'].mean():+.2f} g"
    )

    correlations = df[
        list(NUMERICAL_FEATURES) + [TARGET]
    ].corr(method="pearson")

    print("\nTRAINING-ONLY NUMERICAL CORRELATIONS")
    print(correlations.round(4).to_string())

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    comparison.to_csv(
        OUTPUT_DIR / "bill_measurement_comparison.csv",
        index=False,
        float_format="%.10f",
    )

    correlations.to_csv(
        OUTPUT_DIR / "bill_measurement_correlations.csv",
        float_format="%.10f",
    )

    print("\nSupplementary diagnostic artifacts saved.")

    print("Held-out test set: NOT ACCESSED")


if __name__ == "__main__":
    main()

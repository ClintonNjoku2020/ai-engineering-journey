"""Session 11 Task D: Feature ablation and redundancy analysis."""

import numpy as np
import pandas as pd

from evaluation_utils import (
    NUMERICAL_FEATURES,
    BASE_FEATURES,
    ALL_FEATURES,
    OUTPUT_DIR,
    CV_FOLDS,
    CV_RANDOM_STATE,
    load_training_data,
    evaluate_cv,
)


FEATURE_SETS = (
    (
        "M1",
        "Flipper only",
        ("flipper_length_mm",),
    ),
    (
        "M2",
        "+ Bill measurements",
        NUMERICAL_FEATURES,
    ),
    (
        "M3",
        "+ Species",
        NUMERICAL_FEATURES + ("species",),
    ),
    (
        "M4",
        "+ Sex",
        BASE_FEATURES,
    ),
    (
        "M5",
        "+ Island",
        ALL_FEATURES,
    ),
)


SUMMARY_PATH = OUTPUT_DIR / "feature_ablation.csv"

FOLD_SCORES_PATH = (
    OUTPUT_DIR / "feature_ablation_fold_scores.csv"
)

CROSSTAB_PATH = (
    OUTPUT_DIR / "island_species_crosstab.csv"
)

TASK_B_PATH = (
    OUTPUT_DIR / "cross_validation_scores.csv"
)


def evaluate_ablation(df):
    """Compare cumulative feature groups on identical CV folds."""

    summary_records = []
    fold_records = []

    previous_r2 = None
    previous_mae = None

    for model_id, label, features in FEATURE_SETS:

        print(f"\nEvaluating {model_id}: {label}")
        print(f"Predictors: {list(features)}")

        scores = evaluate_cv(
            df,
            features=features,
        )

        if len(scores) != CV_FOLDS:
            raise ValueError(
                f"Unexpected fold count for {model_id}."
            )

        if scores["encoded_columns"].nunique() != 1:
            raise ValueError(
                f"Encoded column counts vary across {model_id} folds."
            )

        encoded_columns = int(
            scores["encoded_columns"].iloc[0]
        )

        mean_r2 = float(
            scores["validation_r2"].mean()
        )

        std_r2 = float(
            scores["validation_r2"].std(ddof=0)
        )

        mean_mae = float(
            scores["validation_mae_g"].mean()
        )

        std_mae = float(
            scores["validation_mae_g"].std(ddof=0)
        )

        delta_r2 = (
            np.nan
            if previous_r2 is None
            else mean_r2 - previous_r2
        )

        delta_mae = (
            np.nan
            if previous_mae is None
            else mean_mae - previous_mae
        )

        summary_records.append(
            {
                "model_id": model_id,
                "feature_set": label,
                "predictors": "|".join(features),
                "raw_columns": len(features),
                "encoded_columns": encoded_columns,
                "mean_r2": mean_r2,
                "std_r2": std_r2,
                "mean_mae_g": mean_mae,
                "std_mae_g": std_mae,
                "delta_r2": delta_r2,
                "delta_mae_g": delta_mae,
            }
        )

        details = scores.copy()

        details.insert(
            0,
            "model_id",
            model_id,
        )

        details.insert(
            1,
            "feature_set",
            label,
        )

        fold_records.append(details)

        previous_r2 = mean_r2
        previous_mae = mean_mae

    summary = pd.DataFrame(summary_records)

    fold_scores = pd.concat(
        fold_records,
        ignore_index=True,
    )

    return summary, fold_scores


def verify_task_b_consistency(fold_scores):
    """Verify that Model M4 reproduces the Task B benchmark."""

    reference = pd.read_csv(TASK_B_PATH)

    m4 = fold_scores.loc[
        fold_scores["model_id"] == "M4"
    ].reset_index(drop=True)

    structural_columns = [
        "fold",
        "training_rows",
        "validation_rows",
        "encoded_columns",
    ]

    metric_columns = [
        "validation_r2",
        "validation_mae_g",
    ]

    np.testing.assert_array_equal(
        m4[structural_columns].to_numpy(),
        reference[structural_columns].to_numpy(),
    )

    np.testing.assert_allclose(
        m4[metric_columns].to_numpy(),
        reference[metric_columns].to_numpy(),
        rtol=0,
        atol=1e-8,
    )

    print("\nModel M4 consistency with Task B: PASS")


def analyse_island_species_redundancy(df):
    """Investigate island-species associations using training data."""

    counts = pd.crosstab(
        df["island"],
        df["species"],
    )

    if counts.to_numpy().sum() != len(df):
        raise ValueError(
            "Island-species cross-tabulation coverage mismatch."
        )

    return counts


def report_ablation_results(summary):
    """Display model performance and incremental feature effects."""

    display_columns = [
        "model_id",
        "feature_set",
        "raw_columns",
        "encoded_columns",
        "mean_r2",
        "std_r2",
        "mean_mae_g",
        "std_mae_g",
    ]

    print("\nFEATURE ABLATION RESULTS")
    print("-" * 95)

    print(
        summary[display_columns].to_string(
            index=False,
            formatters={
                "mean_r2": "{:.4f}".format,
                "std_r2": "{:.4f}".format,
                "mean_mae_g": "{:.2f}".format,
                "std_mae_g": "{:.2f}".format,
            },
        )
    )

    print("-" * 95)

    print("\nINCREMENTAL FEATURE CONTRIBUTIONS")

    print(
        summary[
            [
                "model_id",
                "feature_set",
                "delta_r2",
                "delta_mae_g",
            ]
        ].to_string(
            index=False,
            na_rep="N/A",
            formatters={
                "delta_r2": "{:+.4f}".format,
                "delta_mae_g": "{:+.2f}".format,
            },
        )
    )

    print("\nInterpretation of incremental changes:")
    print("Positive delta R2 indicates improvement.")
    print("Negative delta MAE indicates improvement.")

    best_r2 = summary.loc[
        summary["mean_r2"].idxmax()
    ]

    best_mae = summary.loc[
        summary["mean_mae_g"].idxmin()
    ]

    print("\nHIGHEST MEAN VALIDATION R2")

    print(
        f"{best_r2['model_id']}: "
        f"{best_r2['mean_r2']:.4f}"
    )

    print("\nLOWEST MEAN VALIDATION MAE")

    print(
        f"{best_mae['model_id']}: "
        f"{best_mae['mean_mae_g']:.2f} g"
    )


def main():
    """Run training-only feature ablation experiments."""

    print("=" * 95)
    print("SESSION 11 - TASK D: FEATURE ABLATION")
    print("=" * 95)

    df = load_training_data()

    print(f"\nTraining observations: {len(df)}")
    print(f"Cross-validation folds: {CV_FOLDS}")
    print(f"CV random state: {CV_RANDOM_STATE}")

    summary, fold_scores = evaluate_ablation(df)

    report_ablation_results(summary)

    verify_task_b_consistency(fold_scores)

    counts = analyse_island_species_redundancy(df)

    print("\nISLAND-SPECIES CROSS-TABULATION")
    print(counts.to_string())

    print("\nCross-tabulation coverage: PASS")

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    summary.to_csv(
        SUMMARY_PATH,
        index=False,
        float_format="%.10f",
    )

    fold_scores.to_csv(
        FOLD_SCORES_PATH,
        index=False,
        float_format="%.10f",
    )

    counts.to_csv(
        CROSSTAB_PATH,
        index=True,
    )

    print("\nEXPERIMENTAL ARTIFACTS")
    print(SUMMARY_PATH.name)
    print(FOLD_SCORES_PATH.name)
    print(CROSSTAB_PATH.name)

    print("\nHeld-out test set: NOT ACCESSED")

    print("\nSession 11 Task D completed successfully.")


if __name__ == "__main__":
    main()

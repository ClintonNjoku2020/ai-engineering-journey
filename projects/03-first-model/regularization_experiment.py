"""Session 11 Task E: Ridge regularisation experiments."""

import numpy as np
import pandas as pd

from sklearn.linear_model import LinearRegression, Ridge

from evaluation_utils import (
    BASE_FEATURES,
    CV_FOLDS,
    CV_RANDOM_STATE,
    OUTPUT_DIR,
    load_training_data,
    evaluate_cv,
)


ALPHAS = (0.1, 1.0, 10.0, 100.0)

SUMMARY_PATH = OUTPUT_DIR / "ridge_comparison.csv"

FOLD_SCORES_PATH = OUTPUT_DIR / "ridge_fold_scores.csv"

TASK_B_PATH = OUTPUT_DIR / "cross_validation_scores.csv"


def make_configurations():
    """Construct regression configurations for comparison."""

    configurations = [
        ("OLS", LinearRegression(), None, False),
        ("OLS-S", LinearRegression(), None, True),
    ]

    for index, alpha in enumerate(ALPHAS, start=1):
        configurations.append(
            (
                f"R{index}",
                Ridge(alpha=alpha),
                alpha,
                True,
            )
        )

    return configurations


def verify_reference(scores):
    """Confirm that the OLS baseline reproduces Task B."""

    reference = pd.read_csv(TASK_B_PATH)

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
        scores[structural_columns].to_numpy(),
        reference[structural_columns].to_numpy(),
    )

    np.testing.assert_allclose(
        scores[metric_columns].to_numpy(),
        reference[metric_columns].to_numpy(),
        rtol=0,
        atol=1e-8,
    )

    print("OLS consistency with Task B: PASS")


def evaluate_regularization(df):
    """Compare OLS and Ridge using identical training folds."""

    summary_records = []
    fold_records = []

    baseline_r2 = None
    baseline_mae = None
    reference_structure = None

    structural_columns = [
        "fold",
        "training_rows",
        "validation_rows",
        "encoded_columns",
    ]

    for model_id, estimator, alpha, scale in make_configurations():

        algorithm = type(estimator).__name__

        print(f"\nEvaluating {model_id}: {algorithm}")
        print(f"Alpha: {alpha}")
        print(f"Scaling: {scale}")

        scores = evaluate_cv(
            df,
            features=BASE_FEATURES,
            estimator=estimator,
            scale_features=scale,
        )

        if len(scores) != CV_FOLDS:
            raise ValueError(
                f"Unexpected fold count for {model_id}."
            )

        if scores["encoded_columns"].nunique() != 1:
            raise ValueError(
                f"Encoded column counts vary for {model_id}."
            )

        structure = scores[structural_columns].to_numpy()

        if reference_structure is None:
            reference_structure = structure.copy()
        else:
            np.testing.assert_array_equal(
                structure,
                reference_structure,
            )

        mean_r2 = float(scores["validation_r2"].mean())
        std_r2 = float(scores["validation_r2"].std(ddof=0))

        mean_mae = float(scores["validation_mae_g"].mean())
        std_mae = float(scores["validation_mae_g"].std(ddof=0))

        if model_id == "OLS":
            verify_reference(scores)

            baseline_r2 = mean_r2
            baseline_mae = mean_mae

        summary_records.append(
            {
                "model_id": model_id,
                "algorithm": algorithm,
                "alpha": alpha,
                "scaled": scale,
                "raw_columns": len(BASE_FEATURES),
                "encoded_columns": int(
                    scores["encoded_columns"].iloc[0]
                ),
                "mean_r2": mean_r2,
                "std_r2": std_r2,
                "mean_mae_g": mean_mae,
                "std_mae_g": std_mae,
                "delta_r2_vs_ols": mean_r2 - baseline_r2,
                "delta_mae_vs_ols_g": mean_mae - baseline_mae,
            }
        )

        details = scores.copy()

        details.insert(0, "model_id", model_id)
        details.insert(1, "algorithm", algorithm)
        details.insert(2, "alpha", alpha)
        details.insert(3, "scaled", scale)

        fold_records.append(details)

    summary = pd.DataFrame(summary_records)

    fold_scores = pd.concat(
        fold_records,
        ignore_index=True,
    )

    return summary, fold_scores


def report_results(summary):
    """Display regularisation performance comparisons."""

    display_columns = [
        "model_id",
        "algorithm",
        "alpha",
        "scaled",
        "encoded_columns",
        "mean_r2",
        "std_r2",
        "mean_mae_g",
        "std_mae_g",
    ]

    print("\nREGULARISATION COMPARISON")
    print("-" * 100)

    print(
        summary[display_columns].to_string(
            index=False,
            na_rep="N/A",
            formatters={
                "mean_r2": "{:.4f}".format,
                "std_r2": "{:.4f}".format,
                "mean_mae_g": "{:.2f}".format,
                "std_mae_g": "{:.2f}".format,
            },
        )
    )

    print("-" * 100)

    print("\nCHANGES RELATIVE TO ORIGINAL OLS")

    print(
        summary[
            [
                "model_id",
                "delta_r2_vs_ols",
                "delta_mae_vs_ols_g",
            ]
        ].to_string(
            index=False,
            formatters={
                "delta_r2_vs_ols": "{:+.4f}".format,
                "delta_mae_vs_ols_g": "{:+.2f}".format,
            },
        )
    )

    ridge_results = summary.loc[
        summary["algorithm"] == "Ridge"
    ]

    best_ridge = ridge_results.sort_values(
        ["mean_mae_g", "mean_r2"],
        ascending=[True, False],
    ).iloc[0]

    print("\nBEST RIDGE CONFIGURATION BY MEAN MAE")

    print(f"Model: {best_ridge['model_id']}")
    print(f"Alpha: {best_ridge['alpha']}")
    print(f"Mean R2: {best_ridge['mean_r2']:.4f}")
    print(f"Mean MAE: {best_ridge['mean_mae_g']:.2f} g")

    print("\nFinal model selection remains pending review.")


def main():
    """Run training-only regularisation experiments."""

    print("=" * 100)
    print("SESSION 11 - TASK E: RIDGE REGULARISATION")
    print("=" * 100)

    df = load_training_data()

    print(f"\nTraining observations: {len(df)}")
    print(f"Selected predictors: {list(BASE_FEATURES)}")
    print(f"Cross-validation folds: {CV_FOLDS}")
    print(f"CV random state: {CV_RANDOM_STATE}")
    print(f"Ridge alpha values: {list(ALPHAS)}")

    summary, fold_scores = evaluate_regularization(df)

    report_results(summary)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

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

    print("\nEXPERIMENTAL ARTIFACTS")
    print(SUMMARY_PATH.name)
    print(FOLD_SCORES_PATH.name)

    print("\nFold structure consistency: PASS")
    print("Held-out test set: NOT ACCESSED")

    print("\nTask E regularisation experiment completed.")


if __name__ == "__main__":
    main()

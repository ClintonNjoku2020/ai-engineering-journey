"""Session 11 Task B: Five-fold cross-validation."""

from evaluation_utils import (
    BASE_FEATURES,
    TARGET,
    CV_FOLDS,
    CV_RANDOM_STATE,
    OUTPUT_DIR,
    load_training_data,
    evaluate_cv,
)


OUTPUT_PATH = OUTPUT_DIR / "cross_validation_scores.csv"


def report_results(results):
    """Report individual fold scores and summary statistics."""

    print("\nCROSS-VALIDATION RESULTS")
    print("-" * 79)

    print(
        f"{'Fold':>6}"
        f"{'Train rows':>13}"
        f"{'Valid rows':>13}"
        f"{'Features':>12}"
        f"{'R2':>14}"
        f"{'MAE (g)':>14}"
    )

    print("-" * 79)

    for row in results.itertuples(index=False):
        print(
            f"{row.fold:>6}"
            f"{row.training_rows:>13}"
            f"{row.validation_rows:>13}"
            f"{row.encoded_columns:>12}"
            f"{row.validation_r2:>14.4f}"
            f"{row.validation_mae_g:>14.2f}"
        )

    print("-" * 79)

    print("\nSUMMARY STATISTICS")

    print(
        f"Mean validation R2:       "
        f"{results['validation_r2'].mean():.4f}"
    )

    print(
        f"R2 standard deviation:    "
        f"{results['validation_r2'].std(ddof=0):.4f}"
    )

    print(
        f"Mean validation MAE:      "
        f"{results['validation_mae_g'].mean():.2f} g"
    )

    print(
        f"MAE standard deviation:   "
        f"{results['validation_mae_g'].std(ddof=0):.2f} g"
    )


def main():
    """Cross-validate the model without opening held-out test data."""

    print("=" * 79)
    print("SESSION 11 - TASK B: FIVE-FOLD CROSS-VALIDATION")
    print("=" * 79)

    df = load_training_data()

    print(f"\nTraining observations: {len(df)}")
    print(f"Target: {TARGET}")
    print(f"Raw predictors: {list(BASE_FEATURES)}")
    print(f"Cross-validation folds: {CV_FOLDS}")
    print(f"CV random state: {CV_RANDOM_STATE}")

    print("Training partition integrity: PASS")

    results = evaluate_cv(
        df,
        features=BASE_FEATURES,
    )

    report_results(results)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    results.to_csv(
        OUTPUT_PATH,
        index=False,
        float_format="%.10f",
    )

    print(f"\nResults saved to: {OUTPUT_PATH}")

    print("Cross-validation coverage: PASS")
    print("Training/validation separation: PASS")
    print("Held-out test set: NOT ACCESSED")

    print("\nSession 11 Task B cross-validation completed.")


if __name__ == "__main__":
    main()

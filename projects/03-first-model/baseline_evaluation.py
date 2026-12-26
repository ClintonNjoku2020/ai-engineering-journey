"""Session 10: Compare linear regression against a mean baseline."""

import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score

from train_model import load_dataset, split_data


def training_mean_predictions(y_train, n_samples):
    """Predict the training target mean for every observation."""

    training_mean = float(y_train.mean())

    return np.full(
        n_samples,
        training_mean,
        dtype=float,
    )


def main():
    """Evaluate the baseline and regression on identical test data."""

    print("=" * 60)
    print("SESSION 10 - TASK B: BASELINE EVALUATION")
    print("=" * 60)

    df = load_dataset()

    # Reuse the exact feature selection and split from Task A.
    X_train, X_test, y_train, y_test = split_data(df)

    model = LinearRegression()
    model.fit(X_train, y_train)

    model_predictions = model.predict(X_test)

    # The baseline uses only the training target mean.
    baseline_predictions = training_mean_predictions(
        y_train,
        len(y_test),
    )

    model_mae = mean_absolute_error(
        y_test,
        model_predictions,
    )
    model_r2 = r2_score(y_test, model_predictions)

    baseline_mae = mean_absolute_error(
        y_test,
        baseline_predictions,
    )
    baseline_r2 = r2_score(y_test, baseline_predictions)

    print("\nEVALUATION DATA")
    print(f"Training examples: {len(X_train)}")
    print(f"Testing examples:  {len(X_test)}")
    print(f"Training mean:     {y_train.mean():.2f} grams")

    print("\nPERFORMANCE COMPARISON")
    print("-" * 60)
    print(f"{'Model':<26}{'MAE (g)':>16}{'R2':>16}")
    print("-" * 60)

    print(
        f"{'Training mean baseline':<26}"
        f"{baseline_mae:>16.2f}"
        f"{baseline_r2:>16.4f}"
    )

    print(
        f"{'Linear regression':<26}"
        f"{model_mae:>16.2f}"
        f"{model_r2:>16.4f}"
    )

    print("-" * 60)

    mae_improvement = baseline_mae - model_mae
    r2_improvement = model_r2 - baseline_r2

    print("\nPERFORMANCE IMPROVEMENT")
    print(f"Absolute MAE improvement: {mae_improvement:.2f} grams")

    if baseline_mae > 0:
        percentage_improvement = (
            mae_improvement / baseline_mae
        ) * 100

        print(
            f"Relative MAE improvement: {percentage_improvement:.2f}%"
        )

    print(f"R2 improvement: {r2_improvement:.4f}")

    print("\nCONCLUSION")

    if model_mae < baseline_mae and model_r2 > baseline_r2:
        print("The linear regression model beats the baseline on both metrics.")
    elif model_mae >= baseline_mae and model_r2 <= baseline_r2:
        print("The linear regression model does not beat the baseline on either metric.")
    else:
        print("The comparison is mixed; the metrics require further investigation.")

    print("\nTask B execution completed successfully.")


if __name__ == "__main__":
    main()
"""Session 11 Task C: Reusable regression residual diagnostics."""

import matplotlib

# Use a non-interactive backend for reproducible WSL execution.
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.model_selection import cross_val_predict

from evaluation_utils import (
    ALL_FEATURES,
    BASE_FEATURES,
    OUTPUT_DIR,
    ROW_ID,
    TARGET,
    load_training_data,
    make_cv,
    make_model_pipeline,
)


def build_residual_frame(df, predictions):
    """Combine original observations with prediction errors."""

    predictions = np.asarray(predictions, dtype=float)

    if len(df) == 0:
        raise ValueError("No observations available for diagnostics.")

    if predictions.shape != (len(df),):
        raise ValueError("Prediction count or shape mismatch.")

    if not np.isfinite(predictions).all():
        raise ValueError("Non-finite predictions detected.")

    actual = df[TARGET].to_numpy(dtype=float)

    if not np.isfinite(actual).all():
        raise ValueError("Non-finite actual values detected.")

    residuals = df[
        [ROW_ID] + list(ALL_FEATURES)
    ].copy()

    residuals["actual_mass_g"] = actual
    residuals["predicted_mass_g"] = predictions

    residuals["residual_g"] = actual - predictions

    residuals["absolute_error_g"] = np.abs(
        residuals["residual_g"]
    )

    return residuals


def summarise_residuals(residuals):
    """Calculate descriptive residual statistics."""

    values = residuals["residual_g"].to_numpy(dtype=float)

    return {
        "observations": len(values),
        "mean_residual_g": float(np.mean(values)),
        "residual_std_g": float(np.std(values, ddof=0)),
        "minimum_residual_g": float(np.min(values)),
        "maximum_residual_g": float(np.max(values)),
        "mae_g": float(np.mean(np.abs(values))),
        "rmse_g": float(np.sqrt(np.mean(np.square(values)))),
    }


def find_worst_predictions(residuals, n=3):
    """Return the observations with the largest absolute errors."""

    return residuals.sort_values(
        by=["absolute_error_g", ROW_ID],
        ascending=[False, True],
    ).head(n).copy()


def analyse_group_residuals(
    residuals,
    group_features=("species", "sex"),
):
    """Evaluate systematic prediction errors across groups."""

    group_results = []

    for feature in group_features:

        summary = (
            residuals.groupby(feature, sort=True)
            .agg(
                observations=("residual_g", "size"),
                mean_residual_g=("residual_g", "mean"),
                mean_absolute_error_g=(
                    "absolute_error_g",
                    "mean",
                ),
            )
            .reset_index()
            .rename(columns={feature: "group_value"})
        )

        summary.insert(
            0,
            "group_feature",
            feature,
        )

        group_results.append(summary)

    return pd.concat(
        group_results,
        ignore_index=True,
    )


def save_residual_plots(
    residuals,
    output_dir,
    prefix,
    evaluation_label,
):
    """Generate the three required diagnostic plots."""

    output_dir.mkdir(parents=True, exist_ok=True)

    actual = residuals["actual_mass_g"]
    predicted = residuals["predicted_mass_g"]
    errors = residuals["residual_g"]

    # Plot 1: Residuals against predicted values.
    fig, ax = plt.subplots(figsize=(8, 5))

    ax.scatter(
        predicted,
        errors,
        color="#14496b",
        alpha=0.65,
        edgecolors="none",
    )

    ax.axhline(
        y=0,
        color="#c0392b",
        linestyle="--",
        linewidth=1.2,
    )

    ax.set_title(
        f"Residuals vs Predicted Body Mass\n{evaluation_label}"
    )

    ax.set_xlabel("Predicted body mass (g)")
    ax.set_ylabel("Residual: actual minus predicted (g)")

    ax.grid(alpha=0.2)

    fig.tight_layout()

    fig.savefig(
        output_dir / f"{prefix}_residuals_vs_predicted.png",
        dpi=150,
        bbox_inches="tight",
    )

    plt.close(fig)

    # Plot 2: Distribution of residuals.
    fig, ax = plt.subplots(figsize=(8, 5))

    ax.hist(
        errors,
        bins=15,
        color="#14496b",
        edgecolor="white",
        alpha=0.85,
    )

    ax.axvline(
        x=0,
        color="#c0392b",
        linestyle="--",
        linewidth=1.2,
        label="Zero residual",
    )

    ax.set_title(
        f"Distribution of Prediction Residuals\n{evaluation_label}"
    )

    ax.set_xlabel("Residual (g)")
    ax.set_ylabel("Frequency")

    ax.legend()
    ax.grid(axis="y", alpha=0.2)

    fig.tight_layout()

    fig.savefig(
        output_dir / f"{prefix}_residual_histogram.png",
        dpi=150,
        bbox_inches="tight",
    )

    plt.close(fig)

    # Plot 3: Actual against predicted values.
    fig, ax = plt.subplots(figsize=(7, 7))

    ax.scatter(
        predicted,
        actual,
        color="#14496b",
        alpha=0.65,
        edgecolors="none",
    )

    lower = min(actual.min(), predicted.min())
    upper = max(actual.max(), predicted.max())

    padding = max((upper - lower) * 0.05, 1.0)

    lower -= padding
    upper += padding

    ax.plot(
        [lower, upper],
        [lower, upper],
        color="#c0392b",
        linestyle="--",
        linewidth=1.2,
        label="Perfect prediction",
    )

    ax.set_xlim(lower, upper)
    ax.set_ylim(lower, upper)

    ax.set_aspect(
        "equal",
        adjustable="box",
    )

    ax.set_title(
        f"Actual vs Predicted Body Mass\n{evaluation_label}"
    )

    ax.set_xlabel("Predicted body mass (g)")
    ax.set_ylabel("Actual body mass (g)")

    ax.legend()
    ax.grid(alpha=0.2)

    fig.tight_layout()

    fig.savefig(
        output_dir / f"{prefix}_actual_vs_predicted.png",
        dpi=150,
        bbox_inches="tight",
    )

    plt.close(fig)


def export_diagnostics(
    residuals,
    output_dir,
    prefix,
    evaluation_label,
):
    """Export residual evidence for analysis and documentation."""

    output_dir.mkdir(parents=True, exist_ok=True)

    summary = summarise_residuals(residuals)

    worst = find_worst_predictions(
        residuals,
        n=3,
    )

    groups = analyse_group_residuals(residuals)

    artifacts = {
        f"{prefix}_predictions.csv": residuals,
        f"{prefix}_residual_summary.csv": pd.DataFrame([summary]),
        f"{prefix}_worst_predictions.csv": worst,
        f"{prefix}_group_residuals.csv": groups,
    }

    for filename, frame in artifacts.items():

        frame.to_csv(
            output_dir / filename,
            index=False,
            float_format="%.10f",
        )

    save_residual_plots(
        residuals,
        output_dir,
        prefix,
        evaluation_label,
    )

    return summary, worst, groups


def report_diagnostics(summary, worst, groups):
    """Display the main findings from residual analysis."""

    print("\nRESIDUAL SUMMARY")

    print(f"Observations:             {summary['observations']}")

    print(
        f"Mean residual:            "
        f"{summary['mean_residual_g']:.2f} g"
    )

    print(
        f"Residual standard dev.:   "
        f"{summary['residual_std_g']:.2f} g"
    )

    print(
        f"Minimum residual:         "
        f"{summary['minimum_residual_g']:.2f} g"
    )

    print(
        f"Maximum residual:         "
        f"{summary['maximum_residual_g']:.2f} g"
    )

    print(f"MAE:                      {summary['mae_g']:.2f} g")
    print(f"RMSE:                     {summary['rmse_g']:.2f} g")

    print("\nTHREE WORST PREDICTIONS")

    print(
        worst.round(2).to_string(index=False)
    )

    print("\nGROUP-LEVEL RESIDUAL ANALYSIS")

    print(
        groups.round(2).to_string(index=False)
    )


def generate_oof_residuals(df):
    """Generate training-only out-of-fold prediction errors."""

    X = df[list(BASE_FEATURES)]
    y = df[TARGET]

    splits = list(make_cv().split(X, y))

    fold_numbers = np.zeros(
        len(df),
        dtype=int,
    )

    for fold, (train_idx, validation_idx) in enumerate(
        splits,
        start=1,
    ):

        if not set(train_idx).isdisjoint(validation_idx):
            raise ValueError("Training and validation folds overlap.")

        if np.any(fold_numbers[validation_idx] != 0):
            raise ValueError("Repeated validation observations.")

        fold_numbers[validation_idx] = fold

    if np.any(fold_numbers == 0):
        raise ValueError("Incomplete out-of-fold coverage.")

    pipeline = make_model_pipeline(
        features=BASE_FEATURES,
    )

    predictions = cross_val_predict(
        pipeline,
        X,
        y,
        cv=splits,
        method="predict",
    )

    residuals = build_residual_frame(
        df,
        predictions,
    )

    residuals.insert(
        1,
        "validation_fold",
        fold_numbers,
    )

    return residuals


def main():
    """Develop residual diagnostics using training-only predictions."""

    print("=" * 75)
    print("SESSION 11 - TASK C: OUT-OF-FOLD RESIDUAL DIAGNOSTICS")
    print("=" * 75)

    df = load_training_data()

    print(f"\nTraining-pool observations: {len(df)}")
    print(f"Raw predictors: {list(BASE_FEATURES)}")

    residuals = generate_oof_residuals(df)

    summary, worst, groups = export_diagnostics(
        residuals=residuals,
        output_dir=OUTPUT_DIR,
        prefix="oof",
        evaluation_label="Training-pool out-of-fold predictions",
    )

    report_diagnostics(
        summary,
        worst,
        groups,
    )

    print("\nDIAGNOSTIC ARTIFACTS")

    for path in sorted(OUTPUT_DIR.glob("oof_*")):
        print(path.name)

    print("\nOut-of-fold coverage: PASS")
    print("Held-out test set: NOT ACCESSED")

    print("\nTask C diagnostic preparation completed successfully.")


if __name__ == "__main__":
    main()

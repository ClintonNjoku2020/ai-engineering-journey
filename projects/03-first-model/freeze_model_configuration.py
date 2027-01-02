"""Freeze the selected Session 11 model before final evaluation."""

import json

import numpy as np
import pandas as pd

from evaluation_utils import (
    BASE_FEATURES,
    TARGET,
    OUTPUT_DIR,
    MANIFEST_PATH,
    CV_FOLDS,
    CV_RANDOM_STATE,
    load_training_data,
    read_partition_manifest,
    sha256_file,
)


CONFIG_PATH = OUTPUT_DIR / "final_model_config.json"

COMPARISON_PATH = OUTPUT_DIR / "ridge_comparison.csv"

FOLD_SCORES_PATH = OUTPUT_DIR / "ridge_fold_scores.csv"

SELECTED_MODEL_ID = "R2"

SELECTED_ALPHA = 1.0


def build_configuration():
    """Construct a reproducible model selection record."""

    manifest = read_partition_manifest()

    comparison = pd.read_csv(COMPARISON_PATH)

    if not comparison["model_id"].is_unique:
        raise ValueError("Duplicate model identifiers detected.")

    expected_models = {
        "OLS",
        "OLS-S",
        "R1",
        "R2",
        "R3",
        "R4",
    }

    if set(comparison["model_id"]) != expected_models:
        raise ValueError("Unexpected comparison configurations.")

    # Scaled OLS was an experimental control.
    candidates = comparison.loc[
        comparison["model_id"] != "OLS-S"
    ]

    ranked = candidates.sort_values(
        ["mean_mae_g", "mean_r2"],
        ascending=[True, False],
    )

    selected = ranked.iloc[0]

    if selected["model_id"] != SELECTED_MODEL_ID:
        raise ValueError(
            "Selected model differs from reviewed Task E decision."
        )

    if selected["algorithm"] != "Ridge":
        raise ValueError("Unexpected selected algorithm.")

    if float(selected["alpha"]) != SELECTED_ALPHA:
        raise ValueError("Unexpected selected alpha.")

    if str(selected["scaled"]).lower() != "true":
        raise ValueError("Selected model requires scaling.")

    if int(selected["raw_columns"]) != len(BASE_FEATURES):
        raise ValueError("Unexpected raw feature count.")

    if int(selected["encoded_columns"]) != 8:
        raise ValueError("Unexpected encoded feature count.")

    # Verify the reviewed Task E results.
    np.testing.assert_allclose(
        [
            float(selected["mean_r2"]),
            float(selected["mean_mae_g"]),
        ],
        [
            0.8466699111,
            237.6775936315,
        ],
        rtol=0,
        atol=1e-8,
    )

    fold_scores = pd.read_csv(FOLD_SCORES_PATH)

    selected_folds = fold_scores.loc[
        fold_scores["model_id"] == SELECTED_MODEL_ID
    ].sort_values("fold")

    if len(selected_folds) != CV_FOLDS:
        raise ValueError("Unexpected selected-model fold count.")

    np.testing.assert_array_equal(
        selected_folds["fold"].to_numpy(),
        np.arange(1, CV_FOLDS + 1),
    )

    if selected_folds["validation_rows"].sum() != (
        manifest["training_rows"]
    ):
        raise ValueError("Invalid cross-validation coverage.")

    np.testing.assert_allclose(
        [
            selected_folds["validation_r2"].mean(),
            selected_folds["validation_r2"].std(ddof=0),
            selected_folds["validation_mae_g"].mean(),
            selected_folds["validation_mae_g"].std(ddof=0),
        ],
        [
            selected["mean_r2"],
            selected["std_r2"],
            selected["mean_mae_g"],
            selected["std_mae_g"],
        ],
        rtol=0,
        atol=1e-8,
    )

    configuration = {
        "schema_version": 1,
        "session": 11,
        "model_id": SELECTED_MODEL_ID,
        "algorithm": "Ridge",
        "alpha": SELECTED_ALPHA,
        "target": TARGET,
        "features": list(BASE_FEATURES),
        "preprocessing": {
            "numerical": "passthrough",
            "categorical": "OneHotEncoder",
            "handle_unknown": "ignore",
            "scale_features": True,
            "scaler": "StandardScaler",
        },
        "raw_columns": len(BASE_FEATURES),
        "encoded_columns": int(
            selected["encoded_columns"]
        ),
        "cross_validation": {
            "folds": CV_FOLDS,
            "shuffle": True,
            "random_state": CV_RANDOM_STATE,
            "mean_r2": float(selected["mean_r2"]),
            "std_r2": float(selected["std_r2"]),
            "mean_mae_g": float(selected["mean_mae_g"]),
            "std_mae_g": float(selected["std_mae_g"]),
        },
        "selection": {
            "primary_metric": "mean_mae_g",
            "secondary_metric": "mean_r2",
            "delta_r2_vs_ols": float(
                selected["delta_r2_vs_ols"]
            ),
            "delta_mae_vs_ols_g": float(
                selected["delta_mae_vs_ols_g"]
            ),
            "justification": (
                "Lowest mean cross-validation MAE among "
                "evaluated candidates. The improvement "
                "over OLS is practically negligible."
            ),
        },
        "data_provenance": {
            "source_dataset": manifest["source_dataset"],
            "source_sha256": manifest["source_sha256"],
            "training_rows": manifest["training_rows"],
            "training_sha256": manifest["training_sha256"],
            "test_rows": manifest["test_rows"],
            "test_sha256": manifest["test_sha256"],
            "holdout_random_state": (
                manifest["holdout_random_state"]
            ),
            "test_size": manifest["test_size"],
            "partition_manifest_sha256": sha256_file(
                MANIFEST_PATH
            ),
        },
        "selection_evidence": {
            "ridge_comparison_sha256": sha256_file(
                COMPARISON_PATH
            ),
            "ridge_fold_scores_sha256": sha256_file(
                FOLD_SCORES_PATH
            ),
        },
    }

    return configuration


def load_frozen_configuration():
    """Load and verify the existing frozen configuration."""

    if not CONFIG_PATH.is_file():
        raise FileNotFoundError(
            "Final model configuration has not been frozen."
        )

    actual = json.loads(
        CONFIG_PATH.read_text(encoding="utf-8")
    )

    expected = build_configuration()

    if actual != expected:
        raise ValueError(
            "Frozen configuration or supporting evidence "
            "does not match the reviewed model decision."
        )

    return actual


def main():
    """Freeze the configuration without evaluating test data."""

    print("=" * 75)
    print("SESSION 11 - FINAL MODEL CONFIGURATION FREEZE")
    print("=" * 75)

    # Verify training-partition integrity only.
    training = load_training_data()

    configuration = build_configuration()

    if len(training) != (
        configuration["data_provenance"]["training_rows"]
    ):
        raise ValueError("Training partition size mismatch.")

    payload = json.dumps(
        configuration,
        indent=2,
        sort_keys=True,
        allow_nan=False,
    ) + "\n"

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    if CONFIG_PATH.exists():
        existing = CONFIG_PATH.read_text(
            encoding="utf-8"
        )

        if existing != payload:
            raise ValueError(
                "Conflicting frozen configuration exists. "
                "Automatic overwrite refused."
            )

        print("\nVerified existing frozen configuration.")

    else:
        with CONFIG_PATH.open(
            "x",
            encoding="utf-8",
        ) as file:
            file.write(payload)

        print("\nCreated frozen model configuration.")

    load_frozen_configuration()

    print(f"\nModel: {configuration['model_id']}")
    print(f"Algorithm: {configuration['algorithm']}")
    print(f"Alpha: {configuration['alpha']}")
    print(f"Predictors: {configuration['features']}")
    print(f"Training observations: {len(training)}")

    print(
        "Reserved test observations: "
        f"{configuration['data_provenance']['test_rows']}"
    )

    print(
        "Mean validation R2: "
        f"{configuration['cross_validation']['mean_r2']:.4f}"
    )

    print(
        "Mean validation MAE: "
        f"{configuration['cross_validation']['mean_mae_g']:.2f} g"
    )

    print("\nTraining partition integrity: PASS")
    print("Selection evidence consistency: PASS")
    print("Frozen configuration integrity: PASS")

    print(
        f"\nConfiguration SHA-256: "
        f"{sha256_file(CONFIG_PATH)}"
    )

    print(f"Configuration: {CONFIG_PATH}")

    print("\nHeld-out test set: NOT ACCESSED")
    print("Final model configuration freeze completed.")


if __name__ == "__main__":
    main()

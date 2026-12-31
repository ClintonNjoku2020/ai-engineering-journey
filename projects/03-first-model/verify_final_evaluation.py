"""Verify saved final evaluation artifacts without refitting."""

import json

import numpy as np
import pandas as pd

from evaluation_utils import (
    OUTPUT_DIR,
    ROW_ID,
    sha256_file,
)

from final_evaluation import (
    DIAGNOSTIC_NAMES,
    METRICS_NAME,
    RECEIPT_NAME,
    load_verified_inputs,
)


def require(condition, message):
    """Raise an error when an integrity check fails."""

    if not condition:
        raise ValueError(message)


def read_json(name):
    """Read a saved evaluation JSON artifact."""

    return json.loads(
        (OUTPUT_DIR / name).read_text(encoding="utf-8")
    )


def main():
    """Verify final evaluation evidence without model execution."""

    print("=" * 75)
    print("SESSION 11 - FINAL EVALUATION ARTIFACT VERIFICATION")
    print("=" * 75)

    configuration, training, fingerprint = load_verified_inputs()

    provenance = configuration["data_provenance"]

    receipt = read_json(RECEIPT_NAME)
    metrics_record = read_json(METRICS_NAME)

    require(
        receipt["status"] == "completed",
        "Evaluation receipt is not completed.",
    )

    require(
        receipt["configuration_sha256"] == fingerprint
        and metrics_record["configuration_sha256"] == fingerprint,
        "Configuration fingerprint mismatch.",
    )

    require(
        receipt["test_sha256"] == provenance["test_sha256"],
        "Recorded test fingerprint mismatch.",
    )

    require(
        receipt["model_id"] == configuration["model_id"]
        and metrics_record["model_id"] == configuration["model_id"]
        and metrics_record["algorithm"] == configuration["algorithm"]
        and metrics_record["alpha"] == configuration["alpha"]
        and metrics_record["encoded_columns"]
        == configuration["encoded_columns"],
        "Model configuration mismatch.",
    )

    require(
        receipt["training_rows"] == len(training)
        and metrics_record["training_rows"] == len(training)
        and receipt["test_rows"] == provenance["test_rows"]
        and metrics_record["test_rows"] == provenance["test_rows"],
        "Partition size mismatch.",
    )

    require(
        metrics_record["cross_validation_reference"]
        == configuration["cross_validation"],
        "Cross-validation reference mismatch.",
    )

    print("\nConfiguration and receipt consistency: PASS")

    expected_artifacts = (
        METRICS_NAME,
    ) + DIAGNOSTIC_NAMES

    require(
        set(receipt["artifacts"]) == set(expected_artifacts),
        "Unexpected artifact inventory.",
    )

    for name in expected_artifacts:

        path = OUTPUT_DIR / name

        require(
            path.is_file() and path.stat().st_size > 0,
            f"Missing or empty artifact: {name}",
        )

        require(
            sha256_file(path) == receipt["artifacts"][name],
            f"Artifact checksum mismatch: {name}",
        )

        print(f"Artifact checksum: PASS - {name}")

    predictions = pd.read_csv(
        OUTPUT_DIR / "final_predictions.csv"
    )

    require(
        len(predictions) == provenance["test_rows"],
        "Prediction count mismatch.",
    )

    require(
        predictions[ROW_ID].is_unique
        and predictions[ROW_ID].notna().all(),
        "Invalid prediction row identifiers.",
    )

    require(
        set(predictions[ROW_ID]).isdisjoint(
            set(training[ROW_ID])
        ),
        "Prediction rows overlap training rows.",
    )

    print("\nPrediction count and row separation: PASS")

    actual = predictions["actual_mass_g"].to_numpy(
        dtype=float
    )

    predicted = predictions["predicted_mass_g"].to_numpy(
        dtype=float
    )

    require(
        np.isfinite(actual).all()
        and np.isfinite(predicted).all(),
        "Non-finite evaluation values detected.",
    )

    residual = actual - predicted

    absolute_error = np.abs(residual)

    np.testing.assert_allclose(
        predictions["residual_g"],
        residual,
        rtol=0,
        atol=1e-8,
    )

    np.testing.assert_allclose(
        predictions["absolute_error_g"],
        absolute_error,
        rtol=0,
        atol=1e-8,
    )

    print("Residual arithmetic: PASS")

    # Independently recalculate metrics from saved predictions.
    total_variation = np.sum(
        (actual - actual.mean()) ** 2
    )

    require(
        total_variation > 0,
        "Cannot calculate R2 for a constant target.",
    )

    recalculated = {
        "r2": float(
            1.0
            - np.sum(residual ** 2) / total_variation
        ),
        "mae_g": float(absolute_error.mean()),
        "rmse_g": float(
            np.sqrt(np.mean(residual ** 2))
        ),
    }

    for metric, value in recalculated.items():

        np.testing.assert_allclose(
            value,
            metrics_record["held_out_metrics"][metric],
            rtol=0,
            atol=1e-8,
        )

        print(f"Recalculated {metric}: PASS")

    summary = pd.read_csv(
        OUTPUT_DIR / "final_residual_summary.csv"
    )

    expected_summary = {
        "observations": len(predictions),
        "mean_residual_g": residual.mean(),
        "residual_std_g": residual.std(ddof=0),
        "minimum_residual_g": residual.min(),
        "maximum_residual_g": residual.max(),
        "mae_g": recalculated["mae_g"],
        "rmse_g": recalculated["rmse_g"],
    }

    require(
        len(summary) == 1,
        "Unexpected residual summary structure.",
    )

    for key, value in expected_summary.items():

        np.testing.assert_allclose(
            summary.iloc[0][key],
            value,
            rtol=0,
            atol=1e-8,
        )

    print("Residual summary: PASS")

    worst = pd.read_csv(
        OUTPUT_DIR / "final_worst_predictions.csv"
    )

    expected_worst = predictions.sort_values(
        ["absolute_error_g", ROW_ID],
        ascending=[False, True],
    ).head(3).reset_index(drop=True)

    pd.testing.assert_frame_equal(
        worst,
        expected_worst,
        check_dtype=False,
        rtol=0,
        atol=1e-8,
    )

    print("Three worst predictions: PASS")

    groups = pd.read_csv(
        OUTPUT_DIR / "final_group_residuals.csv"
    )

    expected_groups = []

    for feature in ("species", "sex"):

        for value, subset in predictions.groupby(feature):

            expected_groups.append(
                {
                    "group_feature": feature,
                    "group_value": value,
                    "observations": len(subset),
                    "mean_residual_g": (
                        subset["residual_g"].mean()
                    ),
                    "mean_absolute_error_g": (
                        subset["absolute_error_g"].mean()
                    ),
                }
            )

    expected_groups = pd.DataFrame(expected_groups)

    sort_columns = [
        "group_feature",
        "group_value",
    ]

    pd.testing.assert_frame_equal(
        groups.sort_values(
            sort_columns
        ).reset_index(drop=True),
        expected_groups.sort_values(
            sort_columns
        ).reset_index(drop=True),
        check_dtype=False,
        rtol=0,
        atol=1e-8,
    )

    print("Group-level residual statistics: PASS")

    print("\nALL FINAL ARTIFACT CHECKS PASSED")

    print("Model fitting: NOT PERFORMED")
    print("New prediction generation: NOT PERFORMED")
    print("Held-out test CSV: NOT REOPENED")


if __name__ == "__main__":
    main()

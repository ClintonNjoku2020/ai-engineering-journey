"""Session 11: Controlled final held-out model evaluation."""

import argparse
import json

from io import BytesIO

import numpy as np
import pandas as pd

from sklearn.linear_model import Ridge
from sklearn.metrics import (
    r2_score,
    mean_absolute_error,
    mean_squared_error,
)

from evaluation_utils import (
    ROW_ID,
    TARGET,
    TEST_PATH,
    OUTPUT_DIR,
    sha256_bytes,
    sha256_file,
    load_training_data,
    validate_partition_frame,
    make_model_pipeline,
)

from freeze_model_configuration import (
    CONFIG_PATH,
    load_frozen_configuration,
)

from residual_diagnostics import (
    build_residual_frame,
    export_diagnostics,
    report_diagnostics,
)


EXPECTED_CONFIG_SHA256 = (
    "54f6da63da610d217ae2823c48cf0b8fca"
    "ac211de7298c0ae7e3cd3851ad8c8d"
)

RECEIPT_NAME = "final_evaluation_receipt.json"

METRICS_NAME = "final_evaluation_metrics.json"

DIAGNOSTIC_NAMES = (
    "final_predictions.csv",
    "final_residual_summary.csv",
    "final_worst_predictions.csv",
    "final_group_residuals.csv",
    "final_actual_vs_predicted.png",
    "final_residuals_vs_predicted.png",
    "final_residual_histogram.png",
)


def json_payload(data):
    """Return deterministic JSON content."""

    return json.dumps(
        data,
        indent=2,
        sort_keys=True,
        allow_nan=False,
    ) + "\n"


def ensure_no_previous_evaluation(output_dir):
    """Prevent accidental repeated held-out evaluation."""

    filenames = (
        RECEIPT_NAME,
        METRICS_NAME,
    ) + DIAGNOSTIC_NAMES

    existing = [
        name
        for name in filenames
        if (output_dir / name).exists()
    ]

    if existing:
        raise RuntimeError(
            "Final evaluation artifacts already exist. "
            "Automatic repeated evaluation refused: "
            + ", ".join(existing)
        )


def load_verified_inputs():
    """Validate frozen configuration and training data only."""

    fingerprint = sha256_file(CONFIG_PATH)

    if fingerprint != EXPECTED_CONFIG_SHA256:
        raise ValueError(
            "Frozen configuration fingerprint mismatch."
        )

    configuration = load_frozen_configuration()

    training = load_training_data()

    expected_rows = (
        configuration["data_provenance"]["training_rows"]
    )

    if len(training) != expected_rows:
        raise ValueError("Training row count mismatch.")

    return configuration, training, fingerprint


def load_held_out_partition(test_path, configuration, training):
    """Read and verify the reserved partition."""

    provenance = configuration["data_provenance"]

    # Controlled access to the test CSV.
    content = test_path.read_bytes()

    if sha256_bytes(content) != provenance["test_sha256"]:
        raise ValueError(
            "Held-out partition fingerprint mismatch."
        )

    test = pd.read_csv(BytesIO(content))

    validate_partition_frame(
        test,
        provenance["test_rows"],
    )

    training_ids = set(training[ROW_ID])
    test_ids = set(test[ROW_ID])

    if not training_ids.isdisjoint(test_ids):
        raise ValueError(
            "Training and test partitions overlap."
        )

    return test


def calculate_metrics(actual, predicted):
    """Calculate held-out regression metrics."""

    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)

    if actual.ndim != 1 or predicted.shape != actual.shape:
        raise ValueError("Invalid prediction dimensions.")

    if len(actual) < 2:
        raise ValueError(
            "At least two observations are required."
        )

    if not (
        np.isfinite(actual).all()
        and np.isfinite(predicted).all()
    ):
        raise ValueError(
            "Non-finite evaluation values detected."
        )

    return {
        "r2": float(r2_score(actual, predicted)),
        "mae_g": float(
            mean_absolute_error(actual, predicted)
        ),
        "rmse_g": float(
            np.sqrt(mean_squared_error(actual, predicted))
        ),
    }


def evaluate_final_model(
    training,
    configuration,
    test_path,
    output_dir,
    configuration_sha256,
):
    """Fit, predict and export a single final evaluation."""

    ensure_no_previous_evaluation(output_dir)

    provenance = configuration["data_provenance"]

    validate_partition_frame(
        training,
        provenance["training_rows"],
    )

    features = tuple(configuration["features"])

    if configuration["algorithm"] != "Ridge":
        raise ValueError("Unexpected final model algorithm.")

    if configuration["target"] != TARGET:
        raise ValueError("Unexpected final model target.")

    model = make_model_pipeline(
        features=features,
        estimator=Ridge(
            alpha=configuration["alpha"]
        ),
        scale_features=configuration[
            "preprocessing"
        ]["scale_features"],
    )

    print("\nFitting frozen model on training observations.")

    model.fit(
        training[list(features)],
        training[TARGET],
    )

    encoded_columns = (
        model.named_steps["model"].n_features_in_
    )

    if encoded_columns != configuration["encoded_columns"]:
        raise ValueError(
            "Final encoded feature count mismatch."
        )

    print("Training-only model fitting: PASS")
    print(f"Encoded predictor columns: {encoded_columns}")

    output_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    receipt_path = output_dir / RECEIPT_NAME

    receipt = {
        "status": "started",
        "model_id": configuration["model_id"],
        "configuration_sha256": configuration_sha256,
        "training_rows": len(training),
        "test_rows": provenance["test_rows"],
        "test_sha256": provenance["test_sha256"],
    }

    # Exclusive creation prevents accidental concurrent runs.
    with receipt_path.open(
        "x",
        encoding="utf-8",
    ) as file:
        file.write(json_payload(receipt))

    print("\nOpening reserved test partition.")

    test = load_held_out_partition(
        test_path,
        configuration,
        training,
    )

    print("Test partition integrity: PASS")
    print("Training/test separation: PASS")

    # The only held-out prediction operation.
    predictions = model.predict(
        test[list(features)]
    )

    metrics = calculate_metrics(
        test[TARGET],
        predictions,
    )

    residuals = build_residual_frame(
        test,
        predictions,
    )

    summary, worst, groups = export_diagnostics(
        residuals,
        output_dir=output_dir,
        prefix="final",
        evaluation_label="Final held-out test predictions",
    )

    results = {
        "model_id": configuration["model_id"],
        "algorithm": configuration["algorithm"],
        "alpha": configuration["alpha"],
        "configuration_sha256": configuration_sha256,
        "training_rows": len(training),
        "test_rows": len(test),
        "encoded_columns": int(encoded_columns),
        "held_out_metrics": metrics,
        "cross_validation_reference": (
            configuration["cross_validation"]
        ),
    }

    metrics_path = output_dir / METRICS_NAME

    with metrics_path.open(
        "x",
        encoding="utf-8",
    ) as file:
        file.write(json_payload(results))

    artifact_names = (
        METRICS_NAME,
    ) + DIAGNOSTIC_NAMES

    receipt["artifacts"] = {
        name: sha256_file(output_dir / name)
        for name in artifact_names
    }

    receipt["status"] = "completed"

    receipt_path.write_text(
        json_payload(receipt),
        encoding="utf-8",
    )

    print("\nFINAL HELD-OUT PERFORMANCE")

    print(f"Test observations: {len(test)}")
    print(f"Test R2: {metrics['r2']:.4f}")
    print(f"Test MAE: {metrics['mae_g']:.2f} g")
    print(f"Test RMSE: {metrics['rmse_g']:.2f} g")

    report_diagnostics(
        summary,
        worst,
        groups,
    )

    print("\nFINAL EVALUATION ARTIFACTS")

    for name in artifact_names:
        print(name)

    print(RECEIPT_NAME)

    print("\nFinal evaluation receipt: COMPLETED")

    return results


def main():
    """Run preflight checks or the final evaluation."""

    parser = argparse.ArgumentParser(
        description=(
            "Controlled Session 11 final model evaluation."
        )
    )

    modes = parser.add_mutually_exclusive_group(
        required=True
    )

    modes.add_argument(
        "--preflight",
        action="store_true",
        help="Validate inputs without accessing test data.",
    )

    modes.add_argument(
        "--evaluate",
        action="store_true",
        help="Execute the controlled final evaluation.",
    )

    args = parser.parse_args()

    print("=" * 75)
    print("SESSION 11 - FINAL MODEL EVALUATION")
    print("=" * 75)

    ensure_no_previous_evaluation(OUTPUT_DIR)

    configuration, training, fingerprint = (
        load_verified_inputs()
    )

    print("\nFrozen configuration integrity: PASS")
    print("Selection evidence consistency: PASS")
    print("Training partition integrity: PASS")

    print(f"Model: {configuration['model_id']}")
    print(f"Algorithm: {configuration['algorithm']}")
    print(f"Alpha: {configuration['alpha']}")
    print(f"Training observations: {len(training)}")

    print(
        "Reserved test observations: "
        f"{configuration['data_provenance']['test_rows']}"
    )

    print(f"Configuration SHA-256: {fingerprint}")

    if args.preflight:
        print("\nMode: PREFLIGHT ONLY")
        print("Held-out test set: NOT ACCESSED")
        print("Preflight checks completed successfully.")
        return

    evaluate_final_model(
        training=training,
        configuration=configuration,
        test_path=TEST_PATH,
        output_dir=OUTPUT_DIR,
        configuration_sha256=fingerprint,
    )


if __name__ == "__main__":
    main()

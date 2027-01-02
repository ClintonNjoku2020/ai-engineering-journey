"""Automated tests for the controlled final evaluation pipeline."""

import copy
import io
import json
import sys
import tempfile
import unittest

from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

from sklearn.linear_model import Ridge

import final_evaluation as evaluation
import freeze_model_configuration as freeze

from evaluation_utils import (
    BASE_FEATURES,
    REQUIRED_COLUMNS,
    ROW_ID,
    TARGET,
    sha256_bytes,
    sha256_file,
    make_model_pipeline,
)


def make_synthetic_partition(start_id, rows):
    """Create synthetic records matching the evaluation schema."""

    species_values = (
        "Adelie",
        "Chinstrap",
        "Gentoo",
    )

    sex_values = (
        "FEMALE",
        "MALE",
    )

    island_values = (
        "Biscoe",
        "Dream",
        "Torgersen",
    )

    records = []

    for i in range(rows):

        flipper = 175.0 + 2.0 * i
        bill_length = 35.0 + (i % 9)
        bill_depth = 15.0 + (i % 5) * 0.5

        body_mass = (
            2500.0
            + 45.0 * i
            + 120.0 * (i % 3)
            + 60.0 * (i % 2)
        )

        records.append(
            {
                ROW_ID: start_id + i,
                "flipper_length_mm": flipper,
                "bill_length_mm": bill_length,
                "bill_depth_mm": bill_depth,
                "species": species_values[i % 3],
                "sex": sex_values[i % 2],
                "island": island_values[i % 3],
                TARGET: body_mass,
            }
        )

    return pd.DataFrame(
        records,
        columns=[ROW_ID] + list(REQUIRED_COLUMNS),
    )


class TestFinalEvaluation(unittest.TestCase):
    """Validate the evaluator without real held-out data."""

    def setUp(self):
        """Create isolated temporary fixtures."""

        temporary = tempfile.TemporaryDirectory()

        self.addCleanup(temporary.cleanup)

        self.root = Path(temporary.name)

        self.output_dir = self.root / "output"

        self.test_path = self.root / "synthetic_test.csv"

        self.training = make_synthetic_partition(
            start_id=0,
            rows=24,
        )

        self.test = make_synthetic_partition(
            start_id=100,
            rows=6,
        )

        content = self.test.to_csv(
            index=False
        ).encode("utf-8")

        self.test_path.write_bytes(content)

        self.configuration = {
            "model_id": "R2",
            "algorithm": "Ridge",
            "alpha": 1.0,
            "target": TARGET,
            "features": list(BASE_FEATURES),
            "encoded_columns": 8,
            "preprocessing": {
                "scale_features": True,
            },
            "cross_validation": {
                "folds": 5,
                "mean_r2": 0.8,
                "mean_mae_g": 200.0,
            },
            "data_provenance": {
                "training_rows": len(self.training),
                "test_rows": len(self.test),
                "test_sha256": sha256_bytes(content),
            },
        }

        self.config_sha256 = "a" * 64

    def run_synthetic_evaluation(self):
        """Run the real evaluation logic on synthetic data."""

        return evaluation.evaluate_final_model(
            training=self.training,
            configuration=self.configuration,
            test_path=self.test_path,
            output_dir=self.output_dir,
            configuration_sha256=self.config_sha256,
        )

    def test_known_regression_metrics(self):
        """Verify metrics against manually calculated values."""

        actual = [100.0, 200.0, 300.0]

        predicted = [110.0, 180.0, 330.0]

        metrics = evaluation.calculate_metrics(
            actual,
            predicted,
        )

        self.assertAlmostEqual(metrics["r2"], 0.93)

        self.assertAlmostEqual(metrics["mae_g"], 20.0)

        self.assertAlmostEqual(
            metrics["rmse_g"],
            np.sqrt(1400.0 / 3.0),
        )

    def test_invalid_prediction_dimensions(self):
        """Reject inconsistent prediction dimensions."""

        with self.assertRaises(ValueError):
            evaluation.calculate_metrics(
                [100.0, 200.0],
                [100.0],
            )

    def test_non_finite_predictions(self):
        """Reject NaN prediction values."""

        with self.assertRaises(ValueError):
            evaluation.calculate_metrics(
                [100.0, 200.0],
                [100.0, np.nan],
            )

    def test_insufficient_observations(self):
        """Reject evaluation with fewer than two observations."""

        with self.assertRaises(ValueError):
            evaluation.calculate_metrics(
                [100.0],
                [100.0],
            )

    def test_valid_partition(self):
        """Accept a valid independent synthetic partition."""

        result = evaluation.load_held_out_partition(
            self.test_path,
            self.configuration,
            self.training,
        )

        pd.testing.assert_frame_equal(
            result,
            self.test,
        )

    def test_partition_fingerprint_mismatch(self):
        """Reject a modified test file."""

        self.test_path.write_bytes(
            b"modified synthetic partition\n"
        )

        with self.assertRaisesRegex(
            ValueError,
            "fingerprint mismatch",
        ):
            evaluation.load_held_out_partition(
                self.test_path,
                self.configuration,
                self.training,
            )

    def test_partition_overlap(self):
        """Reject overlapping training and testing row IDs."""

        overlapping = self.test.copy()

        overlapping.loc[0, ROW_ID] = (
            self.training.loc[0, ROW_ID]
        )

        content = overlapping.to_csv(
            index=False
        ).encode("utf-8")

        self.test_path.write_bytes(content)

        configuration = copy.deepcopy(
            self.configuration
        )

        configuration["data_provenance"][
            "test_sha256"
        ] = sha256_bytes(content)

        with self.assertRaisesRegex(
            ValueError,
            "partitions overlap",
        ):
            evaluation.load_held_out_partition(
                self.test_path,
                configuration,
                self.training,
            )

    def test_partition_row_count_mismatch(self):
        """Reject a test partition with an unexpected size."""

        configuration = copy.deepcopy(
            self.configuration
        )

        configuration["data_provenance"][
            "test_rows"
        ] = 7

        with self.assertRaises(ValueError):
            evaluation.load_held_out_partition(
                self.test_path,
                configuration,
                self.training,
            )

    def test_complete_synthetic_evaluation(self):
        """Verify fitting, prediction, artifacts and receipt."""

        pipeline = make_model_pipeline(
            features=BASE_FEATURES,
            estimator=Ridge(alpha=1.0),
            scale_features=True,
        )

        with (
            patch.object(
                evaluation,
                "make_model_pipeline",
                return_value=pipeline,
            ),
            patch.object(
                pipeline,
                "fit",
                wraps=pipeline.fit,
            ) as fit,
            patch.object(
                pipeline,
                "predict",
                wraps=pipeline.predict,
            ) as predict,
            patch.object(
                evaluation,
                "load_held_out_partition",
                wraps=evaluation.load_held_out_partition,
            ) as load_test,
            redirect_stdout(io.StringIO()),
        ):

            results = self.run_synthetic_evaluation()

        fit.assert_called_once()

        predict.assert_called_once()

        load_test.assert_called_once()

        # Verify that model fitting received training data only.
        pd.testing.assert_frame_equal(
            fit.call_args.args[0],
            self.training[list(BASE_FEATURES)],
        )

        pd.testing.assert_series_equal(
            fit.call_args.args[1],
            self.training[TARGET],
        )

        # Verify that prediction received only test predictors.
        pd.testing.assert_frame_equal(
            predict.call_args.args[0],
            self.test[list(BASE_FEATURES)],
        )

        self.assertEqual(results["training_rows"], 24)

        self.assertEqual(results["test_rows"], 6)

        self.assertEqual(results["encoded_columns"], 8)

        expected_artifacts = (
            evaluation.METRICS_NAME,
        ) + evaluation.DIAGNOSTIC_NAMES

        receipt_path = (
            self.output_dir / evaluation.RECEIPT_NAME
        )

        receipt = json.loads(
            receipt_path.read_text(encoding="utf-8")
        )

        self.assertEqual(
            receipt["status"],
            "completed",
        )

        self.assertEqual(
            set(receipt["artifacts"]),
            set(expected_artifacts),
        )

        for name in expected_artifacts:

            artifact = self.output_dir / name

            self.assertTrue(artifact.is_file())

            self.assertGreater(
                artifact.stat().st_size,
                0,
            )

            self.assertEqual(
                sha256_file(artifact),
                receipt["artifacts"][name],
            )

        predictions = pd.read_csv(
            self.output_dir / "final_predictions.csv"
        )

        self.assertEqual(
            len(predictions),
            len(self.test),
        )

        np.testing.assert_array_equal(
            predictions[ROW_ID].to_numpy(),
            self.test[ROW_ID].to_numpy(),
        )

        np.testing.assert_allclose(
            predictions["actual_mass_g"],
            self.test[TARGET],
            rtol=0,
            atol=1e-8,
        )

        np.testing.assert_allclose(
            predictions["residual_g"],
            predictions["actual_mass_g"]
            - predictions["predicted_mass_g"],
            rtol=0,
            atol=1e-8,
        )

        recalculated = evaluation.calculate_metrics(
            predictions["actual_mass_g"],
            predictions["predicted_mass_g"],
        )

        for metric, value in recalculated.items():

            self.assertAlmostEqual(
                value,
                results["held_out_metrics"][metric],
                places=7,
            )

        # A second evaluation must be refused.
        with (
            patch.object(
                evaluation,
                "load_held_out_partition",
            ) as load_test_again,
            self.assertRaises(RuntimeError),
        ):

            self.run_synthetic_evaluation()

        load_test_again.assert_not_called()

    def test_existing_artifact_blocks_evaluation(self):
        """Reject evaluation when previous artifacts exist."""

        self.output_dir.mkdir()

        existing = (
            self.output_dir / evaluation.METRICS_NAME
        )

        existing.write_text(
            "{}\n",
            encoding="utf-8",
        )

        with (
            patch.object(
                evaluation,
                "make_model_pipeline",
            ) as build_model,
            patch.object(
                evaluation,
                "load_held_out_partition",
            ) as load_test,
            self.assertRaises(RuntimeError),
        ):

            self.run_synthetic_evaluation()

        build_model.assert_not_called()

        load_test.assert_not_called()

    def test_failed_evaluation_retains_receipt(self):
        """Retain the started receipt if test access fails."""

        with (
            patch.object(
                evaluation,
                "load_held_out_partition",
                side_effect=ValueError(
                    "Synthetic partition failure."
                ),
            ),
            redirect_stdout(io.StringIO()),
            self.assertRaises(ValueError),
        ):

            self.run_synthetic_evaluation()

        receipt = json.loads(
            (
                self.output_dir
                / evaluation.RECEIPT_NAME
            ).read_text(encoding="utf-8")
        )

        self.assertEqual(
            receipt["status"],
            "started",
        )

        self.assertFalse(
            (
                self.output_dir
                / evaluation.METRICS_NAME
            ).exists()
        )

        with self.assertRaises(RuntimeError):

            evaluation.ensure_no_previous_evaluation(
                self.output_dir
            )

    def test_preflight_does_not_evaluate(self):
        """Ensure preflight cannot initiate evaluation."""

        with (
            patch.object(
                evaluation,
                "OUTPUT_DIR",
                self.output_dir,
            ),
            patch.object(
                evaluation,
                "load_verified_inputs",
                return_value=(
                    self.configuration,
                    self.training,
                    self.config_sha256,
                ),
            ),
            patch.object(
                evaluation,
                "evaluate_final_model",
            ) as evaluate,
            patch.object(
                evaluation,
                "load_held_out_partition",
            ) as load_test,
            patch.object(
                sys,
                "argv",
                ["final_evaluation.py", "--preflight"],
            ),
            redirect_stdout(io.StringIO()) as output,
        ):

            evaluation.main()

        evaluate.assert_not_called()

        load_test.assert_not_called()

        self.assertIn(
            "Held-out test set: NOT ACCESSED",
            output.getvalue(),
        )

    def test_configuration_fingerprint_mismatch(self):
        """Reject unexpected configuration fingerprints."""

        with (
            patch.object(
                evaluation,
                "sha256_file",
                return_value="0" * 64,
            ),
            patch.object(
                evaluation,
                "load_frozen_configuration",
            ) as load_config,
            patch.object(
                evaluation,
                "load_training_data",
            ) as load_training,
            self.assertRaisesRegex(
                ValueError,
                "configuration fingerprint mismatch",
            ),
        ):

            evaluation.load_verified_inputs()

        load_config.assert_not_called()

        load_training.assert_not_called()

    def test_missing_frozen_configuration(self):
        """Reject missing configuration artifacts."""

        missing = self.root / "missing_config.json"

        with (
            patch.object(
                freeze,
                "CONFIG_PATH",
                missing,
            ),
            patch.object(
                freeze,
                "build_configuration",
            ) as build,
            self.assertRaises(FileNotFoundError),
        ):

            freeze.load_frozen_configuration()

        build.assert_not_called()

    def test_modified_frozen_configuration(self):
        """Reject changes to the frozen selection record."""

        config_path = self.root / "modified_config.json"

        modified = copy.deepcopy(
            self.configuration
        )

        modified["alpha"] = 100.0

        config_path.write_text(
            json.dumps(modified),
            encoding="utf-8",
        )

        with (
            patch.object(
                freeze,
                "CONFIG_PATH",
                config_path,
            ),
            patch.object(
                freeze,
                "build_configuration",
                return_value=self.configuration,
            ),
            self.assertRaises(ValueError),
        ):

            freeze.load_frozen_configuration()

    def test_conflicting_configuration_not_overwritten(self):
        """Preserve an existing conflicting configuration."""

        config_path = self.root / "conflicting_config.json"

        original = b'{"alpha": 100.0}\n'

        config_path.write_bytes(original)

        with (
            patch.object(
                freeze,
                "CONFIG_PATH",
                config_path,
            ),
            patch.object(
                freeze,
                "OUTPUT_DIR",
                self.root,
            ),
            patch.object(
                freeze,
                "load_training_data",
                return_value=self.training,
            ),
            patch.object(
                freeze,
                "build_configuration",
                return_value=self.configuration,
            ),
            redirect_stdout(io.StringIO()),
            self.assertRaisesRegex(
                ValueError,
                "Conflicting frozen configuration",
            ),
        ):

            freeze.main()

        self.assertEqual(
            config_path.read_bytes(),
            original,
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)

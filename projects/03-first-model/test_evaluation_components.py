"""Session 11 regression tests for shared evaluation components."""

import copy
import io
import json
import tempfile
import unittest

from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import pandas as pd

from sklearn.linear_model import LinearRegression, Ridge
from sklearn.metrics import mean_absolute_error, r2_score

import evaluation_utils as utils
import feature_ablation as ablation
import regularization_experiment as regularization
import residual_diagnostics as diagnostics
import split_instability

from test_final_evaluation import make_synthetic_partition


class TestEvaluationComponents(unittest.TestCase):
    """Test training-only evaluation components."""

    def setUp(self):
        self.df = make_synthetic_partition(
            start_id=0,
            rows=30,
        )

    def test_valid_partition(self):
        """Accept a correctly structured partition."""
        utils.validate_partition_frame(self.df, 30)

    def test_partition_columns(self):
        """Reject missing or incorrectly ordered columns."""
        invalid_frames = (
            self.df.drop(columns=["sex"]),
            self.df.iloc[:, ::-1],
        )

        for frame in invalid_frames:
            with self.subTest(columns=list(frame.columns)):
                with self.assertRaisesRegex(
                    ValueError,
                    "partition columns",
                ):
                    utils.validate_partition_frame(frame, 30)

    def test_invalid_partition_size(self):
        """Reject an incorrect expected row count."""
        with self.assertRaisesRegex(
            ValueError,
            "row count mismatch",
        ):
            utils.validate_partition_frame(self.df, 31)

    def test_partition_missing_values(self):
        """Reject missing numerical and categorical values."""
        for column in ("bill_length_mm", "sex"):
            with self.subTest(column=column):
                frame = self.df.copy()
                frame.loc[0, column] = np.nan

                with self.assertRaisesRegex(
                    ValueError,
                    "Missing values",
                ):
                    utils.validate_partition_frame(frame, 30)

    def test_duplicate_row_identifiers(self):
        """Reject duplicate source row identifiers."""
        frame = self.df.copy()

        frame.loc[1, utils.ROW_ID] = (
            frame.loc[0, utils.ROW_ID]
        )

        with self.assertRaisesRegex(
            ValueError,
            "Duplicate source row identifiers",
        ):
            utils.validate_partition_frame(frame, 30)

    def test_invalid_row_identifiers(self):
        """Reject non-integer and negative identifiers."""
        floating = self.df.copy()
        floating[utils.ROW_ID] = (
            floating[utils.ROW_ID].astype(float)
        )

        negative = self.df.copy()
        negative.loc[0, utils.ROW_ID] = -1

        for frame in (floating, negative):
            with self.subTest(dtype=str(frame[utils.ROW_ID].dtype)):
                with self.assertRaises(ValueError):
                    utils.validate_partition_frame(frame, 30)

    def test_nonfinite_partition(self):
        """Reject infinite numerical measurements."""
        frame = self.df.copy()
        frame.loc[0, "flipper_length_mm"] = np.inf

        with self.assertRaisesRegex(
            ValueError,
            "Non-finite numerical",
        ):
            utils.validate_partition_frame(frame, 30)

    def test_predictor_allowlist(self):
        """Accept approved numerical and categorical predictors."""
        self.assertEqual(
            utils.validate_features(utils.BASE_FEATURES),
            utils.BASE_FEATURES,
        )

        self.assertEqual(
            utils.validate_features(utils.ALL_FEATURES),
            utils.ALL_FEATURES,
        )

    def test_empty_predictors(self):
        """Reject an empty feature configuration."""
        with self.assertRaises(ValueError):
            utils.validate_features(())

    def test_duplicate_predictors(self):
        """Reject duplicated predictors."""
        with self.assertRaisesRegex(
            ValueError,
            "Duplicate predictors",
        ):
            utils.validate_features(
                ("flipper_length_mm", "flipper_length_mm")
            )

    def test_leakage_predictors(self):
        """Reject target-derived and unapproved predictors."""
        forbidden = (
            utils.TARGET,
            "mass_kg",
            "mass_per_flipper",
            "mass_band",
            utils.ROW_ID,
            "unknown_feature",
        )

        for feature in forbidden:
            with self.subTest(feature=feature):
                with self.assertRaisesRegex(
                    ValueError,
                    "Unapproved predictors",
                ):
                    utils.validate_features(
                        ("flipper_length_mm", feature)
                    )

    def test_deterministic_cv_coverage(self):
        """Verify deterministic, disjoint and complete CV folds."""
        first = list(utils.make_cv().split(self.df))
        second = list(utils.make_cv().split(self.df))

        self.assertEqual(len(first), 5)

        positions = []

        for (train, valid), (train2, valid2) in zip(
            first, second, strict=True
        ):
            np.testing.assert_array_equal(train, train2)
            np.testing.assert_array_equal(valid, valid2)

            self.assertTrue(
                set(train).isdisjoint(valid)
            )

            self.assertEqual(
                len(train) + len(valid),
                len(self.df),
            )

            positions.extend(valid.tolist())

        self.assertEqual(
            sorted(positions),
            list(range(len(self.df))),
        )

    def test_overlapping_cv_folds_rejected(self):
        """Reject a cross-validation fold containing overlap."""
        invalid = SimpleNamespace(
            split=lambda *args: [
                (
                    np.array([0, 1]),
                    np.array([1, 2]),
                )
            ]
        )

        with patch.object(
            utils,
            "make_cv",
            return_value=invalid,
        ):
            with self.assertRaisesRegex(
                ValueError,
                "folds overlap",
            ):
                utils.evaluate_cv(self.df)

    def test_incomplete_cv_coverage_rejected(self):
        """Reject incomplete validation coverage."""
        invalid = SimpleNamespace(
            split=lambda *args: [
                (
                    np.array([0, 1]),
                    np.array([2, 3]),
                )
            ]
        )

        with patch.object(
            utils,
            "make_cv",
            return_value=invalid,
        ):
            with self.assertRaisesRegex(
                ValueError,
                "Incomplete cross-validation coverage",
            ):
                utils.evaluate_cv(self.df)

    def test_numerical_only_pipeline(self):
        """Support regression without categorical predictors."""
        features = ("flipper_length_mm",)

        model = utils.make_model_pipeline(
            features=features
        )

        model.fit(
            self.df[list(features)],
            self.df[utils.TARGET],
        )

        self.assertIsInstance(
            model.named_steps["model"],
            LinearRegression,
        )

        self.assertEqual(
            model.named_steps["model"].n_features_in_,
            1,
        )

        self.assertNotIn("scaling", model.named_steps)

    def test_scaled_pipeline_training_statistics(self):
        """Fit scaling statistics on training observations only."""
        training = self.df.iloc[:24]
        validation = self.df.iloc[24:].copy()

        validation["flipper_length_mm"] += 1000.0

        features = list(utils.BASE_FEATURES)

        model = utils.make_model_pipeline(
            estimator=Ridge(alpha=1.0),
            scale_features=True,
        )

        model.fit(
            training[features],
            training[utils.TARGET],
        )

        preprocessing = model.named_steps["preprocessing"]
        scaler = model.named_steps["scaling"]

        encoded = preprocessing.transform(
            training[features]
        )

        expected_mean = encoded.mean(axis=0)

        np.testing.assert_allclose(
            scaler.mean_,
            expected_mean,
        )

        self.assertEqual(
            int(scaler.n_samples_seen_),
            len(training),
        )

        before = scaler.mean_.copy()

        predictions = model.predict(
            validation[features]
        )

        self.assertTrue(np.isfinite(predictions).all())

        np.testing.assert_array_equal(
            before,
            scaler.mean_,
        )

    def test_unknown_category(self):
        """Handle unseen categories without refitting."""
        features = list(utils.BASE_FEATURES)

        model = utils.make_model_pipeline()

        model.fit(
            self.df[features],
            self.df[utils.TARGET],
        )

        unseen = self.df.iloc[:1].copy()
        unseen.loc[unseen.index[0], "species"] = "UNKNOWN"

        result = model.predict(unseen[features])

        self.assertEqual(len(result), 1)
        self.assertTrue(np.isfinite(result).all())

        encoder = model.named_steps[
            "preprocessing"
        ].named_transformers_["categorical"]

        self.assertEqual(
            encoder.handle_unknown,
            "ignore",
        )

        self.assertNotIn(
            "UNKNOWN",
            encoder.categories_[0],
        )

    def test_cv_fold_metrics(self):
        """Compare CV metrics with direct fold evaluation."""
        scores = utils.evaluate_cv(
            self.df,
            estimator=Ridge(alpha=1.0),
            scale_features=True,
        )

        self.assertEqual(len(scores), 5)
        self.assertEqual(scores["validation_rows"].sum(), 30)
        self.assertTrue((scores["encoded_columns"] == 8).all())

        features = list(utils.BASE_FEATURES)

        for index, (train, valid) in enumerate(
            utils.make_cv().split(self.df)
        ):
            model = utils.make_model_pipeline(
                estimator=Ridge(alpha=1.0),
                scale_features=True,
            )

            model.fit(
                self.df.iloc[train][features],
                self.df.iloc[train][utils.TARGET],
            )

            actual = self.df.iloc[valid][utils.TARGET]

            predicted = model.predict(
                self.df.iloc[valid][features]
            )

            self.assertAlmostEqual(
                scores.iloc[index]["validation_r2"],
                r2_score(actual, predicted),
                places=10,
            )

            self.assertAlmostEqual(
                scores.iloc[index]["validation_mae_g"],
                mean_absolute_error(actual, predicted),
                places=10,
            )

    def test_residual_arithmetic(self):
        """Verify signed residual and absolute error calculations."""
        actual = self.df[utils.TARGET].to_numpy()
        predicted = actual + 100.0

        frame = diagnostics.build_residual_frame(
            self.df,
            predicted,
        )

        np.testing.assert_allclose(
            frame["residual_g"],
            -100.0,
        )

        np.testing.assert_allclose(
            frame["absolute_error_g"],
            100.0,
        )

        summary = diagnostics.summarise_residuals(frame)

        self.assertAlmostEqual(summary["mean_residual_g"], -100.0)
        self.assertAlmostEqual(summary["mae_g"], 100.0)
        self.assertAlmostEqual(summary["rmse_g"], 100.0)

    def test_invalid_residual_predictions(self):
        """Reject incorrect or non-finite prediction arrays."""
        invalid_predictions = (
            np.zeros(29),
            np.full(30, np.nan),
        )

        for prediction in invalid_predictions:
            with self.subTest(shape=prediction.shape):
                with self.assertRaises(ValueError):
                    diagnostics.build_residual_frame(
                        self.df,
                        prediction,
                    )

    def test_worst_prediction_order(self):
        """Rank absolute prediction errors deterministically."""
        actual = self.df[utils.TARGET].to_numpy()
        predicted = actual.copy()

        predicted[:4] += np.array(
            [100.0, -100.0, 200.0, 300.0]
        )

        frame = diagnostics.build_residual_frame(
            self.df,
            predicted,
        )

        worst = diagnostics.find_worst_predictions(
            frame,
            n=3,
        )

        self.assertEqual(
            worst[utils.ROW_ID].tolist(),
            [3, 2, 0],
        )

    def test_group_statistics(self):
        """Verify group coverage and error calculations."""
        actual = self.df[utils.TARGET].to_numpy()

        predicted = actual + np.arange(
            len(self.df),
            dtype=float,
        )

        frame = diagnostics.build_residual_frame(
            self.df,
            predicted,
        )

        groups = diagnostics.analyse_group_residuals(frame)

        for feature in ("species", "sex"):
            selected = groups.loc[
                groups["group_feature"] == feature
            ]

            self.assertEqual(
                selected["observations"].sum(),
                len(self.df),
            )

            for row in selected.itertuples(index=False):
                subset = frame.loc[
                    frame[feature] == row.group_value
                ]

                self.assertEqual(
                    row.observations,
                    len(subset),
                )

                self.assertAlmostEqual(
                    row.mean_residual_g,
                    subset["residual_g"].mean(),
                )

                self.assertAlmostEqual(
                    row.mean_absolute_error_g,
                    subset["absolute_error_g"].mean(),
                )

    def test_oof_alignment(self):
        """Verify out-of-fold prediction and fold alignment."""
        residuals = diagnostics.generate_oof_residuals(
            self.df
        )

        self.assertEqual(len(residuals), len(self.df))

        np.testing.assert_array_equal(
            residuals[utils.ROW_ID],
            self.df[utils.ROW_ID],
        )

        expected_folds = np.zeros(
            len(self.df),
            dtype=int,
        )

        for fold, (_, valid) in enumerate(
            utils.make_cv().split(self.df),
            start=1,
        ):
            expected_folds[valid] = fold

        np.testing.assert_array_equal(
            residuals["validation_fold"],
            expected_folds,
        )

    def test_ablation_summary(self):
        """Verify cumulative feature counts and metric differences."""
        with redirect_stdout(io.StringIO()):
            summary, scores = ablation.evaluate_ablation(
                self.df
            )

        self.assertEqual(len(summary), 5)
        self.assertEqual(len(scores), 25)

        self.assertEqual(
            summary["raw_columns"].tolist(),
            [1, 3, 4, 5, 6],
        )

        self.assertEqual(
            summary["encoded_columns"].tolist(),
            [1, 3, 6, 8, 11],
        )

        for index, row in summary.iterrows():
            selected = scores.loc[
                scores["model_id"] == row["model_id"]
            ]

            self.assertEqual(len(selected), 5)

            self.assertAlmostEqual(
                row["mean_r2"],
                selected["validation_r2"].mean(),
            )

            self.assertAlmostEqual(
                row["mean_mae_g"],
                selected["validation_mae_g"].mean(),
            )

            if index > 0:
                previous = summary.iloc[index - 1]

                self.assertAlmostEqual(
                    row["delta_r2"],
                    row["mean_r2"] - previous["mean_r2"],
                )

                self.assertAlmostEqual(
                    row["delta_mae_g"],
                    row["mean_mae_g"] - previous["mean_mae_g"],
                )

    def test_island_crosstab(self):
        """Verify island/species cross-tabulation coverage."""
        result = ablation.analyse_island_species_redundancy(
            self.df
        )

        self.assertEqual(
            int(result.to_numpy().sum()),
            len(self.df),
        )

        pd.testing.assert_frame_equal(
            result,
            pd.crosstab(
                self.df["island"],
                self.df["species"],
            ),
        )

    def test_ridge_configurations(self):
        """Verify all regression configurations and alpha values."""
        configs = regularization.make_configurations()

        self.assertEqual(len(configs), 6)

        self.assertEqual(
            [item[0] for item in configs],
            ["OLS", "OLS-S", "R1", "R2", "R3", "R4"],
        )

        self.assertFalse(configs[0][3])
        self.assertTrue(configs[1][3])

        self.assertIsInstance(
            configs[0][1],
            LinearRegression,
        )

        for configuration, alpha in zip(
            configs[2:],
            (0.1, 1.0, 10.0, 100.0),
            strict=True,
        ):
            _, estimator, recorded_alpha, scale = configuration

            self.assertIsInstance(estimator, Ridge)
            self.assertEqual(estimator.alpha, alpha)
            self.assertEqual(recorded_alpha, alpha)
            self.assertTrue(scale)

    def test_ridge_cv_comparison(self):
        """Compare Ridge models using synthetic CV evidence."""
        reference = utils.evaluate_cv(self.df)

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "synthetic_cv.csv"

            reference.to_csv(
                path,
                index=False,
                float_format="%.10f",
            )

            with (
                patch.object(
                    regularization,
                    "TASK_B_PATH",
                    path,
                ),
                redirect_stdout(io.StringIO()),
            ):
                summary, scores = (
                    regularization.evaluate_regularization(
                        self.df
                    )
                )

        self.assertEqual(len(summary), 6)
        self.assertEqual(len(scores), 30)

        baseline = summary.iloc[0]

        for row in summary.itertuples(index=False):
            selected = scores.loc[
                scores["model_id"] == row.model_id
            ]

            self.assertEqual(len(selected), 5)

            self.assertAlmostEqual(
                row.mean_mae_g,
                selected["validation_mae_g"].mean(),
            )

            self.assertAlmostEqual(
                row.delta_mae_vs_ols_g,
                row.mean_mae_g - baseline["mean_mae_g"],
            )

    def test_split_instability(self):
        """Verify five reproducible random-split experiments."""
        with redirect_stdout(io.StringIO()):
            first = split_instability.evaluate_splits(
                self.df
            )

            second = split_instability.evaluate_splits(
                self.df
            )

        self.assertEqual(len(first), 5)

        self.assertEqual(
            first["random_state"].tolist(),
            [0, 1, 42, 7, 2024],
        )

        self.assertTrue(
            (first["training_rows"] == 24).all()
        )

        self.assertTrue(
            (first["testing_rows"] == 6).all()
        )

        pd.testing.assert_frame_equal(first, second)


class TestTrainingIntegrity(unittest.TestCase):
    """Verify training artifacts using temporary synthetic files."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)

        self.root = Path(temporary.name)

        self.training = make_synthetic_partition(
            start_id=0,
            rows=24,
        )

        self.train_path = self.root / "training.csv"
        self.manifest_path = self.root / "manifest.json"

        # Deliberately do not create a test CSV.
        self.test_path = self.root / "not_accessed.csv"

        content = self.training.to_csv(
            index=False
        ).encode("utf-8")

        self.train_path.write_bytes(content)

        self.manifest = {
            "holdout_random_state": utils.HOLDOUT_RANDOM_STATE,
            "test_size": utils.TEST_SIZE,
            "required_columns": list(utils.REQUIRED_COLUMNS),
            "row_identifier": utils.ROW_ID,
            "training_rows": 24,
            "test_rows": 6,
            "eligible_rows": 30,
            "training_sha256": utils.sha256_bytes(content),
        }

        self.write_manifest(self.manifest)

        for name, value in (
            ("TRAIN_PATH", self.train_path),
            ("MANIFEST_PATH", self.manifest_path),
            ("TEST_PATH", self.test_path),
        ):
            patcher = patch.object(utils, name, value)

            patcher.start()
            self.addCleanup(patcher.stop)

    def write_manifest(self, manifest):
        self.manifest_path.write_text(
            json.dumps(manifest),
            encoding="utf-8",
        )

    def test_manifest_accepted(self):
        """Accept a consistent partition manifest."""
        self.assertEqual(
            utils.read_partition_manifest(),
            self.manifest,
        )

    def test_invalid_manifest_fields(self):
        """Reject incorrect manifest configuration values."""
        invalid_fields = (
            ("holdout_random_state", 999),
            ("test_size", 0.5),
            ("required_columns", []),
            ("row_identifier", "incorrect_id"),
            ("eligible_rows", 999),
        )

        for field, value in invalid_fields:
            with self.subTest(field=field):
                modified = copy.deepcopy(self.manifest)
                modified[field] = value

                self.write_manifest(modified)

                with self.assertRaises(ValueError):
                    utils.read_partition_manifest()

    def test_load_training_partition(self):
        """Load verified training data without a test CSV."""
        data = utils.load_training_data()

        pd.testing.assert_frame_equal(
            data,
            self.training,
        )

        self.assertFalse(self.test_path.exists())

    def test_modified_training_partition(self):
        """Reject training data with an incorrect checksum."""
        self.train_path.write_bytes(
            b"modified synthetic training data\n"
        )

        with self.assertRaisesRegex(
            ValueError,
            "Training partition checksum mismatch",
        ):
            utils.load_training_data()


if __name__ == "__main__":
    unittest.main(verbosity=2)

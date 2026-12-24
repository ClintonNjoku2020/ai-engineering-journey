"""Automated validation tests for Session 10 modelling experiments."""

import unittest

import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score

from train_model import (
    FEATURES,
    FORBIDDEN_FEATURES,
    TARGET,
    load_dataset,
    split_data,
)

from baseline_evaluation import training_mean_predictions

from overfitting_experiment import (
    FEATURE,
    SMALL_SAMPLE_SIZE,
    evaluate_polynomial,
)

from feature_comparison import (
    ALL_ELIGIBLE_FEATURES,
    FEATURE_GROUPS,
    ISLAND_COLUMNS,
    evaluate_features,
)


class TestFirstModel(unittest.TestCase):
    """Validate data preparation, modelling and evaluation."""

    @classmethod
    def setUpClass(cls):
        """Load the dataset and create the reference partition."""

        cls.df = load_dataset()

        (
            cls.X_train,
            cls.X_test,
            cls.y_train,
            cls.y_test,
        ) = split_data(cls.df)

    def test_dataset_integrity(self):
        self.assertEqual(self.df.shape, (342, 15))
        self.assertEqual(self.df.duplicated().sum(), 0)
        self.assertEqual(self.df[TARGET].isna().sum(), 0)

    def test_split_sizes(self):
        self.assertEqual(len(self.X_train), 273)
        self.assertEqual(len(self.X_test), 69)
        self.assertEqual(len(self.y_train), 273)
        self.assertEqual(len(self.y_test), 69)

    def test_split_disjointness(self):
        self.assertTrue(
            set(self.X_train.index).isdisjoint(
                self.X_test.index
            )
        )

    def test_feature_target_alignment(self):
        self.assertTrue(
            self.X_train.index.equals(self.y_train.index)
        )
        self.assertTrue(
            self.X_test.index.equals(self.y_test.index)
        )

    def test_split_reproducibility(self):
        repeated = split_data(self.df)

        original = (
            self.X_train,
            self.X_test,
            self.y_train,
            self.y_test,
        )

        for first, second in zip(original, repeated):
            self.assertTrue(first.equals(second))

    def test_target_leakage_rejected(self):
        for feature in FORBIDDEN_FEATURES:
            with self.subTest(feature=feature):
                with self.assertRaisesRegex(
                    ValueError,
                    "Target leakage",
                ):
                    split_data(
                        self.df,
                        features=(feature,),
                    )

    def test_missing_column_rejected(self):
        incomplete = self.df.drop(columns=[FEATURES[0]])

        with self.assertRaisesRegex(
            ValueError,
            "Missing required columns",
        ):
            split_data(incomplete)

    def test_missing_predictor_rejected(self):
        incomplete = self.df.copy()

        incomplete.loc[
            incomplete.index[0],
            FEATURES[0],
        ] = np.nan

        with self.assertRaisesRegex(
            ValueError,
            "Missing values",
        ):
            split_data(incomplete)

    def test_non_finite_predictor_rejected(self):
        invalid = self.df.copy()

        invalid.loc[
            invalid.index[0],
            FEATURES[0],
        ] = np.inf

        with self.assertRaisesRegex(
            ValueError,
            "Non-finite values",
        ):
            split_data(invalid)

    def test_training_mean_baseline(self):
        predictions = training_mean_predictions(
            self.y_train,
            len(self.y_test),
        )

        self.assertEqual(
            len(predictions),
            len(self.y_test),
        )

        np.testing.assert_allclose(
            predictions,
            float(self.y_train.mean()),
        )

    def test_regression_prediction_integrity(self):
        model = LinearRegression().fit(
            self.X_train,
            self.y_train,
        )

        predictions = model.predict(self.X_test)

        self.assertEqual(len(predictions), 69)
        self.assertTrue(np.isfinite(predictions).all())
        self.assertTrue(np.isfinite(model.coef_).all())

    def test_model_beats_baseline_on_reference_split(self):
        model = LinearRegression().fit(
            self.X_train,
            self.y_train,
        )

        predictions = model.predict(self.X_test)

        baseline = training_mean_predictions(
            self.y_train,
            len(self.y_test),
        )

        self.assertLess(
            mean_absolute_error(self.y_test, predictions),
            mean_absolute_error(self.y_test, baseline),
        )

        self.assertGreater(
            r2_score(self.y_test, predictions),
            r2_score(self.y_test, baseline),
        )

    def test_reference_model_metrics(self):
        model = LinearRegression().fit(
            self.X_train,
            self.y_train,
        )

        predictions = model.predict(self.X_test)

        self.assertAlmostEqual(
            mean_absolute_error(self.y_test, predictions),
            310.55,
            delta=0.02,
        )

        self.assertAlmostEqual(
            r2_score(self.y_test, predictions),
            0.7878,
            delta=0.0001,
        )

    def test_feature_groups(self):
        one = set(FEATURE_GROUPS["One feature"])
        three = set(FEATURE_GROUPS["Three features"])
        all_features = set(ALL_ELIGIBLE_FEATURES)

        self.assertEqual(len(one), 1)
        self.assertEqual(len(three), 3)
        self.assertEqual(len(all_features), 6)

        self.assertTrue(one < three < all_features)
        self.assertTrue(
            all_features.isdisjoint(FORBIDDEN_FEATURES)
        )

    def test_island_indicators(self):
        indicators = self.df[list(ISLAND_COLUMNS)]

        self.assertTrue(
            indicators.isin([0, 1]).all().all()
        )

        self.assertTrue(
            indicators.sum(axis=1).eq(1).all()
        )

    def test_feature_comparison_partition(self):
        X_train, X_test, y_train, y_test = split_data(
            self.df,
            features=ALL_ELIGIBLE_FEATURES,
        )

        self.assertTrue(
            X_train.index.equals(self.X_train.index)
        )

        self.assertTrue(
            X_test.index.equals(self.X_test.index)
        )

        self.assertTrue(y_train.equals(self.y_train))
        self.assertTrue(y_test.equals(self.y_test))

    def test_feature_comparison_reference_results(self):
        X_train, X_test, y_train, y_test = split_data(
            self.df,
            features=ALL_ELIGIBLE_FEATURES,
        )

        expected_mae = {
            "One feature": 315.86,
            "Three features": 310.55,
            "All eligible features": 274.29,
        }

        for name, features in FEATURE_GROUPS.items():
            with self.subTest(model=name):
                result = evaluate_features(
                    name,
                    features,
                    X_train,
                    X_test,
                    y_train,
                    y_test,
                )

                self.assertAlmostEqual(
                    result["test_mae"],
                    expected_mae[name],
                    delta=0.05,
                )

    def test_overfitting_demonstration(self):
        small_X = self.X_train[[FEATURE]].iloc[
            :SMALL_SAMPLE_SIZE
        ]

        small_y = self.y_train.iloc[:SMALL_SAMPLE_SIZE]

        test_X = self.X_test[[FEATURE]]

        simple = evaluate_polynomial(
            1,
            small_X,
            small_y,
            test_X,
            self.y_test,
        )

        complex_model = evaluate_polynomial(
            9,
            small_X,
            small_y,
            test_X,
            self.y_test,
        )

        self.assertGreater(
            complex_model["train_r2"],
            simple["train_r2"],
        )

        self.assertLess(
            complex_model["test_r2"],
            simple["test_r2"],
        )

        self.assertGreater(
            complex_model["test_mae"],
            simple["test_mae"],
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
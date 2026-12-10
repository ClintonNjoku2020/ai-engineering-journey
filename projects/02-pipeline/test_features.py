
"""Automated tests for Session 9 feature engineering."""

import unittest
import tempfile

from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

from config import INPUT_PATH

from cleaning import (
    load_data,
    validate_data,
    clean_data,
)

from features import (
    add_features,
    engineer_features,
)


NEW_FEATURES = [
    "bill_ratio",
    "is_male",
    "island_Biscoe",
    "island_Dream",
    "island_Torgersen",
    "mass_band",
]

ISLAND_COLUMNS = [
    "island_Biscoe",
    "island_Dream",
    "island_Torgersen",
]

MASS_LABELS = [
    "light",
    "medium",
    "heavy",
    "very heavy",
]


class TestFeatureCalculations(unittest.TestCase):
    """Test derived, binary, one-hot and binned features."""

    def setUp(self):
        self.df = pd.DataFrame({
            "species": [
                "Adelie",
                "Chinstrap",
                "Gentoo",
            ],
            "island": [
                "Torgersen",
                "Dream",
                "Biscoe",
            ],
            "bill_length_mm": [
                40.0,
                45.0,
                50.0,
            ],
            "bill_depth_mm": [
                20.0,
                15.0,
                12.5,
            ],
            "flipper_length_mm": [
                180.0,
                200.0,
                220.0,
            ],
            "body_mass_g": [
                3500.0,
                4500.0,
                6000.0,
            ],
            "sex": [
                "MALE",
                "FEMALE",
                None,
            ],
        })

    def test_bill_ratio(self):
        """Bill ratios must match known calculations."""
        result = engineer_features(self.df)

        np.testing.assert_allclose(
            result["bill_ratio"].to_numpy(),
            [2.0, 3.0, 4.0],
        )

    def test_binary_encoding(self):
        """Male and female must map to 1 and 0."""
        result = engineer_features(self.df)

        self.assertEqual(result["is_male"].iloc[0], 1)
        self.assertEqual(result["is_male"].iloc[1], 0)

    def test_missing_sex_preserved(self):
        """Unknown sex must remain missing."""
        result = engineer_features(self.df)

        self.assertTrue(
            pd.isna(result["is_male"].iloc[2])
        )

        self.assertEqual(
            result["is_male"].isna().sum(),
            1,
        )

    def test_binary_nullable_dtype(self):
        """Binary encoding must use nullable Int64."""
        result = engineer_features(self.df)

        self.assertEqual(
            str(result["is_male"].dtype),
            "Int64",
        )

    def test_one_hot_encoding(self):
        """Each island must have the correct indicator."""
        result = engineer_features(self.df)

        expected = np.array([
            [0, 0, 1],
            [0, 1, 0],
            [1, 0, 0],
        ])

        np.testing.assert_array_equal(
            result[ISLAND_COLUMNS].to_numpy(),
            expected,
        )

    def test_one_hot_row_sums(self):
        """Exactly one island indicator must be active."""
        result = engineer_features(self.df)

        self.assertTrue(
            (result[ISLAND_COLUMNS].sum(axis=1) == 1)
            .all()
        )

    def test_mass_band_boundaries(self):
        """Fixed bin boundaries must be inclusive on the right."""
        masses = [
            1.0,
            3500.0,
            3501.0,
            4500.0,
            4501.0,
            5500.0,
            5501.0,
            10000.0,
        ]

        df = pd.concat(
            [self.df.iloc[[0]]] * len(masses),
            ignore_index=True,
        )

        df["body_mass_g"] = masses

        result = engineer_features(df)

        expected = [
            "light",
            "light",
            "medium",
            "medium",
            "heavy",
            "heavy",
            "very heavy",
            "very heavy",
        ]

        self.assertEqual(
            result["mass_band"].tolist(),
            expected,
        )

    def test_ordered_mass_band(self):
        """Mass bands must preserve their natural order."""
        result = engineer_features(self.df)

        self.assertEqual(
            str(result["mass_band"].dtype),
            "category",
        )

        self.assertTrue(
            result["mass_band"].cat.ordered
        )

        self.assertEqual(
            result["mass_band"].cat.categories.tolist(),
            MASS_LABELS,
        )


class TestInvalidInputs(unittest.TestCase):
    """Verify defensive input validation."""

    def setUp(self):
        self.df = pd.DataFrame({
            "body_mass_g": [3750.0],
            "flipper_length_mm": [181.0],
            "bill_length_mm": [39.1],
            "bill_depth_mm": [18.7],
            "sex": ["MALE"],
            "island": ["Torgersen"],
        })

    def test_missing_required_column(self):
        df = self.df.drop(columns=["bill_depth_mm"])

        with self.assertRaisesRegex(
            ValueError,
            "Missing columns required",
        ):
            engineer_features(df)

    def test_non_numeric_measurement(self):
        df = self.df.copy()

        df["bill_length_mm"] = ["invalid"]

        with self.assertRaisesRegex(
            ValueError,
            "non-numeric",
        ):
            engineer_features(df)

    def test_zero_denominator(self):
        df = self.df.copy()

        df["bill_depth_mm"] = 0.0

        with self.assertRaisesRegex(
            ValueError,
            "non-positive",
        ):
            engineer_features(df)

    def test_negative_measurement(self):
        df = self.df.copy()

        df["body_mass_g"] = -100.0

        with self.assertRaisesRegex(
            ValueError,
            "non-positive",
        ):
            engineer_features(df)

    def test_missing_measurement(self):
        df = self.df.copy()

        df["bill_length_mm"] = np.nan

        with self.assertRaisesRegex(
            ValueError,
            "missing or infinite",
        ):
            engineer_features(df)

    def test_infinite_measurement(self):
        df = self.df.copy()

        df["flipper_length_mm"] = np.inf

        with self.assertRaisesRegex(
            ValueError,
            "missing or infinite",
        ):
            engineer_features(df)

    def test_invalid_sex_category(self):
        df = self.df.copy()

        df["sex"] = "unsupported"

        with self.assertRaisesRegex(
            ValueError,
            "Unsupported sex categories",
        ):
            engineer_features(df)

    def test_invalid_island_category(self):
        df = self.df.copy()

        df["island"] = "Unknown Island"

        with self.assertRaisesRegex(
            ValueError,
            "Unsupported island categories",
        ):
            engineer_features(df)

    def test_missing_island(self):
        df = self.df.copy()

        df["island"] = None

        with self.assertRaisesRegex(
            ValueError,
            "Island contains missing values",
        ):
            engineer_features(df)

    def test_mass_outside_bin_range(self):
        df = self.df.copy()

        df["body_mass_g"] = 10001.0

        with self.assertRaisesRegex(
            ValueError,
            "outside the supported bin boundaries",
        ):
            engineer_features(df)


class TestFunctionBehaviour(unittest.TestCase):
    """Test reliability and deterministic transformations."""

    def setUp(self):
        self.df = pd.DataFrame({
            "species": ["Adelie", "Gentoo"],
            "body_mass_g": [3750.0, 5500.0],
            "flipper_length_mm": [181.0, 220.0],
            "bill_length_mm": [39.1, 50.0],
            "bill_depth_mm": [18.7, 15.0],
            "sex": ["MALE", "FEMALE"],
            "island": ["Torgersen", "Biscoe"],
        })

    def test_original_dataframe_unchanged(self):
        original = self.df.copy(deep=True)

        engineer_features(self.df)

        pd.testing.assert_frame_equal(
            self.df,
            original,
        )

    def test_row_count_preserved(self):
        result = engineer_features(self.df)

        self.assertEqual(
            len(result),
            len(self.df),
        )

    def test_expected_feature_schema(self):
        result = engineer_features(self.df)

        self.assertEqual(
            result.columns.tolist(),
            self.df.columns.tolist() + NEW_FEATURES,
        )

    def test_target_independence(self):
        """Features must not require the target variable."""
        with_target = engineer_features(self.df)

        without_target = engineer_features(
            self.df.drop(columns=["species"])
        )

        pd.testing.assert_frame_equal(
            with_target[NEW_FEATURES],
            without_target[NEW_FEATURES],
        )

    def test_consistent_category_schema(self):
        """Absent categories must retain their columns."""
        subset = self.df.iloc[[0]].copy()

        result = engineer_features(subset)

        self.assertEqual(
            result[ISLAND_COLUMNS].columns.tolist(),
            ISLAND_COLUMNS,
        )

        self.assertEqual(
            result["island_Biscoe"].iloc[0],
            0,
        )

        self.assertEqual(
            result["island_Dream"].iloc[0],
            0,
        )

    def test_deterministic_subset_transformation(self):
        """A row must produce the same features independently."""
        full_result = engineer_features(self.df)

        subset_result = engineer_features(
            self.df.iloc[[0]].copy()
        )

        pd.testing.assert_frame_equal(
            full_result.iloc[[0]][NEW_FEATURES],
            subset_result[NEW_FEATURES],
        )


class TestRealPenguinsDataset(unittest.TestCase):
    """Validate features against the actual project dataset."""

    @classmethod
    def setUpClass(cls):
        raw_df = load_data(INPUT_PATH)

        cleaned_df = clean_data(
            validate_data(raw_df)
        )

        featured_df = add_features(cleaned_df)

        cls.result = engineer_features(featured_df)

    def test_engineered_dataset_shape(self):
        self.assertEqual(
            self.result.shape,
            (342, 15),
        )

    def test_real_binary_distribution(self):
        self.assertEqual(
            int((self.result["is_male"] == 1).sum()),
            168,
        )

        self.assertEqual(
            int((self.result["is_male"] == 0).sum()),
            165,
        )

        self.assertEqual(
            int(self.result["is_male"].isna().sum()),
            9,
        )

    def test_real_mass_band_distribution(self):
        expected = {
            "light": 78,
            "medium": 149,
            "heavy": 87,
            "very heavy": 28,
        }

        actual = (
            self.result["mass_band"]
            .value_counts()
            .to_dict()
        )

        self.assertEqual(actual, expected)


class TestPipelineIntegration(unittest.TestCase):
    """Verify pipeline integration using temporary outputs."""

    def test_penguins_engineered_export(self):
        from pipeline import run_pipeline

        with tempfile.TemporaryDirectory() as temp_dir:
            output_dir = Path(temp_dir)

            summary_path = (
                output_dir / "species_summary.csv"
            )

            engineered_path = (
                output_dir / "penguins_engineered.csv"
            )

            with (
                patch(
                    "pipeline.OUTPUT_PATH",
                    summary_path,
                ),
                patch(
                    "pipeline.ENGINEERED_OUTPUT_PATH",
                    engineered_path,
                ),
            ):
                run_pipeline()

            self.assertTrue(engineered_path.exists())

            saved_df = pd.read_csv(engineered_path)

            self.assertEqual(
                saved_df.shape,
                (342, 15),
            )

    def test_penguins_summary_preserved(self):
        from pipeline import run_pipeline
        from features import summarise

        raw_df = load_data(INPUT_PATH)

        cleaned_df = clean_data(
            validate_data(raw_df)
        )

        expected = summarise(
            add_features(cleaned_df)
        )

        with tempfile.TemporaryDirectory() as temp_dir:
            output_dir = Path(temp_dir)

            with (
                patch(
                    "pipeline.OUTPUT_PATH",
                    output_dir / "summary.csv",
                ),
                patch(
                    "pipeline.ENGINEERED_OUTPUT_PATH",
                    output_dir / "engineered.csv",
                ),
            ):
                actual = run_pipeline()

            pd.testing.assert_frame_equal(
                actual,
                expected,
            )

    def test_pipeline_return_type(self):
        from pipeline import run_pipeline

        with tempfile.TemporaryDirectory() as temp_dir:
            output_dir = Path(temp_dir)

            with (
                patch(
                    "pipeline.OUTPUT_PATH",
                    output_dir / "summary.csv",
                ),
                patch(
                    "pipeline.ENGINEERED_OUTPUT_PATH",
                    output_dir / "engineered.csv",
                ),
            ):
                summary = run_pipeline()

            self.assertIsInstance(
                summary,
                pd.DataFrame,
            )

            self.assertEqual(len(summary), 3)

            self.assertEqual(
                int(summary["count"].sum()),
                342,
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)

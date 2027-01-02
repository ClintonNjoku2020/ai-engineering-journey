"""Session 11: Shared evaluation configuration and utilities."""

import hashlib
import json
from io import BytesIO
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import KFold, cross_validate
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from train_model import DATA_PATH, FEATURES, TARGET


PROJECT_DIR = Path(__file__).resolve().parent
REPO_ROOT = PROJECT_DIR.parents[1]

EVALUATION_DIR = PROJECT_DIR / ".evaluation_data"
OUTPUT_DIR = PROJECT_DIR / "output"

TRAIN_PATH = EVALUATION_DIR / "training.csv"
TEST_PATH = EVALUATION_DIR / "held_out_test.csv"

MANIFEST_PATH = OUTPUT_DIR / "evaluation_partition_manifest.json"

ROW_ID = "source_row_id"

HOLDOUT_RANDOM_STATE = 11
TEST_SIZE = 0.2

CV_RANDOM_STATE = 42
CV_FOLDS = 5

NUMERICAL_FEATURES = FEATURES

BASE_CATEGORICAL_FEATURES = (
    "species",
    "sex",
)

ABLATION_CATEGORICAL_FEATURES = (
    "island",
)

BASE_FEATURES = (
    NUMERICAL_FEATURES
    + BASE_CATEGORICAL_FEATURES
)

ALL_FEATURES = (
    BASE_FEATURES
    + ABLATION_CATEGORICAL_FEATURES
)

REQUIRED_COLUMNS = ALL_FEATURES + (TARGET,)


def sha256_bytes(content):
    """Return the SHA-256 checksum of a byte sequence."""

    return hashlib.sha256(content).hexdigest()


def sha256_file(path):
    """Return the SHA-256 checksum of a file."""

    return sha256_bytes(Path(path).read_bytes())


def read_partition_manifest():
    """Load and validate the frozen partition configuration."""

    manifest = json.loads(
        MANIFEST_PATH.read_text(encoding="utf-8")
    )

    if manifest["holdout_random_state"] != HOLDOUT_RANDOM_STATE:
        raise ValueError("Holdout random state mismatch.")

    if manifest["test_size"] != TEST_SIZE:
        raise ValueError("Holdout proportion mismatch.")

    if manifest["required_columns"] != list(REQUIRED_COLUMNS):
        raise ValueError("Evaluation feature configuration mismatch.")

    if manifest["row_identifier"] != ROW_ID:
        raise ValueError("Row identifier mismatch.")

    if (
        manifest["training_rows"] + manifest["test_rows"]
        != manifest["eligible_rows"]
    ):
        raise ValueError("Manifest partition count mismatch.")

    return manifest


def validate_partition_frame(df, expected_rows):
    """Validate a prepared evaluation partition."""

    expected_columns = [ROW_ID] + list(REQUIRED_COLUMNS)

    if list(df.columns) != expected_columns:
        raise ValueError("Unexpected evaluation partition columns.")

    if len(df) != expected_rows:
        raise ValueError("Evaluation partition row count mismatch.")

    if df.isna().any().any():
        raise ValueError("Missing values in evaluation partition.")

    if not df[ROW_ID].is_unique:
        raise ValueError("Duplicate source row identifiers.")

    if not pd.api.types.is_integer_dtype(df[ROW_ID]):
        raise ValueError("Source row identifiers must be integers.")

    if (df[ROW_ID] < 0).any():
        raise ValueError("Negative source row identifiers.")

    numeric_columns = list(NUMERICAL_FEATURES) + [TARGET]

    if not np.isfinite(
        df[numeric_columns].to_numpy(dtype=float)
    ).all():
        raise ValueError("Non-finite numerical values detected.")


def load_training_data():
    """Load only the verified training partition."""

    manifest = read_partition_manifest()

    training_bytes = TRAIN_PATH.read_bytes()

    if sha256_bytes(training_bytes) != manifest["training_sha256"]:
        raise ValueError("Training partition checksum mismatch.")

    df = pd.read_csv(BytesIO(training_bytes))

    validate_partition_frame(
        df,
        manifest["training_rows"],
    )

    return df


def validate_features(features):
    """Enforce the explicit predictor allowlist."""

    features = tuple(features)

    if not features:
        raise ValueError("At least one predictor is required.")

    if len(set(features)) != len(features):
        raise ValueError("Duplicate predictors are not permitted.")

    invalid = set(features) - set(ALL_FEATURES)

    if invalid:
        raise ValueError(
            f"Unapproved predictors: {sorted(invalid)}"
        )

    return features


def make_model_pipeline(
    features=BASE_FEATURES,
    estimator=None,
    scale_features=False,
):
    """Build a fold-safe preprocessing and regression pipeline."""

    features = validate_features(features)

    numerical = [
        feature
        for feature in features
        if feature in NUMERICAL_FEATURES
    ]

    categorical = [
        feature
        for feature in features
        if feature not in NUMERICAL_FEATURES
    ]

    transformers = []

    if numerical:
        transformers.append(
            ("numerical", "passthrough", numerical)
        )

    if categorical:
        transformers.append(
            (
                "categorical",
                OneHotEncoder(
                    handle_unknown="ignore",
                    sparse_output=False,
                ),
                categorical,
            )
        )

    preprocessing = ColumnTransformer(
        transformers=transformers,
        remainder="drop",
    )

    if estimator is None:
        estimator = LinearRegression()

    steps = [
        ("preprocessing", preprocessing),
    ]

    if scale_features:
        steps.append(
            ("scaling", StandardScaler())
        )

    steps.append(
        ("model", estimator)
    )

    return Pipeline(steps)


def make_cv():
    """Construct the shared reproducible cross-validation strategy."""

    return KFold(
        n_splits=CV_FOLDS,
        shuffle=True,
        random_state=CV_RANDOM_STATE,
    )


def evaluate_cv(
    df,
    features=BASE_FEATURES,
    estimator=None,
    scale_features=False,
):
    """Evaluate a model using identical training-only CV folds."""

    features = validate_features(features)

    X = df[list(features)]
    y = df[TARGET]

    splits = list(make_cv().split(X, y))

    validation_positions = []

    for train_idx, validation_idx in splits:
        if not set(train_idx).isdisjoint(validation_idx):
            raise ValueError("Cross-validation folds overlap.")

        validation_positions.extend(validation_idx.tolist())

    if sorted(validation_positions) != list(range(len(X))):
        raise ValueError("Incomplete cross-validation coverage.")

    pipeline = make_model_pipeline(
        features=features,
        estimator=estimator,
        scale_features=scale_features,
    )

    scores = cross_validate(
        pipeline,
        X,
        y,
        cv=splits,
        scoring={
            "r2": "r2",
            "mae": "neg_mean_absolute_error",
        },
        return_estimator=True,
        error_score="raise",
    )

    results = []

    for index, (train_idx, validation_idx) in enumerate(splits):

        fitted_pipeline = scores["estimator"][index]

        encoded_columns = len(
            fitted_pipeline.named_steps[
                "preprocessing"
            ].get_feature_names_out()
        )

        results.append(
            {
                "fold": index + 1,
                "training_rows": len(train_idx),
                "validation_rows": len(validation_idx),
                "encoded_columns": encoded_columns,
                "validation_r2": scores["test_r2"][index],
                "validation_mae_g": -scores["test_mae"][index],
            }
        )

    return pd.DataFrame(results)

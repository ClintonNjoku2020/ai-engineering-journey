"""Session 10: Train a leakage-safe linear regression model."""

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split


DATA_PATH = (
    Path(__file__).resolve().parents[1]
    / "02-pipeline"
    / "output"
    / "penguins_engineered.csv"
)

# Body mass is a continuous numerical target that we want to
# predict from measurable physical characteristics.
TARGET = "body_mass_g"

FEATURES = (
    "flipper_length_mm",
    "bill_length_mm",
    "bill_depth_mm",
)

FORBIDDEN_FEATURES = {
    TARGET,
    "mass_kg",
    "mass_per_flipper",
    "mass_band",
}

TEST_SIZE = 0.2
RANDOM_STATE = 42


def load_dataset(path=DATA_PATH):
    """Load the engineered dataset from Session 9."""
    return pd.read_csv(path)


def split_data(df, features=FEATURES):
    """Validate predictors and create a reproducible split."""

    features = list(features)

    if FORBIDDEN_FEATURES.intersection(features):
        raise ValueError("Target leakage detected in predictors.")

    required_columns = features + [TARGET]

    missing_columns = set(required_columns) - set(df.columns)

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {sorted(missing_columns)}"
        )

    selected = df[required_columns]

    if selected.isna().any().any():
        raise ValueError("Missing values detected in modelling data.")

    if not np.isfinite(selected.to_numpy(dtype=float)).all():
        raise ValueError("Non-finite values detected.")

    X = df[features]
    y = df[TARGET]

    return train_test_split(
        X,
        y,
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE,
    )


def main():
    """Train and evaluate the linear regression model."""

    print("=" * 60)
    print("SESSION 10 - TASK A: FIRST REGRESSION MODEL")
    print("=" * 60)

    df = load_dataset()

    print(f"\nDataset shape: {df.shape}")
    print(f"Target: {TARGET}")
    print(f"Features: {list(FEATURES)}")

    X_train, X_test, y_train, y_test = split_data(df)

    print("\nTRAIN-TEST SPLIT")
    print(f"Training examples: {len(X_train)}")
    print(f"Testing examples:  {len(X_test)}")
    print(f"Random state:      {RANDOM_STATE}")

    # Verify that the training and test sets do not overlap.
    if not set(X_train.index).isdisjoint(X_test.index):
        raise ValueError("Training and test sets overlap.")

    print("Training/test separation: PASS")

    # Fit the model using training data only.
    model = LinearRegression()
    model.fit(X_train, y_train)

    # Generate predictions for unseen test observations.
    predictions = model.predict(X_test)

    train_r2 = model.score(X_train, y_train)
    test_r2 = r2_score(y_test, predictions)
    test_mae = mean_absolute_error(y_test, predictions)

    print("\nMODEL PERFORMANCE")
    print(f"Training R2: {train_r2:.4f}")
    print(f"Testing R2:  {test_r2:.4f}")
    print(f"Testing MAE: {test_mae:.2f} grams")

    print("\nMODEL COEFFICIENTS")

    for feature, coefficient in zip(FEATURES, model.coef_):
        print(f"{feature:25s}: {coefficient:.4f}")

    print(f"{'Intercept':25s}: {model.intercept_:.4f}")

    flipper_coef = model.coef_[0]
    direction = "increase" if flipper_coef >= 0 else "decrease"

    print("\nCOEFFICIENT INTERPRETATION")
    print(
        "For each additional millimetre of flipper length, "
        f"predicted body mass is estimated to {direction} "
        f"by {abs(flipper_coef):.2f} grams, "
        "holding bill length and bill depth constant."
    )

    print("\nTask A execution completed successfully.")


if __name__ == "__main__":
    main()
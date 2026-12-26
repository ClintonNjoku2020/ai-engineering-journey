"""Session 10: Evaluate the contribution of additional predictors."""

from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score

from train_model import FEATURES, load_dataset, split_data


ONE_FEATURE = (
    "flipper_length_mm",
)

THREE_FEATURES = FEATURES

ALL_ELIGIBLE_FEATURES = (
    *THREE_FEATURES,
    "bill_ratio",
    "island_Biscoe",
    "island_Dream",
)

ISLAND_COLUMNS = (
    "island_Biscoe",
    "island_Dream",
    "island_Torgersen",
)

FEATURE_GROUPS = {
    "One feature": ONE_FEATURE,
    "Three features": THREE_FEATURES,
    "All eligible features": ALL_ELIGIBLE_FEATURES,
}


def evaluate_features(
    name,
    features,
    X_train,
    X_test,
    y_train,
    y_test,
):
    """Train and evaluate a model using a specified feature subset."""

    features = list(features)

    selected_train = X_train[features]
    selected_test = X_test[features]

    model = LinearRegression()
    model.fit(selected_train, y_train)

    train_predictions = model.predict(selected_train)
    test_predictions = model.predict(selected_test)

    return {
        "model": name,
        "feature_count": len(features),
        "train_r2": r2_score(y_train, train_predictions),
        "test_r2": r2_score(y_test, test_predictions),
        "test_mae": mean_absolute_error(y_test, test_predictions),
    }


def main():
    """Compare three regression models on identical observations."""

    print("=" * 85)
    print("SESSION 10 - TASK D: FEATURE CONTRIBUTION")
    print("=" * 85)

    df = load_dataset()

    # Confirm that island indicators form a valid one-hot encoding.
    island_indicators = df[list(ISLAND_COLUMNS)]

    if not island_indicators.isin([0, 1]).all().all():
        raise ValueError("Invalid island indicator values.")

    if not island_indicators.sum(axis=1).eq(1).all():
        raise ValueError("Invalid island one-hot encoding.")

    print("\nIsland one-hot encoding: PASS")

    # Create one common split for all three experiments.
    X_train, X_test, y_train, y_test = split_data(
        df,
        features=ALL_ELIGIBLE_FEATURES,
    )

    # Verify consistency with the original Task A split.
    reference_train, reference_test, _, _ = split_data(df)

    if not X_train.index.equals(reference_train.index):
        raise ValueError("Training partition differs from Task A.")

    if not X_test.index.equals(reference_test.index):
        raise ValueError("Testing partition differs from Task A.")

    print("Original Task A partition preserved: PASS")

    print("\nEXPERIMENT CONFIGURATION")
    print(f"Training observations: {len(X_train)}")
    print(f"Testing observations:  {len(X_test)}")

    print("\nFEATURE GROUPS")

    for name, features in FEATURE_GROUPS.items():
        print(f"\n{name}:")
        for feature in features:
            print(f"  - {feature}")

    print("\nMODEL PERFORMANCE")
    print("-" * 85)

    print(
        f"{'Model':<25}"
        f"{'Features':>10}"
        f"{'Train R2':>14}"
        f"{'Test R2':>14}"
        f"{'Test MAE (g)':>18}"
    )

    print("-" * 85)

    results = []

    for name, features in FEATURE_GROUPS.items():
        result = evaluate_features(
            name,
            features,
            X_train,
            X_test,
            y_train,
            y_test,
        )

        results.append(result)

        print(
            f"{result['model']:<25}"
            f"{result['feature_count']:>10}"
            f"{result['train_r2']:>14.4f}"
            f"{result['test_r2']:>14.4f}"
            f"{result['test_mae']:>18.2f}"
        )

    print("-" * 85)

    print("\nINCREMENTAL FEATURE CONTRIBUTION")

    for previous, current in zip(results, results[1:]):
        r2_change = current["test_r2"] - previous["test_r2"]
        mae_change = previous["test_mae"] - current["test_mae"]

        print(
            f"\n{previous['model']} -> {current['model']}"
        )
        print(f"Test R2 change: {r2_change:+.4f}")
        print(f"Test MAE reduction: {mae_change:+.2f} grams")

    lowest_mae = min(
        results,
        key=lambda result: result["test_mae"],
    )

    highest_r2 = max(
        results,
        key=lambda result: result["test_r2"],
    )

    print("\nEXPERIMENT SUMMARY")

    print(
        f"Lowest observed test MAE: "
        f"{lowest_mae['model']} "
        f"({lowest_mae['test_mae']:.2f} grams)"
    )

    print(
        f"Highest observed test R2: "
        f"{highest_r2['model']} "
        f"({highest_r2['test_r2']:.4f})"
    )

    print("\nTask D execution completed successfully.")


if __name__ == "__main__":
    main()
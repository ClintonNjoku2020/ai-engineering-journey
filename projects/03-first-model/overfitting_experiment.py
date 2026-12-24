"""Session 10: Demonstrate overfitting using polynomial regression."""

from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import MinMaxScaler, PolynomialFeatures

from train_model import load_dataset, split_data


FEATURE = "flipper_length_mm"
SMALL_SAMPLE_SIZE = 10
POLYNOMIAL_DEGREES = (1, 9)


def evaluate_polynomial(
    degree,
    X_train,
    y_train,
    X_test,
    y_test,
):
    """Fit a polynomial model and evaluate its generalisation."""

    model = make_pipeline(
        MinMaxScaler(),
        PolynomialFeatures(
            degree=degree,
            include_bias=False,
        ),
        LinearRegression(),
    )

    # All preprocessing and model fitting use training data only.
    model.fit(X_train, y_train)

    train_predictions = model.predict(X_train)
    test_predictions = model.predict(X_test)

    train_r2 = r2_score(y_train, train_predictions)
    test_r2 = r2_score(y_test, test_predictions)
    test_mae = mean_absolute_error(y_test, test_predictions)

    return {
        "degree": degree,
        "train_r2": train_r2,
        "test_r2": test_r2,
        "r2_gap": train_r2 - test_r2,
        "test_mae": test_mae,
    }


def main():
    """Compare simple and high-degree polynomial models."""

    print("=" * 70)
    print("SESSION 10 - TASK C: OVERFITTING EXPERIMENT")
    print("=" * 70)

    df = load_dataset()

    # Reuse the original Task A train-test partition.
    X_train, X_test, y_train, y_test = split_data(df)

    # Deliberately restrict both models to ten training examples.
    small_X = X_train[[FEATURE]].iloc[:SMALL_SAMPLE_SIZE]
    small_y = y_train.iloc[:SMALL_SAMPLE_SIZE]

    test_X = X_test[[FEATURE]]

    if not set(small_X.index).isdisjoint(test_X.index):
        raise ValueError("Training and test observations overlap.")

    print("\nEXPERIMENT CONFIGURATION")
    print(f"Predictor: {FEATURE}")
    print(f"Training observations: {len(small_X)}")
    print(f"Testing observations:  {len(test_X)}")
    print(f"Polynomial degrees: {POLYNOMIAL_DEGREES}")
    print(f"Unique training measurements: {small_X[FEATURE].nunique()}")
    print("Training/test separation: PASS")

    print("\nFEATURE RANGES")
    print(
        f"Small training set: "
        f"{small_X[FEATURE].min():.1f} - "
        f"{small_X[FEATURE].max():.1f} mm"
    )
    print(
        f"Test set: "
        f"{test_X[FEATURE].min():.1f} - "
        f"{test_X[FEATURE].max():.1f} mm"
    )

    print("\nMODEL PERFORMANCE")
    print("-" * 70)

    print(
        f"{'Degree':<10}"
        f"{'Train R2':>14}"
        f"{'Test R2':>14}"
        f"{'R2 Gap':>14}"
        f"{'Test MAE (g)':>18}"
    )

    print("-" * 70)

    results = {}

    for degree in POLYNOMIAL_DEGREES:
        result = evaluate_polynomial(
            degree,
            small_X,
            small_y,
            test_X,
            y_test,
        )

        results[degree] = result

        print(
            f"{degree:<10}"
            f"{result['train_r2']:>14.4f}"
            f"{result['test_r2']:>14.4f}"
            f"{result['r2_gap']:>14.4f}"
            f"{result['test_mae']:>18.2f}"
        )

    print("-" * 70)

    simple = results[1]
    complex_model = results[9]

    print("\nEXPERIMENT CONCLUSION")

    if (
        complex_model["train_r2"] > simple["train_r2"]
        and complex_model["test_r2"] < simple["test_r2"]
    ):
        print("Overfitting demonstrated successfully.")
        print(
            "The complex model fits the training data better "
            "but generalises worse to unseen observations."
        )
    else:
        print(
            "The expected overfitting pattern was not clearly "
            "demonstrated in this experiment."
        )
        print("Further investigation is required.")

    print("\nTask C execution completed.")


if __name__ == "__main__":
    main()
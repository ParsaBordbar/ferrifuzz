"""Example 08. Choose a fuzzy time-series model with walk-forward validation.

How many past months should each rule use (order)? How finely should we
divide the range of observed values (partitions)?

Start with four years of monthly observations. Validate each model on the
next year, add that year to the training data and repeat. After four rounds,
use the last two years to test the selected model against a simple baseline.
"""

import math
from itertools import product
from random import Random
from typing import NamedTuple

from ferrifuzz.fts import FuzzyTimeSeries
from ferrifuzz.metrics import rmse

INITIAL_TRAINING = 48
BLOCK_SIZE = 12
TEST_SIZE = 24
MARGIN = 0.1


class Result(NamedTuple):
    rmse: float
    order: int
    partitions: int


def seasonal_series() -> list[float]:
    noise = Random(42)
    return [50 + 10 * math.sin(math.tau * t / 12) + noise.uniform(-2, 2) for t in range(120)]


def checked_rmse(actual: list[float], predicted: list[float]) -> float:
    if not actual or len(actual) != len(predicted):
        raise ValueError("Provide at least one target and exactly one forecast per target.")
    if not all(map(math.isfinite, actual)) or not all(map(math.isfinite, predicted)):
        raise ValueError("Targets and forecasts must be finite.")
    return rmse(actual, predicted)


def persistence_rmse(train: list[float], targets: list[float]) -> float:
    """Predict that next month's value will equal this month's observation."""
    return checked_rmse(targets, train[-1:] + targets[:-1])


def forecast_block(
    train: list[float],
    targets: list[float],
    order: int,
    partitions: int,
) -> list[float]:
    model = FuzzyTimeSeries(
        n_partitions=partitions,
        order=order,
        margin=MARGIN,
    )
    model.fit(train)

    # Give every order enough history to predict the same first month.
    # After each prediction, forecast() advances using the observed value.
    return model.forecast(train[-order:] + targets)


def rank_models(data: list[float]) -> list[Result]:
    orders = (1, 2, 4)
    partitions = (5, 9, 15)
    results = []

    for order, count in product(orders, partitions):
        predictions = []
        for start in range(INITIAL_TRAINING, len(data), BLOCK_SIZE):
            train = data[:start]
            targets = data[start : start + BLOCK_SIZE]
            predictions.extend(forecast_block(train, targets, order, count))

        # Pool all monthly errors before taking the square root.
        error = checked_rmse(data[INITIAL_TRAINING:], predictions)
        results.append(Result(error, order, count))

    # Exact ties favor shorter histories, then fewer partitions.
    return sorted(results)


def compare(series: list[float]) -> None:
    development, test = series[:-TEST_SIZE], series[-TEST_SIZE:]
    validation = development[INITIAL_TRAINING:]
    results = rank_models(development)
    baseline = persistence_rmse(development[:INITIAL_TRAINING], validation)

    print(f"Validation over {len(validation)} months (triangular sets, {MARGIN:.0%} margin)")
    print("Order  Partitions    RMSE")
    for result in results:
        print(f"{result.order:5}  {result.partitions:10}  {result.rmse:6.3f}")
    print(f"Persistence RMSE: {baseline:.3f}")

    best = results[0]
    print(f"\nSelected order {best.order} with {best.partitions} partitions.")

    # Refit once on all eight years before scoring the two untouched years.
    predictions = forecast_block(development, test, best.order, best.partitions)
    print(f"Test RMSE over {len(test)} months")
    print(f"  Selected model: {checked_rmse(test, predictions):.3f}")
    print(f"  Persistence:    {persistence_rmse(development, test):.3f}")


if __name__ == "__main__":
    compare(seasonal_series())

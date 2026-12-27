"""Check the dates and scores in Example 08 independently of its batch forecasts."""

import math
from pathlib import Path
from runpy import run_path
from types import SimpleNamespace

import pytest

from ferrifuzz.fts import FuzzyTimeSeries

EXAMPLE = Path(__file__).parents[2] / "examples/python/08_fts_model_selection.py"
example = SimpleNamespace(**run_path(str(EXAMPLE)))


def test_validation_matches_individual_one_step_predictions() -> None:
    data = example.seasonal_series()[:96]
    results = example.rank_models(data)
    assert len(results) == 9
    assert results[0].rmse == min(row.rmse for row in results)

    for result in results:
        errors = []
        for start in (48, 60, 72, 84):
            model = FuzzyTimeSeries(result.partitions, order=result.order).fit(data[:start])
            for t in range(start, start + 12):
                prediction = model.predict(data[:t])[0]
                errors.append(data[t] - prediction)

        assert result.rmse == pytest.approx(math.sqrt(sum(e**2 for e in errors) / 48))


def test_pooled_error_and_tie_breaking() -> None:
    # A single miss of 12 across 48 targets gives an RMSE of sqrt(144 / 48).
    results = example.rank_models([0.0] * 95 + [12.0])
    assert all(row.rmse == pytest.approx(math.sqrt(3)) for row in results)
    assert [(row.order, row.partitions) for row in results] == [
        (order, sets) for order in (1, 2, 4) for sets in (5, 9, 15)
    ]


def test_persistence_starts_with_the_last_training_value() -> None:
    assert example.persistence_rmse([1.0, 3.0], [6.0, 10.0]) == pytest.approx(math.sqrt(25 / 2))


@pytest.mark.parametrize(
    "actual, predicted",
    [
        ([], []),
        ([1.0], []),
        ([1.0], [1.0, 2.0]),
        ([math.nan], [1.0]),
        ([1.0], [math.inf]),
    ],
)
def test_rejects_invalid_scores(actual: list[float], predicted: list[float]) -> None:
    with pytest.raises(ValueError):
        example.checked_rmse(actual, predicted)


def test_holdout_cannot_change_selection(capsys: pytest.CaptureFixture[str]) -> None:
    series = example.seasonal_series()
    assert series == example.seasonal_series()

    example.compare(series)
    selection, test = capsys.readouterr().out.split("Test RMSE")

    example.compare(series[:96] + [1000.0] * 24)
    new_selection, new_test = capsys.readouterr().out.split("Test RMSE")

    assert new_selection == selection
    assert new_test != test

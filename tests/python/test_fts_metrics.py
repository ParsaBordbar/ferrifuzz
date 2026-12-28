import math

import pytest

from ferrifuzz import metrics
from ferrifuzz.fts import FuzzyTimeSeries


def test_periodic_series_is_learned_exactly():
    series = [[0.0, 5.0, 10.0][i % 3] for i in range(30)]
    m = FuzzyTimeSeries(n_partitions=3, order=1, margin=0.0).fit(series)
    assert len(m.get_flrgs()) == 3
    assert m.predict([0.0], steps=4) == [5.0, 10.0, 0.0, 5.0]
    assert m.forecast(series) == series[1:]


def test_high_order_and_errors():
    m = FuzzyTimeSeries(n_partitions=5, order=2)
    with pytest.raises(RuntimeError):
        m.predict([1.0, 2.0])
    m.fit([1, 2, 3, 2, 1, 2, 3, 2, 1])
    assert all(len(g.antecedent) == 2 for g in m.get_flrgs())
    with pytest.raises(ValueError):
        m.predict([1.0])
    with pytest.raises(ValueError):
        FuzzyTimeSeries(n_partitions=1)


@pytest.mark.parametrize(
    ("history", "expected"),
    [
        ([0, 5, 10], 0),     # A full-order rule is available.
        ([5, 5, 10], 0),     # Order two wins over the order-one forecast of 2.5.
        ([5, 5, 0], 7.5),    # Only the order-one rule matches.
        ([0, 5, 15], 15),    # Unseen at every order, so use the last center.
    ],
)
def test_lower_order_fallback(history, expected):
    model = FuzzyTimeSeries(
        n_partitions=4, order=3, universe=(0, 15), fallback="lower_order"
    ).fit([0, 5, 10, 0, 10, 5])
    assert model.predict(history) == [expected]
    assert model.forecast(history + [0]) == [expected]
    assert all(len(group.antecedent) == 3 for group in model.get_flrgs())


def test_full_order_takes_precedence():
    model = FuzzyTimeSeries(
        n_partitions=3, order=3, universe=(0, 10), fallback="lower_order"
    ).fit([0, 5, 10, 0, 5, 5, 10, 5])
    assert model.predict([0, 5, 10]) == [0]
    assert model.predict([10, 5, 10]) == [2.5]


def test_fallback_default_and_refit():
    training = [0, 5, 10, 0, 10, 5]
    history = [5, 5, 10]
    default = FuzzyTimeSeries(n_partitions=4, order=3, universe=(0, 15))
    assert default.fit(training).predict(history) == [10]

    backoff = FuzzyTimeSeries(
        n_partitions=4, order=3, universe=(0, 15), fallback="lower_order"
    ).fit(training)
    assert backoff.predict(history) == [0]
    assert backoff.fit([0, 0, 0, 0]).predict(history) == [10]

    with pytest.raises(ValueError, match="fallback"):
        FuzzyTimeSeries(fallback="unknown")


def test_values_outside_universe_use_nearest_partition():
    data = [13055, 13563, 13867, 14696, 15460, 15311, 15603, 15861, 16807, 16919, 16388,
            15433, 15497, 15145, 15163, 15984, 16859, 18150, 18970, 19328, 19337, 18876]
    m = FuzzyTimeSeries(n_partitions=7).fit(data[:16])
    assert m.predict([19337])[0] > 16000


def test_universe_evaluate_and_validation():
    data = [1.0, 2.0, 3.0, 2.0, 1.0, 2.0, 3.0]
    m = FuzzyTimeSeries(n_partitions=3, universe=(0, 4)).fit(data)
    assert [p.center for p in m.get_partitions()] == [0.0, 2.0, 4.0]
    s = m.evaluate(data)
    assert set(s) == {"rmse", "mae", "mape"}
    with pytest.raises(ValueError):
        FuzzyTimeSeries().fit([1.0, float("nan"), 2.0])
    with pytest.raises(ValueError, match="mf_type"):
        FuzzyTimeSeries(mf_type="trapezoid")
    with pytest.raises(ValueError, match="partitioner"):
        FuzzyTimeSeries(partitioner="cmeans")


def test_metrics():
    t, p = [1.0, 2.0, 4.0], [1.0, 3.0, 2.0]
    assert metrics.rmse(t, p) == pytest.approx(math.sqrt(5 / 3))
    assert metrics.mae(t, p) == 1.0
    assert metrics.mape(t, p) == pytest.approx(100 * 1.0 / 3)
    assert set(metrics.score(t, p)) == {"rmse", "mae", "mape"}
    assert math.isnan(metrics.rmse([], []))

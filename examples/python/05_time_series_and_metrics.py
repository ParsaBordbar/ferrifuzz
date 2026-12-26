"""
Example 05 — Fuzzy Time Series & Metrics
==========================================
First-order (FOFTS) and high-order (HOFTS) forecasting, plus every
metric in ferrifuzz.metrics.
"""

import math

from ferrifuzz.fts import FuzzyTimeSeries
from ferrifuzz.metrics import mae, mape, rmse, score

# ─────────────────────────────────────────────────────────────────────────────
# Synthetic dataset — a noisy sine wave
# ─────────────────────────────────────────────────────────────────────────────

N = 60
series = [50 + 30 * math.sin(2 * math.pi * i / 20) + (i % 7) * 0.5 for i in range(N)]
train, test = series[:48], series[48:]
print(f"Test observations: {[round(v, 2) for v in test]}")

# ─────────────────────────────────────────────────────────────────────────────
# 1. First-Order FTS (order=1, default)
# ─────────────────────────────────────────────────────────────────────────────

print("=== First-Order FTS ===")
fofts = FuzzyTimeSeries(n_partitions=9, order=1)
fofts.fit(train)

print(fofts.summary())

# To predict the first test value, each model needs its last `order` training values.
# For each later prediction, the model uses the most recent observations.
y_pred_fo = fofts.forecast(train[-fofts.order :] + test)
print(f"FOFTS predictions: {[round(v, 2) for v in y_pred_fo]}")

# ─────────────────────────────────────────────────────────────────────────────
# 2. High-Order FTS (order=3)
# ─────────────────────────────────────────────────────────────────────────────

print("\n=== High-Order FTS (order=3) ===")
hofts = FuzzyTimeSeries(n_partitions=9, order=3)
hofts.fit(train)

print(hofts.summary())

y_pred_ho = hofts.forecast(train[-hofts.order :] + test)
print(f"HOFTS predictions: {[round(v, 2) for v in y_pred_ho]}")

# ─────────────────────────────────────────────────────────────────────────────
# 3. Multi-step ahead forecasting
# ─────────────────────────────────────────────────────────────────────────────

print("\n=== Multi-step ahead (5 steps) ===")
history = train[-5:]   # last 5 known values
future  = fofts.predict(history=history, steps=5)
print(f"Seed history : {[round(v, 2) for v in history]}")
print(f"Next 5 steps : {[round(v, 2) for v in future]}")

# ─────────────────────────────────────────────────────────────────────────────
# 4. Gaussian MF partitioning
# ─────────────────────────────────────────────────────────────────────────────

print("\n=== Gaussian partitioned FTS ===")
gauss_fts = FuzzyTimeSeries(n_partitions=7, order=1, mf_type="gaussian")
gauss_fts.fit(train)
print(gauss_fts.summary())

# ─────────────────────────────────────────────────────────────────────────────
# 5. Inspect fitted model
# ─────────────────────────────────────────────────────────────────────────────

print("\n=== Partitions (FOFTS) ===")
for p in fofts.get_partitions():
    print(f"  {p}")

print(f"\n=== FLRGs (first 5) ===")
for flrg in list(fofts.get_flrgs())[:5]:
    print(f"  {flrg}")

# ─────────────────────────────────────────────────────────────────────────────
# 6. Metrics
# ─────────────────────────────────────────────────────────────────────────────

print("\n=== Metrics ===")

assert len(y_pred_fo) == len(y_pred_ho) == len(test)

# Individual metric functions
print(f"RMSE  : {rmse(test, y_pred_fo):.4f}")
print(f"MAE   : {mae(test, y_pred_fo):.4f}")
print(f"MAPE  : {mape(test, y_pred_fo):.2f}%")

# Convenience wrapper — all three at once
report = score(test, y_pred_fo)
print(f"\nscore() report: {report}")

print(f"\n=== FOFTS vs HOFTS on all {len(test)} test observations ===")
for label, preds in [("FOFTS", y_pred_fo), ("HOFTS", y_pred_ho)]:
    s = score(test, preds)
    print(f"  {label}  RMSE={s['rmse']:.3f}  MAE={s['mae']:.3f}  MAPE={s['mape']:.2f}%")

"""
Generated experiment code for: 线性回归实验：房价预测基线复现
Type: machine_learning

This baseline is intentionally dependency-light so students can reproduce it first,
then replace the toy data or algorithm block according to the lab guide.
"""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path


OUT_DIR = Path(__file__).resolve().parents[1] / "results"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def load_or_create_data() -> list[tuple[float, float]]:
    data_path = OUT_DIR / "sample_data.csv"
    if not data_path.exists():
        rows = [(x, 2.0 * x + 1.0 + ((-1) ** x) * 0.3) for x in range(1, 11)]
        with data_path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(["x", "y"])
            writer.writerows(rows)
    with data_path.open("r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        return [(float(row["x"]), float(row["y"])) for row in reader]


def fit_linear_regression(rows: list[tuple[float, float]]) -> tuple[float, float]:
    n = len(rows)
    mean_x = sum(x for x, _ in rows) / n
    mean_y = sum(y for _, y in rows) / n
    numerator = sum((x - mean_x) * (y - mean_y) for x, y in rows)
    denominator = sum((x - mean_x) ** 2 for x, _ in rows)
    slope = numerator / denominator if denominator else 0.0
    intercept = mean_y - slope * mean_x
    return slope, intercept


def evaluate(rows: list[tuple[float, float]], slope: float, intercept: float) -> dict[str, float]:
    predictions = [slope * x + intercept for x, _ in rows]
    actuals = [y for _, y in rows]
    mse = sum((pred - y) ** 2 for pred, y in zip(predictions, actuals)) / len(rows)
    mae = sum(abs(pred - y) for pred, y in zip(predictions, actuals)) / len(rows)
    variance = sum((y - sum(actuals) / len(actuals)) ** 2 for y in actuals)
    residual = sum((pred - y) ** 2 for pred, y in zip(predictions, actuals))
    r2 = 1 - residual / variance if variance else 0.0
    return {"mse": mse, "mae": mae, "r2": r2, "rmse": math.sqrt(mse)}


def main() -> None:
    rows = load_or_create_data()
    slope, intercept = fit_linear_regression(rows)
    metrics = evaluate(rows, slope, intercept)
    result = {
        "experiment_title": '线性回归实验：房价预测基线复现',
        "model": "least_squares_linear_regression",
        "parameters": {"slope": slope, "intercept": intercept},
        "metrics": metrics,
        "data_size": len(rows),
    }
    (OUT_DIR / "metrics.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

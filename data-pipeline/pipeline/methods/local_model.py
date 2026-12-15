"""A bounded local quadratic search proposal for exact-evaluation pattern search.

The model is a search heuristic only: every proposal goes through the same exact engine evaluator and
progressive-barrier dominance rule as the canonical GPS poll. The poll is never changed or omitted.
"""
from __future__ import annotations

from itertools import product
from typing import Sequence

import numpy as np


def _basis(z: np.ndarray) -> np.ndarray:
    """Full quadratic basis in normalized local coordinates."""
    return np.asarray([1.0, *z, *(v * v for v in z), *(z[i] * z[j] for i in range(len(z)) for j in range(i + 1, len(z)))])


def local_quadratic_proposal(
    history: Sequence[tuple[tuple[float, ...], float, float]],
    center: tuple[float, ...],
    delta: float,
    bounds: Sequence[tuple[float, float]],
    feasible: bool,
    h_max: float,
) -> tuple[tuple[float, ...] | None, dict[str, object]]:
    """Suggest one previously unevaluated diagonal poll point if local exact data supports it.

    Fits separate weighted least-squares quadratic models to the exact objective and violation values. The model is
    enabled only with a full-rank poised local set and leave-one-out error below 25% of each response's IQR. This
    deliberately fails closed; insufficient or poorly predictive history returns no proposal and leaves GPS unchanged.
    """
    dimension = len(center)
    terms = 1 + 2 * dimension + dimension * (dimension - 1) // 2
    if dimension < 2 or len(bounds) != dimension or delta <= 0.0:
        return None, {"fallback": "shape"}
    radius = max(float(delta), 1e-8)
    rows: list[tuple[np.ndarray, float, float, tuple[float, ...]]] = []
    for point, objective, violation in history:
        if len(point) != dimension or not np.isfinite(objective) or not np.isfinite(violation):
            continue
        z = (np.asarray(point, dtype=float) - np.asarray(center, dtype=float)) / radius
        if np.max(np.abs(z)) <= 3.0:
            rows.append((_basis(z), float(objective), float(violation), point))
    if len(rows) < terms + 2:
        return None, {"fallback": "history", "observations": len(rows), "required": terms + 2}

    design = np.stack([row[0] for row in rows])
    distances = np.stack([(np.asarray(row[3]) - np.asarray(center)) / radius for row in rows])
    weights = 1.0 / (1.0 + np.sum(distances * distances, axis=1))
    weighted_design = design * np.sqrt(weights)[:, None]
    if np.linalg.matrix_rank(weighted_design) < terms or np.linalg.cond(weighted_design) > 1e8:
        return None, {"fallback": "geometry", "observations": len(rows)}

    def fit(column: int) -> tuple[np.ndarray | None, float]:
        response = np.asarray([row[column] for row in rows])
        coefficients = np.linalg.lstsq(weighted_design, response * np.sqrt(weights), rcond=None)[0]
        errors: list[float] = []
        error_weights: list[float] = []
        for omitted in range(len(rows)):
            keep = np.arange(len(rows)) != omitted
            matrix = design[keep] * np.sqrt(weights[keep])[:, None]
            if np.linalg.matrix_rank(matrix) < terms:
                return None, float("inf")
            estimate = float(design[omitted] @ np.linalg.lstsq(matrix, response[keep] * np.sqrt(weights[keep]), rcond=None)[0])
            errors.append(estimate - response[omitted])
            error_weights.append(float(weights[omitted]))
        q25, q75 = np.quantile(response, [0.25, 0.75])
        scale = float(q75 - q25)
        rmse = float(np.sqrt(np.average(np.square(errors), weights=error_weights)))
        if scale <= 1e-10:
            return (coefficients, rmse) if rmse <= 1e-10 else (None, float("inf"))
        if rmse > 0.25 * scale:
            return None, rmse / scale
        return coefficients, rmse / scale

    objective_model, objective_error = fit(1)
    violation_model, violation_error = fit(2)
    if objective_model is None or violation_model is None:
        return None, {"fallback": "cross_validation", "objective_error_iqr": objective_error,
                      "violation_error_iqr": violation_error, "observations": len(rows)}

    evaluated = {row[3] for row in rows}
    center_observation = next((row for row in rows if row[3] == center), None)
    if center_observation is None:
        return None, {"fallback": "center_missing", "observations": len(rows)}
    candidates: list[tuple[tuple[float, ...], float, float]] = []
    for direction in product((-1, 0, 1), repeat=dimension):
        if sum(value != 0 for value in direction) < 2:
            continue
        point = tuple(float(np.clip(center[i] + radius * direction[i], bounds[i][0], bounds[i][1])) for i in range(dimension))
        if point in evaluated or point == center:
            continue
        z = (np.asarray(point) - np.asarray(center)) / radius
        basis = _basis(z)
        objective = float(basis @ objective_model)
        violation = max(0.0, float(basis @ violation_model))
        candidates.append((point, objective, violation))
    if feasible:
        allowed = [row for row in candidates if row[2] <= max(1e-12, violation_error * 0.25)
                   and row[1] < center_observation[1] - max(1e-12, objective_error * 0.25)]
        selected = min(allowed, key=lambda row: row[1], default=None)
    else:
        allowed = [row for row in candidates if row[2] < h_max
                   and row[1] <= center_observation[1] + max(1e-12, objective_error * 0.25)]
        selected = min(allowed, key=lambda row: (row[2], row[1]), default=None)
    diagnostics: dict[str, object] = {"fallback": None if selected else "no_predicted_improvement",
                                      "observations": len(rows), "objective_error_iqr": objective_error,
                                      "violation_error_iqr": violation_error,
                                      "candidates": len(candidates),
                                      "proposal": list(selected[0]) if selected else None,
                                      "predicted_objective": selected[1] if selected else None,
                                      "predicted_violation": selected[2] if selected else None}
    return (selected[0] if selected else None), diagnostics

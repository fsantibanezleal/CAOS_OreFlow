"""Research-only poll ordering fitted to exact evaluations from the current problem.

No trial is added or removed. A poorly determined local fit leaves the original
poll order intact. The progressive barrier still evaluates every accepted trial.
"""
from __future__ import annotations

import numpy as np

from pipeline.methods.optimization import Problem
from pipeline.methods.pattern_search import SearchState


def local_poll_order(problem: Problem, weight: float, counts: dict[str, int]):
    """Rank each incumbent's directions with a local linear model of objective and slacks."""
    def order(state: SearchState, poll):
        output = list(poll)
        width = 2 * len(problem.names)
        centers = [c for c in (state.feasible, state.infeasible) if c is not None]
        for group, center in enumerate(centers):
            start = group * width
            indices = [i for i in range(start, min(start + width, len(poll)))
                       if all(0 <= v <= 1 for v in poll[i])]
            anchor = problem.cache.get(center)
            if not anchor or not anchor["valid"]:
                counts["fallback"] += 1
                continue
            c = np.asarray(center)
            nearby = []
            ids = problem.constraint_ids()

            def targets(e):
                return np.asarray([-problem.objective(e, weight), *[e["relative"][k] for k in ids]])

            for x, e in problem.cache.items():
                if not e["valid"] or not all(k in e["relative"] for k in ids):
                    continue
                distance = float(np.linalg.norm(np.asarray(x) - c))
                if 0 < distance <= max(4 * state.delta, 0.05):
                    nearby.append((distance, x, e))
            nearby.sort(key=lambda item: (item[0], item[1]))
            nearby = nearby[:4 * len(c) + 8]
            if len(nearby) < len(c) + 2 or not indices:
                counts["fallback"] += 1
                continue
            x = np.asarray([np.asarray(row[1]) - c for row in nearby])
            y = np.asarray([targets(row[2]) - targets(anchor) for row in nearby])
            if np.linalg.matrix_rank(x) < len(c) or not np.isfinite(y).all():
                counts["fallback"] += 1
                continue
            scale = max(state.delta, 0.01)
            x = x / scale
            w = 1 / np.sqrt(1 + np.sum(x * x, axis=1))
            coef = np.linalg.lstsq(np.vstack((x * w[:, None], 0.01 * np.eye(len(c)))),
                                   np.vstack((y * w[:, None], np.zeros((len(c), y.shape[1])))), rcond=None)[0]
            residual = float(np.linalg.norm((x @ coef - y) * w[:, None]))
            signal = float(np.linalg.norm(y * w[:, None]))
            if not np.isfinite(coef).all() or residual > 0.25 * max(signal, 1e-12):
                counts["fallback"] += 1
                continue
            def score(i):
                prediction = targets(anchor) + ((np.asarray(poll[i]) - c) / scale) @ coef
                violation = sum(max(0.0, -float(v)) ** 2 for v in prediction[1:])
                return (violation > 0, violation if violation > 0 else float(prediction[0]),
                        float(prediction[0]), i)

            ranked = sorted(indices, key=score)
            for destination, source in zip(indices, ranked):
                output[destination] = poll[source]
            counts["ranked"] += 1
        return output
    return order

"""BS-2's screen may reorder, but never add, remove or approximate exact poll evaluations."""

from pipeline.methods.pattern_search import SearchState, pattern_search
from pipeline.methods.optimization import Problem, RANK_MESH_MINIMUM, _ranked_poll
from pipeline.cases.catalog import CASE_BY_ID
from pipeline.io.contract import build_contract


def test_poll_order_is_safe():
    visited: list[tuple[tuple[float, ...], ...]] = []

    def reverse(_state: SearchState, poll):
        visited.append(tuple(poll))
        return tuple(reversed(poll))

    result = pattern_search(
        lambda _x: (0.0, 0.0),
        (0.5, 0.5),
        mesh_initial=0.25,
        mesh_minimum=0.25,
        max_evaluations=20,
        poll_order=reverse,
    )

    assert result.stop == "mesh"
    assert len(visited) == 1
    assert len(visited[0]) == 4
    assert len(set(visited[0])) == 4
    assert result.evaluations[0]["x"] == [0.5, 0.5]
    assert [row["x"] for row in result.evaluations[1:]] == [list(point) for point in reversed(visited[0])]


def test_invalid_poll_order_falls_back_to_complete_canonical_poll():
    seen: list[tuple[float, ...]] = []

    def invalid(_state: SearchState, poll):
        # An order callback must not be able to inject a proposal outside the generated poll set.
        return (poll[0], (2.0, 2.0))

    result = pattern_search(
        lambda x: (seen.append(x) or 0.0, 0.0),
        (0.5, 0.5),
        mesh_initial=0.25,
        mesh_minimum=0.25,
        max_evaluations=20,
        poll_order=invalid,
    )

    assert result.stop == "mesh"
    assert len(seen) == 5
    assert set(seen[1:]) == {(0.75, 0.5), (0.25, 0.5), (0.5, 0.75), (0.5, 0.25)}
    assert all(0.0 <= coordinate <= 1.0 for point in seen for coordinate in point)


def test_ranked_poll_batches_and_caches_predictions_and_skips_fine_mesh():
    from pipeline.methods.learning import features

    class ScreenStub:
        guard_threshold = 1.0

        def __init__(self):
            self.calls = 0

        def judge_many(self, rows):
            self.calls += 1
            return [{"guard_error": 0.0, "half_width": 0.0,
                     "prediction": {"recovery_pct": float(sum(row)), "specific_energy_total_kwh_t": 0.0}}
                    for row in rows]

    case = CASE_BY_ID["copper_porphyry_soft"]
    screen = ScreenStub()
    problem = Problem(case, case.nominal, build_contract(), screen)
    rank = _ranked_poll(problem, 1.0, [])
    poll = ((0.4, 0.5, 0.5), (0.8, 0.5, 0.5), (0.2, 0.5, 0.5))
    scores = {point: sum(features(case, problem.from_unit(point), problem.factors)) for point in poll}
    expected = sorted(poll, key=lambda point: -scores[point])
    coarse = SearchState((0.5, 0.5, 0.5), None, RANK_MESH_MINIMUM, float("inf"))
    ordered = rank(coarse, poll)
    assert ordered == expected
    assert screen.calls == 1
    assert rank(coarse, poll) == ordered
    assert screen.calls == 1

    fine = SearchState(coarse.feasible, None, RANK_MESH_MINIMUM / 2.0, float("inf"))
    assert list(rank(fine, poll)) == list(poll)
    assert screen.calls == 1

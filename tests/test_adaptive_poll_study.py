from types import SimpleNamespace

from experiments.beyond_search.adaptive_poll import local_poll_order
from experiments.beyond_search.analyze_adaptive_poll import grouped_interval, summarize
from pipeline.methods.pattern_search import SearchState


def test_local_poll_preserves_trials_and_uses_only_exact_history():
    center = (0.5, 0.5)
    def evaluation(x):
        return {"valid": True, "recovered_tph": x[0] + 2 * x[1], "relative": {"grade": 1.0}}

    points = [center, (0.4, 0.5), (0.6, 0.5), (0.5, 0.4), (0.5, 0.6)]
    problem = SimpleNamespace(names=("a", "b"), cache={x: evaluation(x) for x in points},
                              constraint_ids=lambda: ["grade"], objective=lambda e, _w: e["recovered_tph"])
    poll = ((0.75, 0.5), (0.25, 0.5), (0.5, 0.75), (0.5, 0.25))
    counts = {"ranked": 0, "fallback": 0}
    ordered = local_poll_order(problem, 1.0, counts)(SearchState(center, None, 0.25, float("inf")), poll)
    assert sorted(ordered) == sorted(poll)
    assert ordered[0] == (0.5, 0.75)
    assert counts == {"ranked": 1, "fallback": 0}
    assert len(problem.cache) == len(points)


def test_local_poll_falls_back_when_history_has_no_rank():
    center = (0.5, 0.5)
    problem = SimpleNamespace(names=("a", "b"), cache={center: {"valid": True, "relative": {"grade": 1.0}}},
                              constraint_ids=lambda: ["grade"])
    poll = ((0.75, 0.5), (0.25, 0.5), (0.5, 0.75), (0.5, 0.25))
    counts = {"ranked": 0, "fallback": 0}
    assert local_poll_order(problem, 1.0, counts)(SearchState(center, None, 0.25, float("inf")), poll) == list(poll)
    assert counts["fallback"] == 1


def test_analysis_keeps_missed_targets_and_groups_holes():
    def arm(calls):
        return [{"calls_to_target": calls, "seconds": 1.0}]

    rows = [{"id": "geomet/a", "arms": {"gps": arm(10), "cobyqa": arm(12), "local_poll": arm(None)}}]
    result = summarize(rows, {"a": "hole-1"})["geomet"]
    assert result["missed_targets"] == ["geomet/a"] and not result["passes"]
    assert grouped_interval([("a", 1), ("a", 3), ("b", 4)])["groups"] == 2

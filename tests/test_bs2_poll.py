"""BS-2's screen may reorder, but never add, remove or approximate exact poll evaluations."""

from pipeline.methods.pattern_search import SearchState, pattern_search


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

from pipeline.methods.local_model import local_quadratic_proposal


def test_local_quadratic_uses_only_exact_history_and_proposes_diagonal_improvement():
    center = (0.5, 0.5)
    history = []
    for x in (0.1, 0.3, 0.5, 0.9):
        for y in (0.1, 0.3, 0.5, 0.9):
            point = (x, y)
            objective = (x - 0.75) ** 2 + (y - 0.75) ** 2
            history.append((point, objective, 0.0))

    proposal, diagnostics = local_quadratic_proposal(history, center, 0.25, ((0, 1), (0, 1)), True, 0.0)

    assert proposal == (0.75, 0.75)
    assert diagnostics["fallback"] is None
    assert diagnostics["observations"] == 16


def test_local_quadratic_fails_closed_on_insufficient_or_unpoised_data():
    center = (0.5, 0.5)
    sparse = [((0.5, 0.5), 0.0, 0.0), ((0.75, 0.5), 0.1, 0.0)]

    proposal, diagnostics = local_quadratic_proposal(sparse, center, 0.25, ((0, 1), (0, 1)), True, 0.0)

    assert proposal is None
    assert diagnostics["fallback"] == "history"


def test_local_quadratic_never_proposes_a_cached_point():
    center = (0.5, 0.5)
    history = []
    for x in (0.1, 0.3, 0.5, 0.75, 0.9):
        for y in (0.1, 0.3, 0.5, 0.75, 0.9):
            point = (x, y)
            history.append((point, (x - 0.75) ** 2 + (y - 0.75) ** 2, 0.0))

    proposal, _ = local_quadratic_proposal(history, center, 0.25, ((0, 1), (0, 1)), True, 0.0)

    assert proposal != (0.75, 0.75)

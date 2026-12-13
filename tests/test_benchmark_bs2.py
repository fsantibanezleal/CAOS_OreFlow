from experiments.beyond_search.benchmark_bs2 import recovered_tph


def test_recovered_tph_handles_missing_or_infeasible_optimum():
    assert recovered_tph({}) is None
    assert recovered_tph({"optimum": None}) is None
    assert recovered_tph({"optimum": {}}) is None
    assert recovered_tph({"optimum": {"recovered_tph": 4.25}}) == 4.25

import numpy as np
import pytest

from dfwl.validation.area_accuracy import olofsson


def test_perfect_map():
    counts = np.diag([50, 50, 50])
    res = olofsson(counts, np.array([1000, 500, 250]), ["a", "b", "c"])
    assert res["overall_accuracy"] == pytest.approx(1.0)
    assert np.allclose(res["table"]["adjusted_area"], [1000, 500, 250])


def test_proportions_sum_to_one():
    counts = np.array([[45, 5, 0], [4, 40, 6], [1, 4, 45]])
    res = olofsson(counts, np.array([2000, 1000, 500]), ["p", "s", "f"])
    assert res["proportions"].sum() == pytest.approx(1.0)
    assert res["table"]["adjusted_area"].sum() == pytest.approx(3500)

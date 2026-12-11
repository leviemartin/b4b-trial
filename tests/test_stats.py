import pytest

from app.stats import mean, median


def test_mean_of_scores():
    assert mean([7.0, 9.0, 5.0]) == 7.0


def test_median_of_odd_and_even_lists():
    assert median([3, 1, 2]) == 2
    assert median([4, 1, 3, 2]) == 2.5


@pytest.mark.parametrize("fn", [mean, median])
def test_empty_list_is_refused(fn):
    with pytest.raises(ValueError):
        fn([])

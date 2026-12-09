import pytest

from app.services.money import split_cents


@pytest.mark.parametrize(
    ("total", "parts", "expected"),
    [
        (100, 1, [100]),
        (100, 2, [50, 50]),
        (100, 3, [33, 33, 34]),
        (101, 4, [25, 25, 25, 26]),
        (2, 3, [0, 1, 1]),
        (0, 3, [0, 0, 0]),
    ],
)
def test_split_cents(total, parts, expected):
    assert split_cents(total, parts) == expected


@pytest.mark.parametrize(("total", "parts"), [(999_999, 7), (1, 50), (12_345, 13)])
def test_split_cents_always_sums_to_total(total, parts):
    result = split_cents(total, parts)
    assert sum(result) == total
    assert max(result) - min(result) <= 1


def test_split_cents_rejects_bad_input():
    with pytest.raises(ValueError):
        split_cents(100, 0)
    with pytest.raises(ValueError):
        split_cents(-1, 2)

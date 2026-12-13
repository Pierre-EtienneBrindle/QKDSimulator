"""Tests for all the functions inside src.distribution.utils"""

import pytest
import math

from src.distribution.utils import binary_entropy


@pytest.mark.parametrize(
    "input, expected",
    [(0, 0), (0.5, 1), (1, 1), (1 / 4, 0.811278)],
)
def test_binary_entropy_output(input: float, expected: float):
    assert math.isclose(expected, binary_entropy(input), abs_tol=1e-6), (
        f"binary_entropy of {input} was {binary_entropy(input)}"
        + f" but expected {expected}"
    )


@pytest.mark.parametrize(
    "input, is_error_expected",
    [
        (0, False),
        (1 / 2, False),
        (1, False),
        (1.0001, True),
        (-0.00001, True),
        (-1, True),
        (222, True),
    ],
)
def test_error_binary_entropy(input: float, is_error_expected: bool):
    error_occurred = False
    try:
        binary_entropy(input)
    except ValueError:
        error_occurred = True
    except Exception:
        assert False, f"Wrong error occurred with input {input}"

    assert error_occurred == is_error_expected, (
        f"With input {input}, has an error occurred ? {error_occurred},"
        + f" expected error to occurre ? {is_error_expected}"
    )

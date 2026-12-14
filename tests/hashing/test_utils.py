"""Tests for all the functionalities inside src/hashing/utils"""

import pytest

import numpy as np
import galois
from src.hashing.utils import *


@pytest.mark.parametrize(
    "seed, nb_rows, nb_cols", [(1, 10, 20), (23232, 29, 11), (122, 123, 123)]
)
def test_get_random_toeplitz_matrix_is_determinist_with_seed(
    seed: int, nb_rows: int, nb_cols: int
):
    rng = np.random.default_rng(seed)
    m1 = get_random_toeplitz_matrix(rng, nb_rows, nb_cols)

    rng = np.random.default_rng(seed)
    m2 = get_random_toeplitz_matrix(rng, nb_rows, nb_cols)

    assert np.all(m1 == m2)


@pytest.mark.parametrize(
    "seed, nb_rows, nb_cols", [(1, 10, 20), (23232, 29, 11), (122, 123, 123)]
)
def test_respect_toeplitz_form(seed: int, nb_rows: int, nb_cols: int):
    m = get_random_toeplitz_matrix(
        np.random.default_rng(seed), nb_rows, nb_cols
    )

    for y in range(1, nb_rows):
        for x in range(1, nb_cols):
            if m[y, x] != m[y - 1, x - 1]:
                assert False

    assert True

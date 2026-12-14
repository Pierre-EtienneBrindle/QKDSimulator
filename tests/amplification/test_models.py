"""Tests for all the classes inside src/amplification/models"""

import pytest
import numpy as np
import galois
from src.amplification.models import ToeplitzAmplificationProtocol

gf2 = galois.GF(2)


@pytest.mark.parametrize("seed", [1, 2, 3, 23423, 63345, 435])
def test_can_duplicate_instance_toeplitz(seed: int):
    t1 = ToeplitzAmplificationProtocol(seed)
    t2 = ToeplitzAmplificationProtocol.get_instance_from_params(
        dict(t1.get_all_param_and_values())
    )

    assert t1.get_all_param_and_values() == t2.get_all_param_and_values()


@pytest.mark.parametrize(
    "protocol, matrix, alice_raw, bob_raw, expected_alice, expected_bob",
    [
        (
            ToeplitzAmplificationProtocol(1),
            gf2(
                [
                    np.array(
                        [
                            [1, 0, 1, 0, 1, 0, 1],
                            [0, 1, 0, 1, 0, 1, 0],
                            [1, 0, 1, 0, 1, 0, 1],
                        ]
                    )
                ]
            ),
            "1100101",
            "1100100",
            "111",
            "010",
        )
    ],
)
def test_apply_hash_toeplitz(
    protocol: ToeplitzAmplificationProtocol,
    matrix: np.ndarray[tuple[int, int], np.dtype[np.integer]],
    alice_raw: str,
    bob_raw: str,
    expected_alice: str,
    expected_bob: str,
):

    alice, bob = protocol.apply_hash(matrix, alice_raw, bob_raw)
    print(alice)

    assert expected_alice == alice and expected_bob == bob

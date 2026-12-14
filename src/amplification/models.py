"""Implementations of different amplification"""

from typing import Any
import numpy as np

from src.amplification.interfaces import AmplificationProtocol
from src.amplification.schema import ToeplitzAmpParams

from src.hashing import get_random_toeplitz_matrix, convert_string_to_gf2


class ToeplitzAmplificationProtocol(AmplificationProtocol):
    """A privacy amplification using Toeplitz matrix"""

    seed: int

    def __init__(self, seed: int):
        super().__init__()
        self.seed = seed

    def get_all_param_and_values(self) -> list[tuple[str, Any]]:
        return [(ToeplitzAmpParams.SEED, self.seed)]

    @classmethod
    def get_instance_from_params(cls, params: dict[str, Any]):
        return ToeplitzAmplificationProtocol(
            int(params[ToeplitzAmpParams.SEED])
        )

    @classmethod
    def get_name(cls):
        return "toeplitz-matrix"

    def apply_hash(
        self,
        matrix: np.ndarray[tuple[int, int], np.dtype[np.integer]],
        alice_raw_key: str,
        bob_raw_key: str,
    ) -> tuple[str, str]:
        alice = matrix @ convert_string_to_gf2(alice_raw_key)
        bob = matrix @ convert_string_to_gf2(bob_raw_key)
        return "".join(str(a) for a in alice), "".join(str(b) for b in bob)

    def amplify_keys(
        self, alice_raw_key: str, bob_raw_key: str, max_key_length: int
    ):

        if max_key_length <= 0:
            return "", ""

        rng = np.random.default_rng(seed=self.seed)

        n = len(alice_raw_key)

        return self.apply_hash(
            get_random_toeplitz_matrix(rng, min(n, max_key_length), n),
            alice_raw_key,
            bob_raw_key,
        )

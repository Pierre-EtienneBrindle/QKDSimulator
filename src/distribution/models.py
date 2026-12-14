"""Instances of the different interfaces"""

from typing import Any, NoReturn
import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import Kraus, Operator

from src.distribution.core import System
from src.distribution.interfaces import Environment, DistributionProtocol
from src.distribution.schema import (
    GenDistParams,
    DepolarizingParams,
    AmplitudeDampingParams,
    BB84Params,
    BB84QubitLabels,
    BB84EveParams,
    BB84EveQubitLabels,
    TomamichelEtAlParams,
    TomamichelEtAlQubitLabels,
    TomamichelEtAlEveParams,
    TomamichelEtAlEveQubitLabels,
)
from src.distribution.utils import binary_entropy


class NoiselessEnvironment(Environment):
    """Class for an environment that doesn't produce noise"""

    @classmethod
    def get_instance_from_params(cls, params: dict[str, Any]):
        return NoiselessEnvironment()

    def apply_environment_after_segment(
        self,
        segment_number: int,
        curr_system: System,
        transmitted_qubits: list[str],
    ):
        return curr_system

    def get_all_param_and_values(self) -> list[tuple[str, Any]]:
        return []

    @classmethod
    def get_name(cls):
        return "noiseless_environment"

    def compute_eve_info(
        self, measurements: list[str], labels: list[str]
    ) -> NoReturn:
        raise NotImplementedError("This environment doesn't represent an Eve")

    @classmethod
    def is_eve(cls):
        return False


class SingleQubitDepolarization(Environment):
    """Class for an environment that applies a depolarizing noise on each
    transmitted qubit individually"""

    p: float = 0

    def __init__(self, prob: float):
        super().__init__()
        self.p = prob

    @classmethod
    def get_instance_from_params(cls, params: dict[str, Any]):
        return SingleQubitDepolarization(
            float(params[DepolarizingParams.PROBABILITY])
        )

    @classmethod
    def get_name(cls):
        return "single_qubit_depolarization"

    def get_all_param_and_values(self) -> list[tuple[str, Any]]:
        return [(DepolarizingParams.PROBABILITY, self.p)]

    def compute_eve_info(
        self, measurements: list[str], labels: list[str]
    ) -> NoReturn:
        raise NotImplementedError("This environment doesn't represent an Eve")

    def apply_environment_after_segment(
        self,
        segment_number: int,
        curr_system: System,
        transmitted_qubits: list[str],
    ):

        e_x: np.ndarray = np.sqrt(self.p / 4) * Operator.from_label("X").data
        e_y = np.sqrt(self.p / 4) * Operator.from_label("Y").data
        e_z = np.sqrt(self.p / 4) * Operator.from_label("Z").data
        e_i = np.sqrt(1 - 3 * self.p / 4) * Operator.from_label("I").data

        kraus = Kraus([e_x, e_y, e_z, e_i])

        for qubit in transmitted_qubits:
            curr_system.evolve(kraus, [qubit])

        return curr_system

    @classmethod
    def is_eve(cls):
        return False


class SingleQubitAmplitudeDamping(Environment):
    """Class for an environment that applies an amplitude damping channel
    only to the transmitted qubits"""

    p: float = 0

    def __init__(self, prob: float):
        super().__init__()
        self.p = prob

    @classmethod
    def get_instance_from_params(cls, params: dict[str, Any]):
        return SingleQubitAmplitudeDamping(
            float(params[AmplitudeDampingParams.PROBABILITY])
        )

    @classmethod
    def get_name(cls):
        return "single_qubit_amplitude_damping"

    def get_all_param_and_values(self) -> list[tuple[str, Any]]:
        return [(AmplitudeDampingParams.PROBABILITY, self.p)]

    def apply_environment_after_segment(
        self,
        segment_number: int,
        curr_system: System,
        transmitted_qubits: list[str],
    ):
        e_0 = np.array([[1.0, 0.0], [0.0, np.sqrt(1 - self.p)]])
        e_1 = np.array([[0.0, np.sqrt(self.p)], [0.0, 0.0]])
        kraus = Kraus([e_0, e_1])

        for qubit in transmitted_qubits:
            curr_system.evolve(kraus, [qubit])

        return curr_system

    def compute_eve_info(
        self, measurements: list[str], labels: list[str]
    ) -> NoReturn:
        raise NotImplementedError("This environment doesn't represent an Eve")

    @classmethod
    def is_eve(cls):
        return False


class BB84KeyDistribution(DistributionProtocol):
    """Class for the BB84 key distribution protocol"""

    target_key_size: int = 0
    random_seed: int = 0

    def __init__(
        self,
        security: float,
        correctness: float,
        max_error_rate: float,
        target_key_size: int,
        random_seed: int,
    ):
        super().__init__(security, correctness, max_error_rate)
        self.target_key_size = target_key_size
        self.random_seed = random_seed

    @classmethod
    def get_instance_from_params(cls, params: dict[str, Any]):
        return BB84KeyDistribution(
            float(params[GenDistParams.SECURITY]),
            float(params[GenDistParams.CORRECTNESS]),
            float(params[GenDistParams.MAX_ERROR_RATE]),
            int(params[BB84Params.TARGET_KEY_SIZE]),
            int(params[BB84Params.RANDOM_SEED]),
        )

    @classmethod
    def get_name(cls):
        return "BB84_key_distribution"

    def get_all_param_and_values(self) -> list[tuple[str, Any]]:
        return [
            (BB84Params.TARGET_KEY_SIZE, self.target_key_size),
            (GenDistParams.MAX_ERROR_RATE, self.max_error_rate),
            (BB84Params.RANDOM_SEED, self.random_seed),
            (GenDistParams.CORRECTNESS, self.correctness),
            (GenDistParams.SECURITY, self.security),
        ]

    def filter_key_parts(
        self,
        measurements: list[str],
        labels: list[str],
    ) -> tuple[list[str], list[str]]:
        """Finds Alice and Bob's raw key inside the measurements results"""
        alice_bit_idx = labels.index(BB84QubitLabels.ALICE_BIT_CHOICE)
        alice_base_idx = labels.index(BB84QubitLabels.ALICE_BASE_CHOICE)
        bob_base_idx = labels.index(BB84QubitLabels.BOB_BASE_CHOICE)
        bob_measurement_idx = labels.index(BB84QubitLabels.TRANSMITTED)

        base_match = [
            i
            for i, m in enumerate(measurements)
            if m[alice_base_idx] == m[bob_base_idx]
        ]
        alice_key = [
            m[alice_bit_idx]
            for i, m in enumerate(measurements)
            if i in base_match
        ]
        bob_key = [
            m[bob_measurement_idx]
            for i, m in enumerate(measurements)
            if i in base_match
        ]

        return alice_key, bob_key

    def compute_error_rate_and_raw_keys(
        self,
        detection_subset: np.ndarray[tuple[int], np.dtype[np.integer]],
        alice_key_in: list[str],
        bob_key_in: list[str],
    ) -> tuple[str, str, float]:
        """Compute the error rate and the raw key after revealing bits.
        IMPORTANT : RANDOM SUBSET NEEDS TO BE MADE OUT OF 0s and 1s and the
        same size as alice_key and bob_key"""
        error_rate: float = sum(
            alice_key_in[i] != bob_key_in[i]
            for i, is_detection in enumerate(detection_subset)
            if is_detection == 1
        ) / np.sum(detection_subset == 1, dtype=np.int64)

        alice_key_out = "".join(
            bit
            for i, bit in enumerate(alice_key_in)
            if detection_subset[i] == 0
        )
        bob_key_out = "".join(
            bit
            for i, bit in enumerate(bob_key_in)
            if detection_subset[i] == 0
        )

        return alice_key_out, bob_key_out, error_rate

    def compute_raw_keys(self, measurements: list[str], labels: list[str]):
        alice_key, bob_key = self.filter_key_parts(measurements, labels)

        # Sets the random seed each time to make results determinist.
        # This shouldn't be done in practice, but it's needed for the
        # analysis of the protocol
        rng = np.random.default_rng(int(self.random_seed))
        random_subset = rng.integers(low=0, high=2, size=len(alice_key))

        return self.compute_error_rate_and_raw_keys(
            random_subset,
            alice_key,
            bob_key,
        )

    def get_num_segments(self):
        return 2

    def apply_protocol_segment(
        self, segment_number: int, curr_system: System
    ) -> tuple[System, list[str]]:
        match (segment_number):
            case 0:
                curr_system = System()
                curr_system.add_qubits(list(BB84QubitLabels))
                curr_system.evolve(
                    self.alice_state_preparation_channel(),
                    [
                        BB84QubitLabels.ALICE_BIT_CHOICE,
                        BB84QubitLabels.ALICE_BASE_CHOICE,
                        BB84QubitLabels.TRANSMITTED,
                    ],
                )
                return curr_system, [BB84QubitLabels.TRANSMITTED]
            case 1:
                curr_system.evolve(
                    self.bob_state_measurement_channel(),
                    [
                        BB84QubitLabels.BOB_BASE_CHOICE,
                        BB84QubitLabels.TRANSMITTED,
                    ],
                )
                return curr_system, []
            case _:
                raise ValueError("The segment number is invalid")

    def alice_state_preparation_channel(self) -> Kraus:
        """Alice prepares a random qubit in a BB84 state"""
        qc = QuantumCircuit(3)
        qc.h(0)
        qc.h(1)
        qc.cx(0, 2)
        qc.ch(1, 2)

        return Kraus(qc)

    def bob_state_measurement_channel(self) -> Kraus:
        """Bob reads the random BB84 state in a random basis"""
        qc = QuantumCircuit(2)
        qc.h(0)
        qc.ch(0, 1)

        return Kraus(qc)

    def reset_internal_state(self):
        pass

    def is_done(self, measurements: list[str], labels: list[str]):
        return (
            len(measurements)
            >= 4 * (1 + 2 * self.max_error_rate) * self.target_key_size
        )

    def get_max_key_length(self, error_rate: float, nb_bits_revealed: int):
        if error_rate > self.max_error_rate:
            return 0
        return int(
            max(
                0,
                np.floor(
                    (1 - 2 * binary_entropy(self.max_error_rate))
                    * self.target_key_size
                    - 2 * np.log2(1 / self.security)
                ),
            )
        )


class BB84Eve(Environment):
    """Class representing the behavior of an eavesdropper trying to listen to
    a BB84 key distribution instance"""

    p: float
    seed: int

    def __init__(self, attack_probability: float, seed: int):
        """NOTE : seed NEEDS to be the same as BB84 protocol it's attacking"""
        super().__init__()
        self.p = attack_probability
        self.seed = seed

    @classmethod
    def get_name(cls):
        return "BB84_eve"

    @classmethod
    def get_instance_from_params(cls, params: dict[str, Any]):
        return BB84Eve(
            float(params[BB84EveParams.ATTACK_PROBABILITY]),
            int(params[BB84EveParams.SEED]),
        )

    @classmethod
    def is_eve(cls):
        return True

    def get_all_param_and_values(self) -> list[tuple[str, Any]]:
        return [
            (BB84EveParams.ATTACK_PROBABILITY, self.p),
            (BB84EveParams.SEED, self.seed),
        ]

    def apply_environment_after_segment(
        self,
        segment_number: int,
        curr_system: System,
        transmitted_qubits: list[str],
    ):
        match (segment_number):
            case 0:
                curr_system.add_qubits(list(BB84EveQubitLabels))
                curr_system.evolve(
                    self.eve_state_pseudo_measurement(),
                    [
                        transmitted_qubits[0],
                        BB84EveQubitLabels.EVE_COPY,
                        BB84EveQubitLabels.EVE_BASE_CHOICE,
                        BB84EveQubitLabels.EVE_ATTACK_CHOICE,
                    ],
                )
                return curr_system
            case _:
                return curr_system

    def eve_state_pseudo_measurement(self) -> Kraus:
        """Creates a circuit where Eve pseudo-measures the transmitted
        qubit"""

        # Create circuit where Eve has a 50/50 prob of pseudo-measuring in X or Z basis
        pseudo_measure_qc = QuantumCircuit(3)
        pseudo_measure_qc.h(2)
        pseudo_measure_qc.ch(2, 0)
        pseudo_measure_qc.cx(0, 1)
        pseudo_measure_qc.ch(2, 0)

        pseudo_measure_ctrl_gate = pseudo_measure_qc.to_gate().control(
            num_ctrl_qubits=1, ctrl_state="1"
        )

        qc = QuantumCircuit(4)
        angle = 2 * np.asin(np.sqrt(self.p))
        qc.ry(angle, 3)
        qc.append(pseudo_measure_ctrl_gate, [3, 0, 1, 2])

        return Kraus(qc)

    def compute_eve_info(self, measurements: list[str], labels: list[str]):
        alice_base_idx = labels.index(BB84QubitLabels.ALICE_BASE_CHOICE)
        bob_base_idx = labels.index(BB84QubitLabels.BOB_BASE_CHOICE)
        eve_base_idx = labels.index(BB84EveQubitLabels.EVE_BASE_CHOICE)
        eve_attack_idx = labels.index(BB84EveQubitLabels.EVE_ATTACK_CHOICE)

        kept_measurements = [
            m for m in measurements if m[alice_base_idx] == m[bob_base_idx]
        ]

        rng = np.random.default_rng(int(self.seed))
        random_subset = rng.integers(
            low=0, high=2, size=len(kept_measurements)
        )

        kept_measurements = [
            m
            for i, m in enumerate(kept_measurements)
            if random_subset[i] == 0
        ]

        return "".join(
            str(i) + ","
            for i, m in enumerate(kept_measurements)
            if m[eve_base_idx] == m[alice_base_idx]
            and m[eve_attack_idx] == "1"
        )


class TomamichelEtAlKeyDistribution(DistributionProtocol):
    """Class for the QKD protocol introduced by Tomamichel et al."""

    bloc_size: int = 0
    detection_size: int = 0
    random_seed: int = 0

    curr_bloc_len = 0
    curr_detection_len = 0
    has_made_measurement = False

    def __init__(
        self,
        security: float,
        correctness: float,
        max_error_rate: float,
        bloc_size: int,
        detection_size: int,
        random_seed: int,
    ):
        super().__init__(security, correctness, max_error_rate)
        self.bloc_size = bloc_size
        self.detection_size = detection_size
        self.random_seed = random_seed

    @classmethod
    def get_instance_from_params(cls, params: dict[str, Any]):
        return TomamichelEtAlKeyDistribution(
            float(params[GenDistParams.SECURITY]),
            float(params[GenDistParams.CORRECTNESS]),
            float(params[GenDistParams.MAX_ERROR_RATE]),
            int(params[TomamichelEtAlParams.BLOC_SIZE]),
            int(params[TomamichelEtAlParams.DETECTION_SIZE]),
            int(params[TomamichelEtAlParams.RANDOM_SEED]),
        )

    @classmethod
    def get_name(cls):
        return "tomamichel_et_al_key_distribution"

    def get_all_param_and_values(self) -> list[tuple[str, Any]]:
        return [
            (GenDistParams.MAX_ERROR_RATE, self.max_error_rate),
            (TomamichelEtAlParams.BLOC_SIZE, self.bloc_size),
            (TomamichelEtAlParams.DETECTION_SIZE, self.detection_size),
            (TomamichelEtAlParams.RANDOM_SEED, self.random_seed),
            (GenDistParams.SECURITY, self.security),
            (GenDistParams.CORRECTNESS, self.correctness),
        ]

    def compute_fluctuations(self) -> float:
        """Compute the statistical fluctuations of the key verification

        :return: The statistical fluctuations
        :rtype: float
        """
        return np.sqrt(
            (self.bloc_size + self.detection_size)
            / self.bloc_size
            / self.detection_size
            * (self.detection_size + 1)
            / self.detection_size
            * np.log(2 / self.security)
        )

    def get_bloc_and_detection(
        self, measurements: list[str], labels: list[str]
    ) -> tuple[list[int], list[int]]:
        alice_base_idx = labels.index(
            TomamichelEtAlQubitLabels.ALICE_BASE_CHOICE
        )
        bob_base_idx = labels.index(TomamichelEtAlQubitLabels.BOB_BASE_CHOICE)

        bloc = [
            i
            for i, m in enumerate(measurements)
            if m[alice_base_idx] == m[bob_base_idx]
            and m[alice_base_idx] == "1"
        ]
        detection = [
            i
            for i, m in enumerate(measurements)
            if m[alice_base_idx] == m[bob_base_idx]
            and m[alice_base_idx] == "0"
        ]

        return bloc, detection

    def get_raw_keys_and_error_rate(
        self,
        measurements: list[str],
        labels: list[str],
        key_subset: np.ndarray[tuple[int], np.dtype[np.integer]],
        detection: list[int],
    ) -> tuple[str, str, float]:
        alice_bit_idx = labels.index(
            TomamichelEtAlQubitLabels.ALICE_BIT_CHOICE
        )
        bob_measurement_idx = labels.index(
            TomamichelEtAlQubitLabels.TRANSMITTED
        )

        error_rate = (
            sum(
                m[alice_bit_idx] != m[bob_measurement_idx]
                for i, m in enumerate(measurements)
                if i in detection
            )
            / len(detection)
            + self.compute_fluctuations()
        )

        alice_key = "".join(
            m[alice_bit_idx]
            for i, m in enumerate(measurements)
            if i in key_subset
        )
        bob_key = "".join(
            m[bob_measurement_idx]
            for i, m in enumerate(measurements)
            if i in key_subset
        )

        return alice_key, bob_key, error_rate

    def compute_raw_keys(self, measurements: list[str], labels: list[str]):

        bloc, detection = self.get_bloc_and_detection(measurements, labels)

        # Sets the random seed each time to make results determinist.
        # This shouldn't be done in practice, but it's needed for the
        # analysis of the protocol
        rng = np.random.default_rng(int(self.random_seed))
        key_subset = rng.choice(bloc, size=int(self.bloc_size), replace=False)

        return self.get_raw_keys_and_error_rate(
            measurements, labels, key_subset, detection
        )

    def get_num_segments(self):
        return 2

    def apply_protocol_segment(
        self,
        segment_number: int,
        curr_system: System,
    ) -> tuple[System, list[str]]:
        match (segment_number):
            case 0:
                curr_system = System()
                curr_system.add_qubits(list(TomamichelEtAlQubitLabels))
                curr_system.evolve(
                    self.alice_state_preparation_channel(),
                    [
                        TomamichelEtAlQubitLabels.ALICE_BIT_CHOICE,
                        TomamichelEtAlQubitLabels.ALICE_BASE_CHOICE,
                        TomamichelEtAlQubitLabels.TRANSMITTED,
                    ],
                )
                return curr_system, [TomamichelEtAlQubitLabels.TRANSMITTED]
            case 1:
                curr_system.evolve(
                    self.bob_state_measurement_channel(),
                    [
                        TomamichelEtAlQubitLabels.BOB_BASE_CHOICE,
                        TomamichelEtAlQubitLabels.TRANSMITTED,
                    ],
                )
                return curr_system, []
            case _:
                raise ValueError("The segment number is invalid")

    def compute_angle_for_base_choice(self) -> float:
        """Compute the angle to get the right probability to choose the X
        basis"""
        px = 1 / (1 + np.sqrt(self.detection_size / self.bloc_size))
        return 2 * np.asin(np.sqrt(px))

    def alice_state_preparation_channel(self) -> Kraus:
        """Alice prepares a random qubit in a BB84 state"""
        qc = QuantumCircuit(3)
        qc.h(0)
        qc.ry(self.compute_angle_for_base_choice(), 1)
        qc.cx(0, 2)
        qc.ch(1, 2)

        return Kraus(qc)

    def bob_state_measurement_channel(self) -> Kraus:
        """Bob reads the random BB84 state in a random basis"""
        qc = QuantumCircuit(2)
        qc.ry(self.compute_angle_for_base_choice(), 0)
        qc.ch(0, 1)

        return Kraus(qc)

    def reset_internal_state(self):
        self.curr_bloc_len = 0
        self.curr_detection_len = 0
        self.has_made_measurement = False

    def is_done(self, measurements: list[str], labels: list[str]):
        if len(measurements) == 0:
            return False

        bob_basis_idx = labels.index(
            TomamichelEtAlQubitLabels.BOB_BASE_CHOICE
        )
        alice_basis_idx = labels.index(
            TomamichelEtAlQubitLabels.ALICE_BASE_CHOICE
        )

        if not self.has_made_measurement:
            self.curr_bloc_len = len(
                [
                    i
                    for i, m in enumerate(measurements)
                    if m[bob_basis_idx] == m[alice_basis_idx]
                    and m[bob_basis_idx] == "1"
                ]
            )
            self.curr_detection_len = len(
                [
                    i
                    for i, m in enumerate(measurements)
                    if m[bob_basis_idx] == m[alice_basis_idx]
                    and m[bob_basis_idx] == "0"
                ]
            )
            self.has_made_measurement = True

        else:
            last_measurements = measurements[-1]
            if (
                last_measurements[alice_basis_idx]
                == last_measurements[bob_basis_idx]
            ):
                if last_measurements[alice_basis_idx] == "0":
                    self.curr_detection_len += 1
                else:
                    self.curr_bloc_len += 1

        return (
            self.curr_detection_len >= self.detection_size
            and self.curr_bloc_len >= self.bloc_size
        )

    def get_max_key_length(self, error_rate: float, nb_bits_revealed: int):
        if error_rate > self.max_error_rate:
            return 0
        return int(
            max(
                0,
                np.floor(
                    (
                        self.bloc_size
                        * (
                            1
                            - binary_entropy(
                                min(
                                    self.max_error_rate
                                    + self.compute_fluctuations(),
                                    1,
                                )
                            )
                        )
                        - nb_bits_revealed
                        - np.log2(
                            2
                            / self.security
                            / self.security
                            / self.correctness
                        )
                    )
                ),
            )
        )


class TomamichelEtAlEve(Environment):
    """Class representing the behavior of an eavesdropper trying to listen to
    a Tomamichel et al. QKD protocol instance"""

    p: float
    seed: int
    bloc_size: int
    detection_size: int

    def __init__(
        self,
        probability: float,
        seed: int,
        bloc_size: int,
        detection_size: int,
    ):
        """NOTE : seed, bloc_size and detection_size should be the same as
        the Tomamichel et al. QKD protocol instance"""
        super().__init__()
        self.p = probability
        self.seed = seed
        self.bloc_size = bloc_size
        self.detection_size = detection_size

    @classmethod
    def get_name(cls):
        return "tomamichel_eve"

    @classmethod
    def get_instance_from_params(cls, params: dict[str, Any]):
        return TomamichelEtAlEve(
            float(params[TomamichelEtAlEveParams.ATTACK_PROBABILITY]),
            int(params[TomamichelEtAlEveParams.SEED]),
            int(params[TomamichelEtAlEveParams.BLOC_SIZE]),
            int(params[TomamichelEtAlEveParams.DETECTION_SIZE]),
        )

    def get_all_param_and_values(self) -> list[tuple[str, Any]]:
        return [
            (TomamichelEtAlEveParams.ATTACK_PROBABILITY, self.p),
            (TomamichelEtAlEveParams.SEED, self.seed),
            (TomamichelEtAlEveParams.BLOC_SIZE, self.bloc_size),
            (TomamichelEtAlEveParams.DETECTION_SIZE, self.detection_size),
        ]

    @classmethod
    def is_eve(cls):
        return True

    def apply_environment_after_segment(
        self,
        segment_number: int,
        curr_system: System,
        transmitted_qubits: list[str],
    ):
        match (segment_number):
            case 0:
                curr_system.add_qubits(list(TomamichelEtAlEveQubitLabels))
                curr_system.evolve(
                    self.eve_state_pseudo_measurement(),
                    [
                        transmitted_qubits[0],
                        TomamichelEtAlEveQubitLabels.EVE_COPY,
                        TomamichelEtAlEveQubitLabels.EVE_BASE_CHOICE,
                        TomamichelEtAlEveQubitLabels.EVE_ATTACK_CHOICE,
                    ],
                )
                return curr_system
            case _:
                return curr_system

    def compute_angle_for_base_choice(self) -> float:
        """Compute the angle to get the right probability to choose the X
        basis"""
        px = 1 / (1 + np.sqrt(self.detection_size / self.bloc_size))
        return 2 * np.asin(np.sqrt(px))

    def eve_state_pseudo_measurement(self) -> Kraus:
        """Creates a circuit where Eve pseudo-measures the transmitted
        qubit"""

        # Create circuit where
        pseudo_measure_qc = QuantumCircuit(3)
        pseudo_measure_qc.ry(self.compute_angle_for_base_choice(), 2)
        pseudo_measure_qc.ch(2, 0)
        pseudo_measure_qc.cx(0, 1)
        pseudo_measure_qc.ch(2, 0)

        pseudo_measure_ctrl_gate = pseudo_measure_qc.to_gate().control(
            num_ctrl_qubits=1, ctrl_state="1"
        )

        qc = QuantumCircuit(4)
        angle = 2 * np.asin(np.sqrt(self.p))
        qc.ry(angle, 3)
        qc.append(pseudo_measure_ctrl_gate, [3, 0, 1, 2])

        return Kraus(qc)

    def compute_eve_info(self, measurements: list[str], labels: list[str]):
        alice_base_idx = labels.index(
            TomamichelEtAlQubitLabels.ALICE_BASE_CHOICE
        )
        bob_base_idx = labels.index(TomamichelEtAlQubitLabels.BOB_BASE_CHOICE)
        eve_base_idx = labels.index(
            TomamichelEtAlEveQubitLabels.EVE_BASE_CHOICE
        )
        eve_attack_idx = labels.index(
            TomamichelEtAlEveQubitLabels.EVE_ATTACK_CHOICE
        )

        bloc = [
            i
            for i, m in enumerate(measurements)
            if m[alice_base_idx] == m[bob_base_idx]
            and m[alice_base_idx] == "1"
        ]

        rng = np.random.default_rng(int(self.seed))
        key_subset = rng.choice(bloc, size=int(self.bloc_size), replace=False)

        return "".join(
            (str(np.where(key_subset == i)[0][0]) + ",")
            for i, m in enumerate(measurements)
            if i in key_subset
            and m[eve_attack_idx] == "1"
            and m[eve_base_idx] == m[alice_base_idx]
        )

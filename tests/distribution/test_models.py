"""Tests for all the classes inside src.distribution.models"""

import pytest
from copy import deepcopy

import numpy as np
from qiskit.quantum_info import (
    Kraus,
    DensityMatrix,
    partial_trace,
    Operator,
    Statevector,
)
from qiskit.circuit.library import HGate, XGate

from src.distribution.core import System
from src.distribution.models import *
from src.distribution.schema import *

## Constants for many tests
system_0 = System()
system_0.add_qubits(["A"])
system_1 = System()

system_1.add_qubits(["A"])
system_1.evolve(Kraus(XGate()), ["A"])

system_plus = System()
system_plus.add_qubits(["A"])
system_plus.evolve(Kraus(HGate()), ["A"])

system_minus = System()
system_minus.add_qubits(["A"])
system_minus.evolve(Kraus(XGate()), ["A"])
system_minus.evolve(Kraus(HGate()), ["A"])

system_00 = System()
system_00.add_qubits(["A", "B"])
system_01 = System()
system_01.add_qubits(["A", "B"])
system_01.evolve(Kraus(XGate()), ["B"])


## NoiselessEnvironment test
@pytest.mark.parametrize(
    "initial_system, segment_number, transmitted_qubits, expected",
    [
        (deepcopy(system_0), 0, ["A"], system_0),
        (deepcopy(system_1), 0, ["A"], system_1),
        (deepcopy(system_plus), 0, ["A"], system_plus),
        (deepcopy(system_minus), 0, ["A"], system_minus),
    ],
)
def test_effect_of_noiseless(
    initial_system: System,
    segment_number: int,
    transmitted_qubits: list[str],
    expected: System,
):
    system = NoiselessEnvironment().apply_environment_after_segment(
        segment_number, initial_system, transmitted_qubits
    )

    assert system.labels == expected.labels and np.allclose(
        system.state, expected.state
    )


def test_is_eve_noiseless():
    assert NoiselessEnvironment().is_eve() == False


def test_error_whit_eve_info_noiseless():
    has_failed = True
    try:
        NoiselessEnvironment().compute_eve_info([""], [""])
        has_failed = False
    except NotImplementedError:
        assert True
    except Exception:
        assert False, "Wrong exception raised"

    assert has_failed, "No exception raised"


def test_can_duplicate_instance_noiseless():
    env1 = NoiselessEnvironment()

    env2 = NoiselessEnvironment.get_instance_from_params(
        dict(env1.get_all_param_and_values())
    )
    assert env1.get_all_param_and_values() == env2.get_all_param_and_values()


## SingleQubitDepolarization tests
@pytest.mark.parametrize(
    "p",
    [
        1.0,
        0.0,
        0.1,
        0.2,
        0.3,
    ],
)
def test_is_eve_single_qubit_depolarization(p: float):
    assert (
        SingleQubitDepolarization(p).is_eve() == False
    ), "Environment shouldn't be considered as an Eve"


@pytest.mark.parametrize(
    "p",
    [
        1.0,
        0.0,
        0.1,
        0.2,
        0.3,
    ],
)
def test_error_whit_eve_info_single_qubit_depolarization(p: int):
    has_failed = True
    try:
        SingleQubitDepolarization(p).compute_eve_info([""], [""])
        has_failed = False
    except NotImplementedError:
        assert True
    except Exception:
        assert False, "Wrong exception raised"

    assert has_failed, "No exception raised"


@pytest.mark.parametrize(
    "p",
    [
        1.0,
        0.0,
        0.1,
        0.2,
        0.3,
    ],
)
def test_can_duplicate_instance_single_qubit_depolarization(p: int):
    env1 = SingleQubitDepolarization(0)
    env2 = SingleQubitDepolarization.get_instance_from_params(
        dict(env1.get_all_param_and_values())
    )

    assert env1.get_all_param_and_values() == env2.get_all_param_and_values()


system_0_depolarization_half = deepcopy(system_0)
system_0_depolarization_half.state = DensityMatrix(
    np.array(
        [
            [0.5 / 2 + (1 - 0.5), 0.0],
            [0.0, 0.5 / 2],
        ],
    )
)

system_1_depolarization_1 = deepcopy(system_1)
system_1_depolarization_1.state = DensityMatrix(
    np.array(
        [
            [0.5, 0.0],
            [0.0, 0.5],
        ]
    )
)

system_00_depolarization_fourth = deepcopy(system_00)
system_00_depolarization_fourth.state = DensityMatrix(
    np.array(
        [
            [1 - (0.25 / 2), 0.0, 0.0, 0.0],
            [0.0, 0.0, 0.0, 0.0],
            [0.0, 0.0, 0.25 / 2, 0.0],
            [0.0, 0.0, 0.0, 0.0],
        ]
    )
)


@pytest.mark.parametrize(
    "p,initial_system,segment_number,transmitted_qubits, expected",
    [
        (0.5, deepcopy(system_0), 0, ["A"], system_0_depolarization_half),
        (1, deepcopy(system_1), 0, ["A"], system_1_depolarization_1),
        (
            0.25,
            deepcopy(system_00),
            0,
            ["B"],
            system_00_depolarization_fourth,
        ),
    ],
)
def test_effect_of_single_qubit_depolarization(
    p: int,
    initial_system: System,
    segment_number: int,
    transmitted_qubits: list[str],
    expected: System,
):
    system = SingleQubitDepolarization(p).apply_environment_after_segment(
        segment_number, initial_system, transmitted_qubits
    )
    print(system.state)
    print(expected.state)
    assert expected.labels == system.labels and np.allclose(
        expected.state, system.state
    )


## SingleQubitAmplitudeDamping tests
@pytest.mark.parametrize(
    "p",
    [
        1.0,
        0.0,
        0.1,
        0.2,
        0.3,
    ],
)
def test_is_eve_single_qubit_amp_damp(p: float):
    assert (
        SingleQubitAmplitudeDamping(p).is_eve() == False
    ), "Environment shouldn't be considered as an Eve"


@pytest.mark.parametrize(
    "p",
    [
        1.0,
        0.0,
        0.1,
        0.2,
        0.3,
    ],
)
def test_error_whit_eve_info_single_qubit_amp_damp(p: int):
    has_failed = True
    try:
        SingleQubitAmplitudeDamping(p).compute_eve_info([""], [""])
        has_failed = False
    except NotImplementedError:
        assert True
    except Exception:
        assert False, "Wrong exception raised"

    assert has_failed, "No exception raised"


@pytest.mark.parametrize(
    "p",
    [
        1.0,
        0.0,
        0.1,
        0.2,
        0.3,
    ],
)
def test_can_duplicate_instance_single_amp_damp(p: int):
    env1 = SingleQubitAmplitudeDamping(0)
    env2 = SingleQubitAmplitudeDamping.get_instance_from_params(
        dict(env1.get_all_param_and_values())
    )

    assert env1.get_all_param_and_values() == env2.get_all_param_and_values()


system_0_damp_half = deepcopy(system_0)
system_0_damp_half.state = DensityMatrix(
    np.array(
        [
            [1, 0],
            [0, 0],
        ]
    )
)

system_1_damp_1 = deepcopy(system_1)
system_1_damp_1.state = DensityMatrix(
    np.array(
        [
            [1, 0],
            [0, 0],
        ]
    )
)

system_01_damp_fourth = deepcopy(system_01)
system_01_damp_fourth.state = DensityMatrix(
    np.array(
        [
            [0.25, 0, 0, 0],
            [0, 0, 0, 0],
            [0, 0, 1 - 0.25, 0],
            [0, 0, 0, 0],
        ]
    )
)


@pytest.mark.parametrize(
    "p,initial_system,segment_number,transmitted_qubits, expected",
    [
        (0.5, deepcopy(system_0), 0, ["A"], system_0_damp_half),
        (1, deepcopy(system_1), 0, ["A"], system_1_damp_1),
        (0.25, deepcopy(system_01), 0, ["B"], system_01_damp_fourth),
    ],
)
def test_effect_of_single_qubit_amp_damp(
    p: int,
    initial_system: System,
    segment_number: int,
    transmitted_qubits: list[str],
    expected: System,
):
    system = SingleQubitAmplitudeDamping(p).apply_environment_after_segment(
        segment_number, initial_system, transmitted_qubits
    )
    assert expected.labels == system.labels and np.allclose(
        expected.state, system.state
    )


## BB84 key distribution
@pytest.mark.parametrize(
    "security, correctness, max_error_rate, target_key_size, random_seed",
    [
        (1 / 100, 1 / 100, 0.09, 1000, 192832),
        (1 / 100000, 1, 0.000009, 1000, 3344303222),
        (1, 0, 9, 22032300, 95019243),
    ],
)
def test_can_duplicate_instance_bb84(
    security: float,
    correctness: float,
    max_error_rate: float,
    target_key_size: int,
    random_seed: int,
):
    env1 = BB84KeyDistribution(
        security, correctness, max_error_rate, target_key_size, random_seed
    )
    env2 = BB84KeyDistribution.get_instance_from_params(
        dict(env1.get_all_param_and_values())
    )

    assert env1.get_all_param_and_values() == env2.get_all_param_and_values()


def test_alice_state_preparation_bb84():
    preparation_channel = BB84KeyDistribution(
        0,
        0,
        0,
        0,
        0,
    ).alice_state_preparation_channel()

    state = DensityMatrix.from_label("000")
    state = state.evolve(preparation_channel, range(3))

    # Chooses base with 50/50 prob
    base_choice_space = partial_trace(state, [0, 2])
    assert np.allclose(base_choice_space.data[0, 0], 1 / 2)

    # Chooses bit with 50/50 prob
    bit_choice_space = partial_trace(state, [1, 2])
    assert np.allclose(bit_choice_space.data[0, 0], 1 / 2)

    # Base choice and bit choice are perfectly correlated with transmitted state
    for sub_state, expected in [
        ("00", "0"),
        ("01", "1"),
        ("10", "+"),
        ("11", "-"),
    ]:
        projector = Operator(Statevector.from_label(sub_state))
        projector = Kraus(projector)

        projected_state = state.evolve(projector, [0, 1])
        projected_state = partial_trace(projected_state, [0, 1])
        projected_state *= 4

        assert np.allclose(
            projected_state, DensityMatrix.from_label(expected)
        )

    assert np.allclose(
        partial_trace(state, [0, 1]),
        DensityMatrix(np.array([[1 / 2, 0], [0, 1 / 2]])),
    )


def test_bob_state_measurement_bb84():
    preparation_channel = BB84KeyDistribution(
        0,
        0,
        0,
        0,
        0,
    ).bob_state_measurement_channel()

    state = DensityMatrix.from_label("00")
    state = state.evolve(preparation_channel, range(2))

    # Chooses base with 50/50 prob
    base_choice_space = partial_trace(state, [1])
    assert np.allclose(base_choice_space.data[0, 0], 1 / 2)

    # Base choice and bit choice are perfectly correlated with transmitted state
    for sub_state, expected in [
        ("0", "0"),
        ("1", "+"),
    ]:
        projector = Operator(Statevector.from_label(sub_state))
        projector = Kraus(projector)

        projected_state = state.evolve(projector, [0])
        projected_state = partial_trace(projected_state, [0])
        projected_state *= 2

        assert np.allclose(
            projected_state, DensityMatrix.from_label(expected)
        )


def test_num_segments_bb84():
    assert BB84KeyDistribution(0, 0, 0, 0, 0).get_num_segments() == 2


bb84_post_state_preparation_system = System()
bb84_post_state_preparation_system.add_qubits(list(BB84QubitLabels))


@pytest.mark.parametrize(
    "segment_number,curr_system,expected_system_transmitted,expected_transmitted",
    [
        (
            0,
            None,
            DensityMatrix(np.array([[1 / 2, 0], [0, 1 / 2]])),
            [BB84QubitLabels.TRANSMITTED],
        ),
        (1, deepcopy(bb84_post_state_preparation_system), None, []),
    ],
)
def test_applying_protocol_segments_bb84(
    segment_number: int,
    curr_system: System,
    expected_system_transmitted: DensityMatrix,
    expected_transmitted: list[str],
):
    modified_system, transmitted = BB84KeyDistribution(
        0, 0, 0, 0, 0
    ).apply_protocol_segment(segment_number, curr_system)

    assert transmitted == expected_transmitted

    if len(transmitted) > 0:
        sub_space = partial_trace(
            modified_system.state,
            [
                modified_system.labels.index(a)
                for a in modified_system.labels
                if a not in transmitted
            ],
        )

        assert np.allclose(sub_space, expected_system_transmitted)


@pytest.mark.parametrize(
    "protocol, error_rate, expected",
    [
        (
            BB84KeyDistribution(1 / 100, 1 / 100, 1 / 100, 50, 233244),
            0,
            28,
        ),
        (
            BB84KeyDistribution(1 / 100, 1 / 100, 1 / 100, 50, 233244),
            0.2,
            0,
        ),
        (
            BB84KeyDistribution(1 / 64, 1 / 64, 1 / 64, 20, 342424),
            1 / 343334,
            3,
        ),
    ],
)
def test_get_max_key_length_bb84(
    protocol: BB84KeyDistribution,
    error_rate: float,
    expected: int,
):
    assert protocol.get_max_key_length(error_rate, 0) == expected


@pytest.mark.parametrize(
    "protocol, all_measurements, labels, expected",
    [
        (
            BB84KeyDistribution(1 / 100, 1 / 100, 1 / 100, 3, 2343434),
            [
                "01010",
                "10011",
                "10010",
                "10111",
                "00010",
                "10101",
                "1111",
                "11111",
                "11111",
                "11111",
                "01011",
                "01010",
                "10110",
                "10101",
                "10101",
                "10101",
                "10101",
                "10001",
                "10101",
                "10110",
            ],
            list(BB84EveQubitLabels),
            True,
        ),
        (
            BB84KeyDistribution(1 / 100, 1 / 100, 1 / 100, 3, 2343434),
            [
                "01010",
                "10011",
                "10010",
                "10111",
                "00010",
                "10101",
                "1111",
                "11111",
            ],
            list(BB84EveQubitLabels),
            False,
        ),
    ],
)
def test_is_done_bb84(
    protocol: BB84KeyDistribution,
    all_measurements: list[str],
    labels: list[str],
    expected: bool,
):
    measurements: list[str] = []
    for m in all_measurements:
        measurements.append(m)
        protocol.is_done(measurements, labels)

    assert protocol.is_done(measurements, labels) == expected


@pytest.mark.parametrize(
    "protocol, measurements, labels, expected_alice, expected_bob",
    [
        (
            BB84KeyDistribution(1 / 100, 1, 1 / 100, 10, 132323),
            [
                "0000",
                "0001",
                "0010",
                "0011",
                "0100",
                "0101",
                "0110",
                "0111",
                "1000",
                "1001",
                "1010",
                "1011",
                "1100",
                "1101",
                "1111",
                "1001",
                "1011",
            ],
            [
                BB84QubitLabels.ALICE_BIT_CHOICE,
                BB84QubitLabels.ALICE_BASE_CHOICE,
                BB84QubitLabels.BOB_BASE_CHOICE,
                BB84QubitLabels.TRANSMITTED,
            ],
            ["0", "0", "0", "0", "1", "1", "1", "1"],
            ["0", "1", "0", "1", "0", "1", "1", "1"],
        ),
    ],
)
def test_filter_key_parts_bb84(
    protocol: BB84KeyDistribution,
    measurements: list[str],
    labels: list[str],
    expected_alice: list[str],
    expected_bob: list[str],
):
    received_alice, received_bob = protocol.filter_key_parts(
        measurements, labels
    )

    assert received_alice == expected_alice and received_bob == expected_bob


@pytest.mark.parametrize(
    "protocol, random_subset, alice_key, bob_key, expected_error, expected_alice, expected_bob",
    [
        (
            BB84KeyDistribution(1 / 100, 1 / 100, 0.6, 10, 2),
            np.array([1, 1, 0, 0, 0, 0, 1, 0]),
            ["0", "0", "0", "0", "1", "1", "1", "1"],
            ["0", "1", "0", "1", "0", "1", "1", "1"],
            1 / 3,
            "00111",
            "01011",
        )
    ],
)
def test_compute_error_rate_and_raw_keys_bb84(
    protocol: BB84KeyDistribution,
    random_subset: np.ndarray[tuple[int], np.dtype[np.integer]],
    alice_key: list[str],
    bob_key: list[str],
    expected_error: float,
    expected_alice: str,
    expected_bob: str,
):
    alice, bob, error = protocol.compute_error_rate_and_raw_keys(
        random_subset, alice_key, bob_key
    )

    assert (
        alice == expected_alice
        and bob == expected_bob
        and np.allclose([error], [expected_error])
    )


@pytest.mark.parametrize(
    "protocol, measurements, labels",
    [
        (
            BB84KeyDistribution(1 / 100, 1, 1 / 100, 10, 132323),
            [
                "0000",
                "0001",
                "0010",
                "0011",
                "0100",
                "0101",
                "0110",
                "0111",
                "1000",
                "1001",
                "1010",
                "1011",
                "1100",
                "1101",
                "1111",
                "1001",
                "1011",
            ],
            [
                BB84QubitLabels.ALICE_BIT_CHOICE,
                BB84QubitLabels.ALICE_BASE_CHOICE,
                BB84QubitLabels.BOB_BASE_CHOICE,
                BB84QubitLabels.TRANSMITTED,
            ],
        )
    ],
)
def test_is_compute_raw_keys_deterministic_when_seed_fixed_bb84(
    protocol: BB84KeyDistribution, measurements: list[str], labels: list[str]
):
    a1, b1, err1 = protocol.compute_raw_keys(measurements, labels)
    a2, b2, err2 = protocol.compute_raw_keys(measurements, labels)

    assert a1 == a2 and b1 == b2 and np.allclose([err1], [err2])


@pytest.mark.parametrize(
    "prot1, prot2, measurements, labels",
    [
        (
            BB84KeyDistribution(1 / 100, 1, 1 / 100, 10, 132323),
            BB84KeyDistribution(1 / 100, 1, 1 / 100, 10, 1231239421412312),
            [
                "0000",
                "0001",
                "0010",
                "0011",
                "0100",
                "0101",
                "0110",
                "0111",
                "1000",
                "1001",
                "1010",
                "0101",
                "0110",
                "0111",
                "1000",
                "1001",
                "1010",
                "1011",
                "1100",
                "1101",
                "1111",
                "1011",
                "1100",
                "1101",
                "1111",
                "1001",
                "1011",
            ],
            [
                BB84QubitLabels.ALICE_BIT_CHOICE,
                BB84QubitLabels.ALICE_BASE_CHOICE,
                BB84QubitLabels.BOB_BASE_CHOICE,
                BB84QubitLabels.TRANSMITTED,
            ],
        )
    ],
)
def test_is_compute_raw_keys_random_bb84(
    prot1: BB84KeyDistribution,
    prot2: BB84KeyDistribution,
    measurements: list[str],
    labels: list[str],
):
    a1, b1, err1 = prot1.compute_raw_keys(measurements, labels)
    a2, b2, err2 = prot2.compute_raw_keys(measurements, labels)

    assert a1 != a2 or b1 != b2 or not np.allclose([err1], [err2])


## BB84 eve --- TODO ADD MORE TESTS
@pytest.mark.parametrize(
    "prob, seed", [(0.2, 232323), (0.1233, 1231231), (1, 4545354)]
)
def test_can_duplicate_bb84_eve(prob: float, seed: int):
    eve1 = BB84Eve(prob, seed)
    eve2 = BB84Eve.get_instance_from_params(
        dict(eve1.get_all_param_and_values())
    )
    assert eve1.get_all_param_and_values() == eve2.get_all_param_and_values()


## Tomamichel et al. key distribution
@pytest.mark.parametrize(
    "security, correctness, max_error_rate, bloc_size, detection_size, random_seed",
    [
        (1 / 100, 1 / 100, 0.09, 100, 1000, 192832),
        (1 / 100000, 1, 0.000009, 10000, 4, 3344303222),
        (1, 0, 9, 22032300, 2432, 95019243),
    ],
)
def test_can_duplicate_instance_tomamichel(
    security: float,
    correctness: float,
    max_error_rate: float,
    bloc_size: int,
    detection_size: int,
    random_seed: int,
):
    env1 = TomamichelEtAlKeyDistribution(
        security,
        correctness,
        max_error_rate,
        bloc_size,
        detection_size,
        random_seed,
    )
    env2 = TomamichelEtAlKeyDistribution.get_instance_from_params(
        dict(env1.get_all_param_and_values())
    )

    assert env1.get_all_param_and_values() == env2.get_all_param_and_values()


@pytest.mark.parametrize(
    "protocol, expected_base_prob",
    [
        (
            TomamichelEtAlKeyDistribution(
                1 / 100, 1 / 100, 0.09, 100, 400, 192832
            ),
            1 / 3,
        ),
        (
            TomamichelEtAlKeyDistribution(
                1 / 100000, 1, 0.000009, 10000, 4, 3344303222
            ),
            1 / (1 + 1 / np.sqrt(2500)),
        ),
        (
            TomamichelEtAlKeyDistribution(
                1 / 10100110, 0.32432423, 0.2343242, 999, 111, 343434349
            ),
            0.75,
        ),
    ],
)
def test_alice_state_preparation_tomamichel(
    protocol: TomamichelEtAlKeyDistribution, expected_base_prob: float
):
    preparation_channel = protocol.alice_state_preparation_channel()

    state = DensityMatrix.from_label("000")
    state = state.evolve(preparation_channel, range(3))

    # Chooses base with right prob
    base_choice_space = partial_trace(state, [0, 2])
    assert np.allclose(
        base_choice_space.data[1, 1],
        expected_base_prob,
    )

    # Chooses bit with 50/50 prob
    bit_choice_space = partial_trace(state, [1, 2])
    assert np.allclose(bit_choice_space.data[0, 0], 1 / 2)

    # Base choice and bit choice are perfectly correlated with transmitted state
    for sub_state, expected in [
        ("00", "0"),
        ("01", "1"),
        ("10", "+"),
        ("11", "-"),
    ]:
        projector = Operator(Statevector.from_label(sub_state))
        projector = Kraus(projector)

        projected_state = state.evolve(projector, [0, 1])
        projected_state = partial_trace(projected_state, [0, 1])
        projected_state /= projected_state.trace()

        assert np.allclose(
            projected_state, DensityMatrix.from_label(expected)
        )

    assert np.allclose(
        partial_trace(state, [0, 1]),
        DensityMatrix(np.array([[1 / 2, 0], [0, 1 / 2]])),
    )


@pytest.mark.parametrize(
    "protocol, expected_base_prob",
    [
        (
            TomamichelEtAlKeyDistribution(
                1 / 100, 1 / 100, 0.09, 100, 400, 192832
            ),
            1 / 3,
        ),
        (
            TomamichelEtAlKeyDistribution(
                1 / 100000, 1, 0.000009, 10000, 4, 3344303222
            ),
            1 / (1 + 1 / np.sqrt(2500)),
        ),
        (
            TomamichelEtAlKeyDistribution(
                1 / 10100110, 0.32432423, 0.2343242, 999, 111, 343434349
            ),
            0.75,
        ),
    ],
)
def test_bob_state_measurement_tomamichel(
    protocol: TomamichelEtAlKeyDistribution, expected_base_prob: float
):
    preparation_channel = protocol.bob_state_measurement_channel()

    state = DensityMatrix.from_label("00")
    state = state.evolve(preparation_channel, range(2))

    # Chooses base with 50/50 prob
    base_choice_space = partial_trace(state, [1])
    assert np.allclose(base_choice_space.data[1, 1], expected_base_prob)

    # Base choice and bit choice are perfectly correlated with transmitted state
    for sub_state, expected in [
        ("0", "0"),
        ("1", "+"),
    ]:
        projector = Operator(Statevector.from_label(sub_state))
        projector = Kraus(projector)

        projected_state = state.evolve(projector, [0])
        projected_state = partial_trace(projected_state, [0])
        projected_state /= projected_state.trace()

        assert np.allclose(
            projected_state, DensityMatrix.from_label(expected)
        )


def test_num_segments_tomamichel():
    assert (
        TomamichelEtAlKeyDistribution(0, 0, 0, 0, 0, 0).get_num_segments()
        == 2
    )


tom_post_state_preparation_system = System()
tom_post_state_preparation_system.add_qubits(list(TomamichelEtAlQubitLabels))


@pytest.mark.parametrize(
    "protocol, segment_number,curr_system,expected_system_transmitted,expected_transmitted",
    [
        (
            TomamichelEtAlKeyDistribution(
                1 / 100, 1 / 100, 0.09, 100, 400, 192832
            ),
            0,
            None,
            DensityMatrix(np.array([[1.0 / 2.0, 0.0], [0.0, 1.0 / 2.0]])),
            [BB84QubitLabels.TRANSMITTED],
        ),
        (
            TomamichelEtAlKeyDistribution(
                1 / 100, 1 / 1000, 0.09, 1000, 40000, 1233454121157876
            ),
            1,
            deepcopy(tom_post_state_preparation_system),
            None,
            [],
        ),
        (
            TomamichelEtAlKeyDistribution(
                1 / 1800, 1 / 100900, 0.0989, 1000, 40000, 33333221
            ),
            0,
            None,
            DensityMatrix(np.array([[1.0 / 2.0, 0.0], [0.0, 1.0 / 2.0]])),
            [BB84QubitLabels.TRANSMITTED],
        ),
        (
            TomamichelEtAlKeyDistribution(
                1 / 188900, 1 / 100, 0.09, 10770, 400, 213213213
            ),
            1,
            deepcopy(tom_post_state_preparation_system),
            None,
            [],
        ),
        (
            TomamichelEtAlKeyDistribution(1, 1 / 99, 0.123, 100, 4700, 99888),
            0,
            None,
            DensityMatrix(np.array([[1.0 / 2.0, 0], [0, 1.0 / 2.0]])),
            [BB84QubitLabels.TRANSMITTED],
        ),
        (
            TomamichelEtAlKeyDistribution(
                7 / 9100, 1 / 1800, 0.809, 1080, 400, 9987789
            ),
            1,
            deepcopy(tom_post_state_preparation_system),
            None,
            [],
        ),
    ],
)
def test_applying_protocol_segments_tomamichel(
    protocol: TomamichelEtAlKeyDistribution,
    segment_number: int,
    curr_system: System,
    expected_system_transmitted: DensityMatrix,
    expected_transmitted: list[str],
):
    modified_system, transmitted = protocol.apply_protocol_segment(
        segment_number, curr_system
    )

    assert transmitted == expected_transmitted

    if len(transmitted) > 0:
        sub_space = partial_trace(
            modified_system.state,
            [
                modified_system.labels.index(a)
                for a in modified_system.labels
                if a not in transmitted
            ],
        )

        assert np.allclose(sub_space, expected_system_transmitted)


@pytest.mark.parametrize(
    "protocol, expected",
    [
        (
            TomamichelEtAlKeyDistribution(
                1 / 100, 1 / 100, 1 / 100, 5000, 100, 233244
            ),
            0.233630617664,
        ),
        (
            TomamichelEtAlKeyDistribution(
                1 / 100, 1 / 1000, 1 / 100, 5000, 100, 233244
            ),
            0.233630617664,
        ),
        (
            TomamichelEtAlKeyDistribution(
                1 / 100, 1 / 100, 1 / 100, 500, 100, 233244
            ),
            0.253407984252,
        ),
        (
            TomamichelEtAlKeyDistribution(
                1 / 1000, 1 / 1000, 1 / 2, 1000000, 10, 2232332
            ),
            0.914389212285,
        ),
        (
            TomamichelEtAlKeyDistribution(
                1, 1 / 10, 1 / 1000, 10000, 230, 2232332
            ),
            0.0556453273098,
        ),
        (
            TomamichelEtAlKeyDistribution(
                1 / 230, 1 / 10, 1 / 1000, 10000, 700, 2232332
            ),
            0.0968783062948,
        ),
    ],
)
def test_compute_fluctuations_tomamichel(
    protocol: TomamichelEtAlKeyDistribution,
    expected: int,
):
    assert np.allclose(protocol.compute_fluctuations(), expected)


@pytest.mark.parametrize(
    "protocol, error_rate, leaked, expected",
    [
        (
            TomamichelEtAlKeyDistribution(
                1 / 100, 1 / 100, 1 / 100, 5000, 100, 233244
            ),
            0,
            0,
            973,
        ),
        (
            TomamichelEtAlKeyDistribution(
                1 / 100, 1 / 100, 1 / 100, 5000, 100, 233244
            ),
            0.2,
            0,
            0,
        ),
        (
            TomamichelEtAlKeyDistribution(
                1 / 100, 1 / 100, 1 / 100, 5000, 100, 233244
            ),
            0.0001,
            123,
            850,
        ),
        (
            TomamichelEtAlKeyDistribution(
                1 / 1000, 1 / 1000, 1 / 2, 1000000, 10, 2232332
            ),
            0,
            0,
            0,
        ),
        (
            TomamichelEtAlKeyDistribution(
                1, 1 / 10, 1 / 1000, 10000, 230, 2232332
            ),
            1,
            0,
            0,
        ),
        (
            TomamichelEtAlKeyDistribution(
                1, 1 / 10, 1 / 1000, 10000, 230, 2232332
            ),
            0.000043334,
            1123,
            5732,
        ),
    ],
)
def test_get_max_key_length_tomamichel(
    protocol: TomamichelEtAlKeyDistribution,
    error_rate: float,
    leaked: int,
    expected: int,
):
    assert protocol.get_max_key_length(error_rate, leaked) == expected


@pytest.mark.parametrize(
    "protocol, all_measurements, labels, expected",
    [
        (
            TomamichelEtAlKeyDistribution(
                1 / 100, 1 / 100, 1 / 100, 5, 4, 2343434
            ),
            [
                "0000",
                "0001",
                "0010",
                "0011",
                "0100",
                "0101",
                "0110",
                "0111",
                "1000",
                "1001",
                "1010",
                "1011",
                "1100",
                "1101",
                "1110",
                "1111",
                "1011",
            ],
            [
                TomamichelEtAlQubitLabels.ALICE_BASE_CHOICE,
                TomamichelEtAlQubitLabels.ALICE_BIT_CHOICE,
                TomamichelEtAlQubitLabels.BOB_BASE_CHOICE,
                TomamichelEtAlQubitLabels.TRANSMITTED,
            ],
            True,
        ),
        (
            TomamichelEtAlKeyDistribution(
                1 / 100, 1 / 100, 1 / 100, 5, 4, 2343434
            ),
            [
                "0000",
                "0001",
                "0010",
                "0011",
                "0100",
                "0101",
                "0110",
                "0111",
                "1000",
                "1001",
                "1010",
                "1011",
                "1100",
                "1101",
                "1110",
                "1111",
                "1001",
            ],
            [
                TomamichelEtAlQubitLabels.ALICE_BASE_CHOICE,
                TomamichelEtAlQubitLabels.ALICE_BIT_CHOICE,
                TomamichelEtAlQubitLabels.BOB_BASE_CHOICE,
                TomamichelEtAlQubitLabels.TRANSMITTED,
            ],
            False,
        ),
    ],
)
def test_is_done_tomamichel(
    protocol: TomamichelEtAlKeyDistribution,
    all_measurements: list[str],
    labels: list[str],
    expected: bool,
):
    measurements: list[str] = []
    for m in all_measurements:
        measurements.append(m)
        protocol.is_done(measurements, labels)

    assert protocol.is_done(measurements, labels) == expected


@pytest.mark.parametrize(
    "protocol, all_measurements, labels, expected",
    [
        (
            TomamichelEtAlKeyDistribution(
                1 / 100, 1 / 100, 1 / 100, 5, 4, 2343434
            ),
            [
                "0000",
                "0001",
                "0010",
                "0011",
                "0100",
                "0101",
                "0110",
                "0111",
                "1000",
                "1001",
                "1010",
                "1011",
                "1100",
                "1101",
                "1110",
                "1111",
                "1011",
            ],
            [
                TomamichelEtAlQubitLabels.ALICE_BASE_CHOICE,
                TomamichelEtAlQubitLabels.ALICE_BIT_CHOICE,
                TomamichelEtAlQubitLabels.BOB_BASE_CHOICE,
                TomamichelEtAlQubitLabels.TRANSMITTED,
            ],
            True,
        ),
        (
            TomamichelEtAlKeyDistribution(
                1 / 100, 1 / 100, 1 / 100, 5, 4, 2343434
            ),
            [
                "0000",
                "0001",
                "0010",
                "0011",
                "0100",
                "0101",
                "0110",
                "0111",
                "1000",
                "1001",
                "1010",
                "1011",
                "1100",
                "1101",
                "1110",
                "1111",
                "1001",
            ],
            [
                TomamichelEtAlQubitLabels.ALICE_BASE_CHOICE,
                TomamichelEtAlQubitLabels.ALICE_BIT_CHOICE,
                TomamichelEtAlQubitLabels.BOB_BASE_CHOICE,
                TomamichelEtAlQubitLabels.TRANSMITTED,
            ],
            False,
        ),
    ],
)
def test_reset_internal_state_tomamichel(
    protocol: TomamichelEtAlKeyDistribution,
    all_measurements: list[str],
    labels: list[str],
    expected: bool,
):
    measurements: list[str] = []
    for m in all_measurements:
        measurements.append(m)
        protocol.is_done(measurements, labels)

    assert (
        protocol.curr_detection_len > 0
        and protocol.curr_bloc_len > 0
        and protocol.has_made_measurement == True
    )

    protocol.reset_internal_state()
    assert (
        protocol.curr_bloc_len == 0
        and protocol.curr_detection_len == 0
        and protocol.has_made_measurement == False
    )
    assert protocol.is_done(measurements, labels) == expected


@pytest.mark.parametrize(
    "protocol, measurements, labels, expected_bloc, expected_detection",
    [
        (
            TomamichelEtAlKeyDistribution(1 / 100, 1, 1 / 100, 4, 4, 132323),
            [
                "0000",
                "0001",
                "0010",
                "0011",
                "0100",
                "0101",
                "0110",
                "0111",
                "1000",
                "1001",
                "1010",
                "1011",
                "1100",
                "1101",
                "1110",
                "1111",
                "1011",
            ],
            [
                TomamichelEtAlQubitLabels.ALICE_BIT_CHOICE,
                TomamichelEtAlQubitLabels.ALICE_BASE_CHOICE,
                TomamichelEtAlQubitLabels.BOB_BASE_CHOICE,
                TomamichelEtAlQubitLabels.TRANSMITTED,
            ],
            [6, 7, 14, 15],
            [0, 1, 8, 9],
        ),
    ],
)
def test_get_bloc_and_detection_tomamichel(
    protocol: TomamichelEtAlKeyDistribution,
    measurements: list[str],
    labels: list[str],
    expected_bloc: list[int],
    expected_detection: list[int],
):
    computed_bloc, computed_detection = protocol.get_bloc_and_detection(
        measurements, labels
    )

    assert set(computed_bloc) == set(expected_bloc) and set(
        computed_detection
    ) == set(expected_detection)


@pytest.mark.parametrize(
    "protocol, measurements, labels, key_subset, detection, expected_error, expected_alice, expected_bob",
    [
        (
            TomamichelEtAlKeyDistribution(1 / 100, 1, 1 / 100, 4, 4, 132323),
            [
                "0000",
                "0001",
                "0010",
                "0011",
                "0100",
                "0101",
                "0110",
                "0111",
                "1000",
                "1001",
                "1010",
                "1011",
                "1100",
                "1101",
                "1110",
                "1111",
                "1011",
            ],
            [
                TomamichelEtAlQubitLabels.ALICE_BIT_CHOICE,
                TomamichelEtAlQubitLabels.ALICE_BASE_CHOICE,
                TomamichelEtAlQubitLabels.BOB_BASE_CHOICE,
                TomamichelEtAlQubitLabels.TRANSMITTED,
            ],
            [6, 14, 15],
            [0, 1, 8, 9],
            1 / 2 + 1.81973854004,
            "011",
            "001",
        ),
    ],
)
def test_get_raw_key_and_error_rate_tomamichel(
    protocol: TomamichelEtAlKeyDistribution,
    measurements: list[str],
    labels: list[str],
    key_subset: np.ndarray[tuple[int], np.dtype[np.integer]],
    detection: list[int],
    expected_error: float,
    expected_alice: str,
    expected_bob: str,
):
    alice, bob, error = protocol.get_raw_keys_and_error_rate(
        measurements, labels, key_subset, detection
    )

    assert (
        alice == expected_alice
        and bob == expected_bob
        and np.allclose([error], [expected_error])
    )


@pytest.mark.parametrize(
    "protocol, measurements, labels",
    [
        (
            TomamichelEtAlKeyDistribution(1 / 100, 1, 1 / 100, 2, 2, 132323),
            [
                "0000",
                "0001",
                "0010",
                "0011",
                "0100",
                "0101",
                "0110",
                "0111",
                "1000",
                "1001",
                "1010",
                "1011",
                "1100",
                "1101",
                "1110",
                "1111",
                "1011",
            ],
            [
                TomamichelEtAlQubitLabels.ALICE_BIT_CHOICE,
                TomamichelEtAlQubitLabels.ALICE_BASE_CHOICE,
                TomamichelEtAlQubitLabels.BOB_BASE_CHOICE,
                TomamichelEtAlQubitLabels.TRANSMITTED,
            ],
        )
    ],
)
def test_is_compute_raw_keys_deterministic_when_seed_fixed_tomamichel(
    protocol: TomamichelEtAlKeyDistribution,
    measurements: list[str],
    labels: list[str],
):
    a1, b1, err1 = protocol.compute_raw_keys(measurements, labels)
    a2, b2, err2 = protocol.compute_raw_keys(measurements, labels)

    assert a1 == a2 and b1 == b2 and np.allclose([err1], [err2])


@pytest.mark.parametrize(
    "prot1, prot2, measurements, labels",
    [
        (
            TomamichelEtAlKeyDistribution(1 / 100, 1, 1 / 100, 10, 4, 132323),
            TomamichelEtAlKeyDistribution(
                1 / 100, 1, 1 / 100, 10, 4, 23423423423423423
            ),
            [
                "0000",
                "0001",
                "0010",
                "0011",
                "0100",
                "0101",
                "0110",
                "0111",
                "1000",
                "1001",
                "1010",
                "0001",
                "0010",
                "0011",
                "0100",
                "0101",
                "0110",
                "0111",
                "1000",
                "0011",
                "0100",
                "0101",
                "1011",
                "1100",
                "1101",
                "1110",
                "1111",
                "0001",
                "0010",
                "0011",
                "0100",
                "0101",
                "0110",
                "0111",
                "1000",
                "0010",
                "0011",
                "0100",
                "0101",
                "0110",
                "0111",
                "1010",
                "0001",
                "0010",
                "0011",
                "0100",
                "0101",
                "0110",
                "0111",
                "1000",
                "1001",
                "1011",
            ],
            [
                TomamichelEtAlQubitLabels.ALICE_BIT_CHOICE,
                TomamichelEtAlQubitLabels.ALICE_BASE_CHOICE,
                TomamichelEtAlQubitLabels.BOB_BASE_CHOICE,
                TomamichelEtAlQubitLabels.TRANSMITTED,
            ],
        )
    ],
)
def test_is_compute_raw_keys_random_tomamichel(
    prot1: TomamichelEtAlKeyDistribution,
    prot2: TomamichelEtAlKeyDistribution,
    measurements: list[str],
    labels: list[str],
):
    a1, b1, err1 = prot1.compute_raw_keys(measurements, labels)
    a2, b2, err2 = prot2.compute_raw_keys(measurements, labels)

    assert a1 != a2 or b1 != b2 or not np.allclose([err1], [err2])


## Tomamichel eve --- TODO ADD MORE TESTS
@pytest.mark.parametrize(
    "prob, seed, bloc_size, detection_size",
    [
        (0.2, 232323, 23232, 554),
        (0.1233, 1231231, 123, 11),
        (1, 4545354, 123, 54),
    ],
)
def test_can_duplicate_bb84_tomamichel(
    prob: float, seed: int, bloc_size: int, detection_size: int
):
    eve1 = TomamichelEtAlEve(prob, seed, bloc_size, detection_size)
    eve2 = TomamichelEtAlEve.get_instance_from_params(
        dict(eve1.get_all_param_and_values())
    )
    assert eve1.get_all_param_and_values() == eve2.get_all_param_and_values()

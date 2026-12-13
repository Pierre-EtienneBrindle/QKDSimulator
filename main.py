"""Main code setup for data collection -- WILL BE CHANGED"""

from pathlib import Path
from itertools import product

import numpy as np
import matplotlib.pyplot as plt
import pandas as pd

from src.distribution import (
    DistributionProtocol,
    Environment,
    BB84KeyDistribution,
    TomamichelEtAlKeyDistribution,
    NoiselessEnvironment,
    SingleQubitAmplitudeDamping,
    SingleQubitDepolarization,
    BB84Eve,
    TomamichelEtAlEve,
    TomamichelEtAlParams,
    BB84Params,
    BB84EveParams,
    DepolarizingParams,
    AmplitudeDampingParams,
    TomamichelEtAlEveParams,
)
from src.reconciliation import CascadeProtocol, ReconciliationProtocol
from src.amplification import (
    ToeplitzAmplificationProtocol,
    AmplificationProtocol,
)
from src.execution import (
    execute_run_and_store,
    execute_reconciliation_and_store,
    execute_amplification_and_store,
    decompress_string,
)

from src.data_management import (
    check_if_folder_is_correct,
    setup_folder,
    save_db_in_folder,
    load_db_from_folder,
    DataBase,
    RunCols,
    RecCols,
    AmpCols,
    DistParamsCols,
    EnvParamsCols,
)

from src.visualisation import (
    get_key_rate_before_reconciliation_plot,
    get_error_rate_plot,
    get_final_key_size_plot,
    get_final_key_rate_plot,
)

ALL_DISTRIBUTION_PROTOCOLS: list[type[DistributionProtocol]] = [
    BB84KeyDistribution,
    TomamichelEtAlKeyDistribution,
]
KEY_LENGTH_PARAMS: dict[type[DistributionProtocol] : str] = {
    BB84KeyDistribution: BB84Params.TARGET_KEY_SIZE,
    TomamichelEtAlKeyDistribution: TomamichelEtAlParams.BLOC_SIZE,
}

ALL_ENVIRONMENTS: list[type[Environment]] = [
    NoiselessEnvironment,
    SingleQubitAmplitudeDamping,
    SingleQubitDepolarization,
    BB84Eve,
    TomamichelEtAlEve,
]

ENVIRONMENT_PROB_PARAMS: dict[type[Environment] : str] = {
    SingleQubitDepolarization: DepolarizingParams.PROBABILITY,
    SingleQubitAmplitudeDamping: AmplitudeDampingParams.PROBABILITY,
    TomamichelEtAlEve: TomamichelEtAlEveParams.ATTACK_PROBABILITY,
    BB84Eve: BB84EveParams.ATTACK_PROBABILITY,
}

ALL_RECONCILIATION_PROTOCOLS: list[type[ReconciliationProtocol]] = [
    CascadeProtocol
]

ALL_AMPLIFICATION_PROTOCOLS: list[type[AmplificationProtocol]] = [
    ToeplitzAmplificationProtocol
]


def initialize_matplotlib() -> None:
    """Initializes matplotlib to work for the graphic generation"""
    plt.rcParams.update(
        {
            "text.usetex": True,
            "font.family": "sans-serif",
            "text.latex.preamble": r"\usepackage{amsmath} \usepackage{amssymb} \usepackage{physics}",
        }
    )


def get_db(folder_path: Path) -> DataBase:
    """
    Gets the data base from the folder and loads in the environments and
    protocols. If the folder is unexistent and/or not setup correctly, it wil
    be created and setup correctly.

    :param db_folder_path: The path to the folder the database should contain
    :type db_folder_path: Path
    :return: The database
    :rtype: DataBase
    """

    if not check_if_folder_is_correct(folder_path):
        setup_folder(folder_path)
    db = load_db_from_folder(folder_path)

    db.load_distribution_protocols(ALL_DISTRIBUTION_PROTOCOLS)
    db.load_environments(ALL_ENVIRONMENTS)
    db.load_reconciliation_protocols(ALL_RECONCILIATION_PROTOCOLS)
    db.load_amplification_protocols(ALL_AMPLIFICATION_PROTOCOLS)

    return db


def print_run_info(
    prot: type[DistributionProtocol],
    env: type[Environment],
    **params,
):
    """Prints the information about a run to see progress"""
    print(
        f"Started simulation of protocol {prot.get_name()} with environment"
        + f"{env.get_name()}.\nParams : "
    )
    for name, val in params.items():
        print(f"param name : {name}\t\t value : {val}")


TARGETED_KEY_LENGTHS = [
    2_000,
    4_000,
    6_000,
    8_000,
    10_000,
]
NUM_REPETITIONS = 5
ENV_PROBS = [0.1, 0.2, 0.25, 0.9]


def simulate_BB84_no_noise(
    rng: np.random.Generator,
    db: DataBase,
    db_folder_path: Path,
) -> None:
    """Simulates BB84 QKD with no noise"""
    env = NoiselessEnvironment()
    for key_length in TARGETED_KEY_LENGTHS:
        seeds = rng.integers(2**32, size=NUM_REPETITIONS)

        print_run_info(
            BB84KeyDistribution,
            NoiselessEnvironment,
            key_length=key_length,
        )

        for seed in seeds:
            prot = BB84KeyDistribution(
                1 / 100,
                1 / 100,
                0.09,
                key_length,
                seed,
            )
            execute_run_and_store(prot, env, db)

        save_db_in_folder(db, db_folder_path)


def simulate_BB84_with_Eve(
    rng: np.random.Generator,
    db: DataBase,
    db_folder_path: Path,
):
    """Simulates the BB84 with it's own Eve"""
    for eve_attack_prob in ENV_PROBS:
        for key_length in TARGETED_KEY_LENGTHS:
            seeds = rng.integers(2**32, size=NUM_REPETITIONS)

            print_run_info(
                BB84KeyDistribution,
                BB84Eve,
                eve_attack_probability=eve_attack_prob,
                key_length=key_length,
            )

            for seed in seeds:
                eve = BB84Eve(eve_attack_prob, seed)
                prot = BB84KeyDistribution(
                    1 / 100,
                    1 / 100,
                    0.09,
                    key_length,
                    seed,
                )
                execute_run_and_store(prot, eve, db)

            save_db_in_folder(db, db_folder_path)


def simulate_BB84_with_amplitude_damping(
    rng: np.random.Generator, db: DataBase, db_folder_path: Path
):
    """Simulates the BB84 with single qubit amplitude damping"""
    for prob in ENV_PROBS:
        env = SingleQubitAmplitudeDamping(prob)
        for key_length in TARGETED_KEY_LENGTHS:
            seeds = rng.integers(2**32, size=NUM_REPETITIONS)

            print_run_info(
                BB84KeyDistribution,
                SingleQubitAmplitudeDamping,
                env_prob=prob,
                key_length=key_length,
            )

            for seed in seeds:
                prot = BB84KeyDistribution(
                    1 / 100,
                    1 / 100,
                    0.09,
                    key_length,
                    seed,
                )
                execute_run_and_store(prot, env, db)

            save_db_in_folder(db, db_folder_path)


def simulate_BB84_with_depolarization(
    rng: np.random.Generator, db: DataBase, db_folder_path: Path
):
    """Simulates the BB84 with single qubit depolarization"""
    for prob in ENV_PROBS:
        env = SingleQubitDepolarization(prob)
        for key_length in TARGETED_KEY_LENGTHS:
            seeds = rng.integers(2**32, size=NUM_REPETITIONS)

            print_run_info(
                BB84KeyDistribution,
                SingleQubitDepolarization,
                env_prob=prob,
                key_length=key_length,
            )

            for seed in seeds:
                prot = BB84KeyDistribution(
                    1 / 100,
                    1 / 100,
                    0.09,
                    key_length,
                    seed,
                )
                execute_run_and_store(prot, env, db)

            save_db_in_folder(db, db_folder_path)


def simulate_Tomamichel_no_noise(
    rng: np.random.Generator,
    db: DataBase,
    db_folder_path: Path,
) -> None:
    """Simulates Tomamichel et al. QKD with no noise"""
    env = NoiselessEnvironment()
    for bloc_size in TARGETED_KEY_LENGTHS:
        detection_size = bloc_size // 4
        seeds = rng.integers(2**32, size=NUM_REPETITIONS)

        print_run_info(
            TomamichelEtAlKeyDistribution,
            NoiselessEnvironment,
            bloc_size=bloc_size,
            detection_size=detection_size,
        )

        for seed in seeds:
            prot = TomamichelEtAlKeyDistribution(
                1 / 100,
                1 / 100,
                0.09,
                bloc_size,
                detection_size,
                seed,
            )
            execute_run_and_store(prot, env, db)

        save_db_in_folder(db, db_folder_path)


def simulate_Tomamichel_with_Eve(
    rng: np.random.Generator,
    db: DataBase,
    db_folder_path: Path,
):
    """Simulates the Tomamichel et al. with it's own Eve"""
    for eve_attack_prob in ENV_PROBS:
        for bloc_size in TARGETED_KEY_LENGTHS:
            detection_size = bloc_size // 4
            seeds = rng.integers(2**32, size=NUM_REPETITIONS)

            print_run_info(
                TomamichelEtAlKeyDistribution,
                TomamichelEtAlEve,
                eve_attack_probability=eve_attack_prob,
                bloc_size=bloc_size,
                detection_size=detection_size,
            )

            for seed in seeds:
                eve = TomamichelEtAlEve(
                    eve_attack_prob,
                    seed,
                    bloc_size,
                    detection_size,
                )
                prot = TomamichelEtAlKeyDistribution(
                    1 / 100,
                    1 / 100,
                    0.09,
                    bloc_size,
                    detection_size,
                    seed,
                )
                execute_run_and_store(prot, eve, db)

            save_db_in_folder(db, db_folder_path)


def simulate_Tomamichel_with_amplitude_damping(
    rng: np.random.Generator, db: DataBase, db_folder_path: Path
):
    """Simulates the Tomamichel et al. with single qubit amplitude damping"""
    for prob in ENV_PROBS:
        env = SingleQubitAmplitudeDamping(prob)
        for bloc_size in TARGETED_KEY_LENGTHS:
            detection_size = bloc_size // 4
            seeds = rng.integers(2**32, size=NUM_REPETITIONS)

            print_run_info(
                TomamichelEtAlKeyDistribution,
                SingleQubitAmplitudeDamping,
                env_prob=prob,
                bloc_size=bloc_size,
                detection_size=detection_size,
            )

            for seed in seeds:
                prot = TomamichelEtAlKeyDistribution(
                    1 / 100,
                    1 / 100,
                    0.09,
                    bloc_size,
                    detection_size,
                    seed,
                )
                execute_run_and_store(prot, env, db)

            save_db_in_folder(db, db_folder_path)


def simulate_Tomamichel_with_depolarization(
    rng: np.random.Generator,
    db: DataBase,
    db_folder_path: Path,
):
    """Simulates the Tomamichel et al. with single qubit depolarization"""
    for prob in ENV_PROBS:
        env = SingleQubitDepolarization(prob)
        for bloc_size in TARGETED_KEY_LENGTHS:
            detection_size = bloc_size // 4
            seeds = rng.integers(2**32, size=NUM_REPETITIONS)

            print_run_info(
                TomamichelEtAlKeyDistribution,
                SingleQubitDepolarization,
                env_prob=prob,
                bloc_size=bloc_size,
                detection_size=detection_size,
            )

            for seed in seeds:
                prot = TomamichelEtAlKeyDistribution(
                    1 / 100,
                    1 / 100,
                    0.09,
                    bloc_size,
                    detection_size,
                    seed,
                )
                execute_run_and_store(prot, env, db)

            save_db_in_folder(db, db_folder_path)


def reconciliate_keys(
    db: DataBase,
    db_folder_path: Path,
    ids: list[int],
    rng: np.random.Generator,
) -> None:
    BATCH_SIZE = 200
    delta = 0

    for run_id in ids:
        execute_reconciliation_and_store(
            db,
            CascadeProtocol(rng.integers(0, 2**32 - 1, 1)[0], 10, 0.8, 5, 3),
            run_id,
        )
        delta += 1
        if delta >= BATCH_SIZE:
            save_db_in_folder(db, db_folder_path)
            delta = 0

    save_db_in_folder(db, db_folder_path)


def amplify_keys(
    db: DataBase,
    db_folder_path: Path,
    ids: list[int],
    rng: np.random.Generator,
) -> None:
    BATCH_SIZE = 500
    delta = 0

    for rec_id in ids:
        execute_amplification_and_store(
            db,
            ToeplitzAmplificationProtocol(rng.integers(0, 2**32 - 1, 1)[0]),
            rec_id,
        )
        delta += 1
        if delta >= BATCH_SIZE:
            save_db_in_folder(db, db_folder_path)
            delta = 0

    save_db_in_folder(db, db_folder_path)


def generate_data(db: DataBase, folder_path: Path):

    rng = np.random.default_rng()

    simulate_BB84_no_noise(rng, db, folder_path)
    simulate_Tomamichel_no_noise(rng, db, folder_path)

    simulate_BB84_with_Eve(rng, db, folder_path)
    simulate_Tomamichel_with_Eve(rng, db, folder_path)

    simulate_BB84_with_amplitude_damping(rng, db, folder_path)
    simulate_Tomamichel_with_amplitude_damping(rng, db, folder_path)

    simulate_BB84_with_depolarization(rng, db, folder_path)
    simulate_Tomamichel_with_depolarization(rng, db, folder_path)

    not_reconciled = db.run[
        ~db.run[RunCols.ID].isin(db.reconciliation[RecCols.RUN_ID])
    ]

    reconciliate_keys(
        db, folder_path, not_reconciled[RunCols.ID].to_list(), rng
    )

    not_amplified = db.reconciliation[
        ~db.reconciliation[RecCols.ID].isin(
            db.amplification[AmpCols.RECONCILIATION_ID]
        )
    ]

    amplify_keys(db, folder_path, not_amplified[RecCols.ID].to_list(), rng)


def generate_figures(db: DataBase, folder_path: Path):
    colors = {
        TomamichelEtAlKeyDistribution: "g",
        BB84KeyDistribution: "b",
        CascadeProtocol: "r",
    }

    renaming = {
        BB84KeyDistribution: "BB84",
        TomamichelEtAlKeyDistribution: r"Tomamichel \textit{et al.}",
        BB84Eve: "Eve against BB84",
        TomamichelEtAlEve: r"Tomamichel \textit{et al.}",
        SingleQubitAmplitudeDamping: "Single qubit amplitude damping",
        SingleQubitDepolarization: "Single qubit depolarization",
        NoiselessEnvironment: "Perfect environment",
        CascadeProtocol: "Cascade",
    }

    _, fig = get_key_rate_before_reconciliation_plot(
        db,
        ALL_DISTRIBUTION_PROTOCOLS,
        KEY_LENGTH_PARAMS,
        colors=colors,
        renaming=renaming,
        theoretical_functions={BB84KeyDistribution: lambda x: 1 / 4},
    )

    fig.savefig(folder_path / "raw_key_rate.pdf", bbox_inches="tight")
    plt.close()

    for env in ALL_ENVIRONMENTS:
        if env == NoiselessEnvironment:
            continue

        _, fig = get_error_rate_plot(
            db,
            env,
            ALL_DISTRIBUTION_PROTOCOLS,
            ENVIRONMENT_PROB_PARAMS[env],
            KEY_LENGTH_PARAMS,
            max(TARGETED_KEY_LENGTHS),
            colors=colors,
            renaming=renaming,
        )

        if fig is not None:
            fig.savefig(
                folder_path / f"{env.get_name()}_error_rate.pdf",
                bbox_inches="tight",
            )
            plt.close()

        _, fig = get_final_key_size_plot(
            db,
            ALL_AMPLIFICATION_PROTOCOLS[0],
            ALL_RECONCILIATION_PROTOCOLS[0],
            env,
            ALL_DISTRIBUTION_PROTOCOLS,
            ENVIRONMENT_PROB_PARAMS[env],
            KEY_LENGTH_PARAMS,
            max(TARGETED_KEY_LENGTHS),
            colors=colors,
            renaming=renaming,
        )

        if fig is not None:
            key_size_fn = "_".join(
                [
                    ALL_AMPLIFICATION_PROTOCOLS[0].get_name(),
                    ALL_RECONCILIATION_PROTOCOLS[0].get_name(),
                    env.get_name(),
                    "final_key_size.pdf",
                ]
            )
            fig.savefig(
                folder_path / key_size_fn,
                bbox_inches="tight",
            )
            plt.close()

        _, fig = get_final_key_rate_plot(
            db,
            ALL_AMPLIFICATION_PROTOCOLS[0],
            ALL_RECONCILIATION_PROTOCOLS[0],
            env,
            ALL_DISTRIBUTION_PROTOCOLS,
            ENVIRONMENT_PROB_PARAMS[env],
            KEY_LENGTH_PARAMS,
            max(TARGETED_KEY_LENGTHS),
            colors=colors,
            renaming=renaming,
        )
        if fig is not None:
            key_rate_fn = "_".join(
                [
                    ALL_AMPLIFICATION_PROTOCOLS[0].get_name(),
                    ALL_RECONCILIATION_PROTOCOLS[0].get_name(),
                    env.get_name(),
                    "final_key_rate.pdf",
                ]
            )

            fig.savefig(
                folder_path / key_rate_fn,
                bbox_inches="tight",
            )
            plt.close()


def print_wrong_final_key_rate(db: DataBase):
    for key_length, dist_prot in product(
        TARGETED_KEY_LENGTHS, ALL_DISTRIBUTION_PROTOCOLS
    ):
        correct_len_params = db.distribution_params[
            (
                db.distribution_params[DistParamsCols.NAME]
                == KEY_LENGTH_PARAMS[dist_prot]
            )
            & (db.distribution_params[DistParamsCols.VALUE] == key_length)
        ]

        dist_prot_runs = db.run[
            db.run[RunCols.PROTOCOL_NAME] == dist_prot.get_name()
        ]

        RUN_SUFFIX = "_run"
        PARAM_SUFFIX = "_param"
        REC_SUFFIX = "_rec"
        AMP_SUFFIX = "_amp"

        dist_prot_runs = dist_prot_runs.add_suffix(RUN_SUFFIX)
        correct_len_params = correct_len_params.add_suffix(PARAM_SUFFIX)

        kept_runs = pd.merge(
            dist_prot_runs,
            correct_len_params,
            left_on=RunCols.ID + RUN_SUFFIX,
            right_on=DistParamsCols.RUN_ID + PARAM_SUFFIX,
            how="inner",
        )

        rec_prot_res = db.reconciliation[
            db.reconciliation[RecCols.PROTOCOL_NAME]
            == ALL_RECONCILIATION_PROTOCOLS[0].get_name()
        ]

        rec_prot_res = rec_prot_res.add_suffix(REC_SUFFIX)

        kept_runs = pd.merge(
            kept_runs,
            rec_prot_res,
            left_on=RunCols.ID + RUN_SUFFIX,
            right_on=RecCols.RUN_ID + REC_SUFFIX,
            how="inner",
        )

        amp_prot_res = db.amplification[
            db.amplification[AmpCols.PROTOCOL_NAME]
            == ALL_AMPLIFICATION_PROTOCOLS[0].get_name()
        ]

        amp_prot_res = amp_prot_res.add_suffix(AMP_SUFFIX)

        kept_runs = pd.merge(
            kept_runs,
            amp_prot_res,
            left_on=RecCols.ID + REC_SUFFIX,
            right_on=AmpCols.RECONCILIATION_ID + AMP_SUFFIX,
            how="inner",
        )

        nb_invalid = sum(
            1 if a != b and a != "" and b != "" else 0
            for a, b in zip(
                kept_runs[AmpCols.ALICE_KEY + AMP_SUFFIX],
                kept_runs[AmpCols.BOB_KEY + AMP_SUFFIX],
            )
        )

        print(
            f"Protocol : {dist_prot.get_name()}, key length : {key_length},"
            + f" wrong_key_rate : {nb_invalid / max(len(kept_runs),1)}, has"
            + f" kept runs : {len(kept_runs)}"
        )


def print_delta_error_depolarizing_channel_with_tomamichel_protocol(
    db: DataBase,
):
    tomamichel_depolarizing_runs = db.run[
        (
            db.run[RunCols.PROTOCOL_NAME]
            == TomamichelEtAlKeyDistribution.get_name()
        )
        & (
            db.run[RunCols.ENVIRONMENT_NAME]
            == SingleQubitDepolarization.get_name()
        )
    ]

    ids_run_with_max_n = db.distribution_params[
        (
            db.distribution_params[DistParamsCols.NAME]
            == KEY_LENGTH_PARAMS[TomamichelEtAlKeyDistribution]
        )
        & (
            db.distribution_params[DistParamsCols.VALUE]
            == max(TARGETED_KEY_LENGTHS)
        )
    ][DistParamsCols.RUN_ID].unique()

    tomamichel_depolarizing_max_n_runs = tomamichel_depolarizing_runs[
        tomamichel_depolarizing_runs[RunCols.ID].isin(ids_run_with_max_n)
    ]

    distance_to_real = np.array(
        [
            found
            - sum(
                a != b
                for a, b in zip(
                    decompress_string(alice_key), decompress_string(bob_key)
                )
            )
            / len(decompress_string(alice_key))
            for found, alice_key, bob_key in zip(
                tomamichel_depolarizing_max_n_runs[RunCols.ERROR_RATE],
                tomamichel_depolarizing_max_n_runs[RunCols.ALICE_KEY],
                tomamichel_depolarizing_max_n_runs[RunCols.BOB_KEY],
            )
        ]
    )

    fluctuations = TomamichelEtAlKeyDistribution(
        1 / 100,
        1 / 100,
        0.09,
        max(TARGETED_KEY_LENGTHS),
        max(TARGETED_KEY_LENGTHS) // 4,
        2,
    ).compute_fluctuations()

    print(
        f"Protocol : {TomamichelEtAlKeyDistribution.get_name()},"
        + f" key length : {max(TARGETED_KEY_LENGTHS)}, "
        + f" average distance to error : {np.average(distance_to_real)}, "
        + f" standard deviation : {np.std(distance_to_real)}, "
        + f" fluctuation is :{fluctuations}"
    )


def print_min_max_raw_key_rate(
    db: DataBase,
    dist_prot: type[DistributionProtocol],
):

    # Get the runs where the protocol was used
    run_infos = db.run[db.run[RunCols.PROTOCOL_NAME] == dist_prot.get_name()]

    # Get the value of the key_length parameter for each run
    param_infos = db.distribution_params[
        db.distribution_params[DistParamsCols.RUN_ID].isin(
            run_infos[RunCols.ID]
        )
    ]
    param_infos = param_infos[
        param_infos[DistParamsCols.NAME] == KEY_LENGTH_PARAMS[dist_prot]
    ]

    # Merge the tables together
    merged = pd.merge(
        run_infos,
        param_infos,
        left_on=RunCols.ID,
        right_on=DistParamsCols.RUN_ID,
        how="inner",
    )

    points = [
        (length, len(decompress_string(key)) / nb_qubits)
        for nb_qubits, key, length in zip(
            merged[RunCols.NUM_ITERATIONS],
            merged[RunCols.ALICE_KEY],
            merged[DistParamsCols.VALUE],
        )
    ]

    min_len_stat = np.array(
        [x[1] for x in points if x[0] == min(TARGETED_KEY_LENGTHS)]
    )

    max_len_stat = np.array(
        [x[1] for x in points if x[0] == max(TARGETED_KEY_LENGTHS)]
    )

    print(f"Prot : {dist_prot.get_name()}")
    print(np.mean(min_len_stat), np.std(min_len_stat))
    print(np.mean(max_len_stat), np.std(max_len_stat))


def generate_statistics(db: DataBase):
    print_min_max_raw_key_rate(db, TomamichelEtAlKeyDistribution)
    print()
    print_min_max_raw_key_rate(db, BB84KeyDistribution)
    print()
    print_delta_error_depolarizing_channel_with_tomamichel_protocol(db)
    print()
    print_wrong_final_key_rate(db)


def main():
    """Main function"""

    initialize_matplotlib()

    db_folder_path = Path.cwd() / "results"
    figures_folder_path = Path.cwd() / "figures"

    db = get_db(db_folder_path)

    # generate_data(db, db_folder_path)
    generate_figures(db, figures_folder_path)
    generate_statistics(db)


if __name__ == "__main__":
    main()

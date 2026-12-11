"""Main code setup for data collection -- WILL BE CHANGED"""

from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
import pandas as pd

from src.distribution import (
    DistributionProtocol,
    Environment,
    BB84KeyDistribution,
    TomamichelEtAlKeyDistribution,
    NoiselessEnvironment,
    SingleQbitAmplitudeDamping,
    SingleQbitDepolarization,
    BB84Eve,
    TomamichelEtAlEve,
    TomamichelEtAlParams,
    BB84Params,
    BB84EveParams,
    DepolarizingParams,
    AmplitudeDampingParams,
    TomamichelEtAlEveParams,
)
from src.reconciliation import CascadeProtocol
from src.amplification import ToeplitzAmplificationProtocol
from src.execution import (
    execute_run_and_store,
    execute_reconciliation_and_store,
    execute_amplification_and_store,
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
    get_plot_evolution_bad_key_post_reconciliation,
)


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

    dist_prots = [BB84KeyDistribution, TomamichelEtAlKeyDistribution]
    db.load_distribution_protocols(dist_prots)

    envs = [
        NoiselessEnvironment,
        SingleQbitAmplitudeDamping,
        SingleQbitDepolarization,
        BB84Eve,
        TomamichelEtAlEve,
    ]
    db.load_environments(envs)

    rec_prots = [CascadeProtocol]
    db.load_reconciliation_protocols(rec_prots)

    amp_prots = [ToeplitzAmplificationProtocol]
    db.load_amplification_protocols(amp_prots)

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
    # 2_000,
    # 4_000,
    # 6_000,
    # 8_000,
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
    """Simulates the BB84 with single qbit amplitude damping"""
    for prob in ENV_PROBS:
        env = SingleQbitAmplitudeDamping(prob)
        for key_length in TARGETED_KEY_LENGTHS:
            seeds = rng.integers(2**32, size=NUM_REPETITIONS)

            print_run_info(
                BB84KeyDistribution,
                SingleQbitAmplitudeDamping,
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
    """Simulates the BB84 with single qbit depolarization"""
    for prob in ENV_PROBS:
        env = SingleQbitDepolarization(prob)
        for key_length in TARGETED_KEY_LENGTHS:
            seeds = rng.integers(2**32, size=NUM_REPETITIONS)

            print_run_info(
                BB84KeyDistribution,
                SingleQbitDepolarization,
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
    """Simulates the Tomamichel et al. with single qbit amplitude damping"""
    for prob in ENV_PROBS:
        env = SingleQbitAmplitudeDamping(prob)
        for bloc_size in TARGETED_KEY_LENGTHS:
            detection_size = bloc_size // 4
            seeds = rng.integers(2**32, size=NUM_REPETITIONS)

            print_run_info(
                TomamichelEtAlKeyDistribution,
                SingleQbitAmplitudeDamping,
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
    """Simulates the Tomamichel et al. with single qbit depolarization"""
    for prob in ENV_PROBS:
        env = SingleQbitDepolarization(prob)
        for bloc_size in TARGETED_KEY_LENGTHS:
            detection_size = bloc_size // 4
            seeds = rng.integers(2**32, size=NUM_REPETITIONS)

            print_run_info(
                TomamichelEtAlKeyDistribution,
                SingleQbitDepolarization,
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


def main():
    """Main function"""

    initialize_matplotlib()

    db_folder_path = Path.cwd() / "results"
    figures_folder_path = Path.cwd() / "figures"

    db = get_db(db_folder_path)
    rng = np.random.default_rng()

    # simulate_BB84_no_noise(rng, db, db_folder_path)
    # simulate_Tomamichel_no_noise(rng, db, db_folder_path)

    # simulate_BB84_with_Eve(rng, db, db_folder_path)
    # simulate_Tomamichel_with_Eve(rng, db, db_folder_path)

    # simulate_BB84_with_amplitude_damping(rng, db, db_folder_path)
    # simulate_Tomamichel_with_amplitude_damping(rng, db, db_folder_path)

    # simulate_BB84_with_depolarization(rng, db, db_folder_path)
    # simulate_Tomamichel_with_depolarization(rng, db, db_folder_path)

    # not_reconciled = db.run[
    #    ~db.run[RunCols.ID].isin(db.reconciliation[RecCols.RUN_ID])
    # ]

    # reconciliate_keys(
    #    db, db_folder_path, not_reconciled[RunCols.ID].to_list(), rng
    # )

    # not_amplified = db.reconciliation[
    #    ~db.reconciliation[RecCols.ID].isin(
    #        db.amplification[AmpCols.RECONCILIATION_ID]
    #    )
    # ]

    # amplify_keys(db, db_folder_path, not_amplified[RecCols.ID].to_list(), rng)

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
        SingleQbitAmplitudeDamping: "Single qubit amplitude damping",
        SingleQbitDepolarization: "Single qubit depolarization",
        NoiselessEnvironment: "Perfect environment",
        CascadeProtocol: "Cascade",
    }

    key_length_params = {
        BB84KeyDistribution: BB84Params.TARGET_KEY_SIZE,
        TomamichelEtAlKeyDistribution: TomamichelEtAlParams.BLOC_SIZE,
    }

    dist_protocols = [
        TomamichelEtAlKeyDistribution,
        BB84KeyDistribution,
    ]

    # _, fig = get_key_rate_before_reconciliation_plot(
    #    db,
    #    dist_protocols,
    #    key_length_params,
    #    colors=colors,
    #    renaming=renaming,
    #    theoretical_functions={BB84KeyDistribution: lambda x: 1 / 4},
    # )

    # fig.savefig(figures_folder_path / "raw_key_rate.pdf")
    # plt.close()

    list_envs_param: list[tuple[Environment, str]] = [
        (SingleQbitDepolarization, DepolarizingParams.PROBABILITY),
        (SingleQbitAmplitudeDamping, AmplitudeDampingParams.PROBABILITY),
        (TomamichelEtAlEve, TomamichelEtAlEveParams.ATTACK_PROBABILITY),
        (BB84Eve, BB84EveParams.ATTACK_PROBABILITY),
    ]

    for env, prob_param in list_envs_param:
        _, fig = get_error_rate_plot(
            db,
            env,
            dist_protocols,
            prob_param,
            key_length_params,
            max(TARGETED_KEY_LENGTHS),
            colors=colors,
            renaming=renaming,
        )

        if fig is None:
            continue
        fig.savefig(figures_folder_path / f"{env.get_name()}_error_rate.pdf")
        plt.close()

        _, fig = get_final_key_size_plot(
            db,
            ToeplitzAmplificationProtocol,
            CascadeProtocol,
            env,
            dist_protocols,
            prob_param,
            key_length_params,
            max(TARGETED_KEY_LENGTHS),
            colors=colors,
            renaming=renaming,
        )
        if fig is None:
            continue

        fig.savefig(
            figures_folder_path
            / f"{ToeplitzAmplificationProtocol.get_name()}_{CascadeProtocol.get_name()}_{env.get_name()}_final_key_size.pdf"
        )
        plt.close()

        _, fig = get_final_key_rate_plot(
            db,
            ToeplitzAmplificationProtocol,
            CascadeProtocol,
            env,
            dist_protocols,
            prob_param,
            key_length_params,
            max(TARGETED_KEY_LENGTHS),
            colors=colors,
            renaming=renaming,
        )
        if fig is None:
            continue

        fig.savefig(
            figures_folder_path
            / f"{ToeplitzAmplificationProtocol.get_name()}_{CascadeProtocol.get_name()}_{env.get_name()}_final_key_rate.pdf"
        )
        plt.close()

        _, fig = get_plot_evolution_bad_key_post_reconciliation(
            db,
            CascadeProtocol,
            env,
            dist_protocols,
            prob_param,
            key_length_params,
            max(TARGETED_KEY_LENGTHS),
            colors=colors,
            renaming=renaming,
        )
        if fig is None:
            continue

        fig.savefig(
            figures_folder_path
            / f"{CascadeProtocol.get_name()}_{env.get_name()}_bad_count.pdf"
        )
        plt.close()


if __name__ == "__main__":
    main()

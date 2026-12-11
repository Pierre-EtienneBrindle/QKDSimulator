"""Module containing functions to produce plots with matplotlib"""

from typing import Callable, Any
from numbers import Number

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from matplotlib.axes import Axes

from src.data_management import (
    DataBase,
    RunCols,
    DistParamsCols,
    EnvParamsCols,
    RecCols,
    AmpCols,
)
from src.visualisation.models import PlotBoundariesData, AxisBoundariesData
from src.execution import decompress_string
from src.distribution import DistributionProtocol, Environment, GenDistParams
from src.record_management import Recordable
from src.reconciliation import ReconciliationProtocol
from src.amplification import AmplificationProtocol


def add_means_and_standard_deviations_to_plot(
    ax: Axes,
    boundaries: PlotBoundariesData,
    data: list[tuple[Number, Number]],
    **kwargs: dict[str, Any],
) -> None:
    """
    Adds the mean and the standard deviations of the points. IMPORTANT - Will
    modify the Axes object directly

    :param ax: The ax of the plot to update
    :type ax: Axes
    :param boundaries: The boundaries conditions for the plot. IMPORTANT -
        Will be modified to make sure the graph is adapted for the new curves
    :type boundaries: PlotBoundariesData
    :param data: The list of all the points to plot where the first value
        is the x coordinate and the second the y coordinate
    :type data: list[tuple[Number, Number]]
    :param kwargs: (OPTIONAL) Extra parameters to give to matplotlib for the
        different plots. IMPORTANT - write the name of the plot first, then
        the parameter. For more info see matplotlib.pyplot.plot's and matplotlib.pyplot.errorbar's
        documentations.
    :type kwargs: dict[str,Any]
    :rtype: None
    """
    ERROR_BAR_OVERHEAD = "errorbar_"
    PLOT_OVERHEAD = "plot_"

    categorized: dict[int, list[float]] = {}
    for n, rate in data:
        categorized.setdefault(n, [])
        categorized[n].append(rate)

    xs = np.array(sorted(list(categorized)))
    means = np.array([np.mean(categorized[x]) for x in xs])
    deviations = np.array([np.std(categorized[x]) for x in xs])

    errorbar_params: dict[str, Any] = {
        k[len(ERROR_BAR_OVERHEAD) :]: v
        for k, v in kwargs.items()
        if k[: len(ERROR_BAR_OVERHEAD)] == ERROR_BAR_OVERHEAD
    }

    plot_params: dict[str, Any] = {
        k[len(PLOT_OVERHEAD) :]: v
        for k, v in kwargs.items()
        if k[: len(PLOT_OVERHEAD)] == PLOT_OVERHEAD
    }

    ax.errorbar(xs, means, yerr=deviations, **errorbar_params)
    ax.plot(xs, means, **plot_params)

    boundaries.update(
        xs.min(),
        xs.max(),
        (means - deviations).min(),
        (means + deviations).max(),
    )


def add_smooth_function_to_plot(
    ax: Axes,
    boundaries: PlotBoundariesData,
    points: list[Number],
    min_nb_points: int,
    func: Callable[[Number], Number],
    **kwargs: dict[str, Any],
) -> None:
    """
    Adds the points of the function func on the graph. IMPORTANT - Will
    modify the axes directly.

    :param ax: The ax of the plot to update
    :type ax: Axes
    :param boundaries: The boundaries conditions for the plot. IMPORTANT -
        Will be modified to make sure the graph is adapted for the new curves
    :type boundaries: PlotBoundariesData
    :param points: The list of points (x coordinate) that needs to be plotted.
    :type points: list[Number]
    :param min_nb_points: The minimum number of points the curve needs to be
        smooth.
    :type min_nb_points: int
    :param func: The function to plot.
    :type func: Callable[[Number],Number]
    :param kwargs: The keyword args to give to the matplotlib plot function.
        For more information see matplotlib.pyplot.plot's documentations.
    :type kwargs: dict[str,Any]
    """
    xs = np.append(
        points,
        np.linspace(
            min(points),
            max(points),
            endpoint=True,
            num=min_nb_points,
        ),
    )
    xs = np.sort(xs)

    ys = np.array([func(x) for x in xs])

    ax.plot(xs, ys, **kwargs)

    boundaries.update(xs.min(), xs.max(), ys.min(), ys.max())


def get_key_rate_before_reconciliation_plot(
    db: DataBase,
    distribution_protocols: list[type[DistributionProtocol]],
    len_param_name: dict[type[DistributionProtocol], str],
    **kwargs: dict[str, Any],
) -> tuple[Axes, Figure]:
    """Produces a plot of the key rate in terms of the key length parameter
    of the protocol.

    :param db: The database to get the data from
    :type db: DataBase
    :param  distribution_protocols: The list of the names of the protocol to
        plot. Will be used to find the data inside the db and the other
        inputs.
    :type distribution_protocols: list[type[DistributionProtocol]]
    :param len_param_name: The name of the parameter that sets the key
        length during the distribution. IMPORTANT - Must be defined for all
        protocols in protocols
    :type len_param_name: dict[type[DistributionProtocol],str]
    :param kwargs: The optional keywords you can use.
    :type kwargs: dict[str,Any]
    :keyword dict[type[Recordable],str] colors: The colors to use for each
        protocol. If it's ot defined for a protocol, defaults to red.
    :keyword dict[Protocol,Callable[Number],Number] theoretical_functions: The
        theoretical functions of the key rate in terms of the key length
        parameter. If it's not defined for a protocol, defaults to None.
    :keyword dict[type[Recordable],str] renaming: The name to use for the labels of
        the plot. If it's not defined, defaults to the name in
        protocols.
    :return: The axis and the figure of the corresponding plot
    :rtype: tuple[Axes, Figure]"""
    fig, ax = plt.subplots()

    boundaries = PlotBoundariesData()

    colors: dict[type[Recordable], str] = kwargs.get("colors", {})
    theoretical_functions: dict[
        type[DistributionProtocol], Callable[[Number], Number]
    ] = kwargs.get("theoretical_functions", {})
    renaming: dict[type[Recordable], str] = kwargs.get("renaming", {})

    for dist_prot in distribution_protocols:
        # Get the runs where the protocol was used
        run_infos = db.run[
            db.run[RunCols.PROTOCOL_NAME] == dist_prot.get_name()
        ]

        # Get the value of the key_length parameter for each run
        param_infos = db.distribution_params[
            db.distribution_params[DistParamsCols.RUN_ID].isin(
                run_infos[RunCols.ID]
            )
        ]
        param_infos = param_infos[
            param_infos[DistParamsCols.NAME] == len_param_name[dist_prot]
        ]

        if len(run_infos) == 0 or len(param_infos) == 0:
            continue

        # Merge the tables together
        merged = pd.merge(
            run_infos,
            param_infos,
            left_on=RunCols.ID,
            right_on=DistParamsCols.RUN_ID,
            how="inner",
        )

        points = [
            (length, len(decompress_string(key)) / nb_qbits)
            for nb_qbits, key, length in zip(
                merged[RunCols.NUM_ITERATIONS],
                merged[RunCols.ALICE_KEY],
                merged[DistParamsCols.VALUE],
            )
        ]

        color = colors.get(dist_prot, "r")
        prot_name = renaming.get(dist_prot, dist_prot.get_name())
        theoretical = theoretical_functions.get(dist_prot, None)

        add_means_and_standard_deviations_to_plot(
            ax,
            boundaries,
            points,
            errorbar_color=color,
            errorbar_ecolor=color,
            errorbar_label=f"{prot_name} data",
            errorbar_fmt="o",
            plot_color=color,
            plot_linestyle="-.",
        )

        if theoretical is not None:

            add_smooth_function_to_plot(
                ax,
                boundaries,
                [p[0] for p in points],
                200,
                theoretical,
                color=color,
                linestyle=":",
                label=f"{prot_name} theoretical",
            )

    ax.set_xlim(*boundaries.get_x_boundaries())
    ax.set_ylim(*boundaries.get_y_boundaries())
    ax.set_xlabel(r"Key length's parameter $(n)$")
    ax.set_ylabel(r"Raw key rate $(r_{raw})$")
    ax.grid(True, linestyle="--")
    ax.legend()

    return ax, fig


def get_error_rate_plot(
    db: DataBase,
    environment: type[Environment],
    distribution_protocols: list[type[DistributionProtocol]],
    env_prob_param: str,
    key_len_params: dict[type[DistributionProtocol], str],
    target_len: int,
    **kwargs: dict[str, Any],
) -> tuple[Axes, Figure] | None:
    """Produces the error rate evolution plot for an environment.
    :param db: The database to get the data from
    :type db: DataBase
    :param environment: The name of the environment that causes the error
    :type environment : type[Environment]
    :param distribution_protocols: The list of the names of the protocol to plot the
        error rate evolution for
        Will be used to find the data inside the db and the other inputs.
    :type distribution_protocols: list[type[DistributionProtocol]]
    :param env_prob_param: The name of the parameter representing the
        probability of applying the environment
    :type env_prob_param: str
    :param key_len_params: The names of the parameter for the key length of
        each protocols.
    :type len_param_name : dict[type[DistributionProtocol],str]
    :param target_len: The key length to select in the db
    :type target_len: int
    :param kwargs: The optional keywords you can use.
    :type kwargs: dict[str,Any]
    :keyword dict[type[Recordable],str] colors: The colors to use for each
        protocol. If it's ot defined for a protocol, defaults to red.
    :keyword dict[type[Recordable],str] renaming: The name to use for the labels of
        the plot. If it's not defined, defaults to the name in protocols.
    :return: The axis and the figure of the corresponding plot
    :rtype: tuple[Axes, Figure] | None"""

    colors: dict[type[Recordable], str] = kwargs.get("colors", {})
    renaming: dict[type[Recordable], str] = kwargs.get("renaming", {})

    fig, ax = plt.subplots()

    boundaries = PlotBoundariesData(
        x=AxisBoundariesData(scaling=1.01),
        y=AxisBoundariesData(axis_min=0, min_is_smallest=True),
    )

    for dist_prot in distribution_protocols:

        run_infos = db.run[
            (db.run[RunCols.PROTOCOL_NAME] == dist_prot.get_name())
            & ((db.run[RunCols.ENVIRONMENT_NAME]) == environment.get_name())
        ]

        env_infos = db.environment_params[
            db.environment_params[EnvParamsCols.RUN_ID].isin(
                run_infos[RunCols.ID]
            )
            & (db.environment_params[EnvParamsCols.NAME] == env_prob_param)
        ]

        if len(run_infos) == 0 or len(env_infos) == 0:
            continue

        dist_params = db.distribution_params[
            (
                db.distribution_params[DistParamsCols.RUN_ID].isin(
                    run_infos[RunCols.ID]
                )
            )
            & (
                db.distribution_params[DistParamsCols.NAME]
                == key_len_params[dist_prot]
            )
            & (db.distribution_params[DistParamsCols.VALUE] == target_len)
        ]

        run_infos = run_infos[
            run_infos[RunCols.ID].isin(dist_params[DistParamsCols.RUN_ID])
        ]

        merged = pd.merge(
            run_infos,
            env_infos,
            left_on=RunCols.ID,
            right_on=EnvParamsCols.RUN_ID,
            how="left",
        )

        computed_error_rate = [
            (p, error_rate)
            for p, error_rate in zip(
                merged[EnvParamsCols.VALUE], merged[RunCols.ERROR_RATE]
            )
        ]

        dist_prot_name = renaming.get(dist_prot, dist_prot.get_name())
        color = colors.get(dist_prot, "r")

        add_means_and_standard_deviations_to_plot(
            ax,
            boundaries,
            computed_error_rate,
            errorbar_color=color,
            errorbar_ecolor=color,
            errorbar_label=dist_prot_name + r" $\delta_{found}$",
            errorbar_fmt="o",
            plot_color=color,
            plot_linestyle="--",
        )

        true_error_rate = []

        for p, alice_key, bob_key in zip(
            merged[EnvParamsCols.VALUE],
            merged[RunCols.ALICE_KEY],
            merged[RunCols.BOB_KEY],
        ):
            alice_key = decompress_string(alice_key)
            bob_key = decompress_string(bob_key)
            diff = sum(a == b for a, b in zip(alice_key, bob_key))
            true_error_rate.append((p, 1 - diff / len(alice_key)))

        add_means_and_standard_deviations_to_plot(
            ax,
            boundaries,
            true_error_rate,
            errorbar_color=color,
            errorbar_ecolor=color,
            errorbar_label=dist_prot_name + r" $\delta_{real}$",
            errorbar_fmt="^",
            plot_color=color,
            plot_linestyle=":",
        )

        prot_max_error_rate = db.distribution_params[
            (
                db.distribution_params[DistParamsCols.RUN_ID].isin(
                    merged[RunCols.ID]
                )
            )
            & (
                db.distribution_params[DistParamsCols.NAME]
                == GenDistParams.MAX_ERROR_RATE
            )
        ][DistParamsCols.VALUE].max()

        add_smooth_function_to_plot(
            ax,
            boundaries,
            [p[0] for p in computed_error_rate],
            100,
            lambda x: prot_max_error_rate,
            label=dist_prot_name
            + r" $\delta_{max}$ = "
            + f"${prot_max_error_rate}$",
            color=color,
            linestyle="-",
        )

    ax.set_xlim(*boundaries.get_x_boundaries())
    ax.set_ylim(*boundaries.get_y_boundaries())
    ax.set_xlabel(r"Environment probability $(p)$")
    ax.set_ylabel(r"Error rate $(\delta)$")
    ax.grid(True, linestyle="--")
    ax.legend()

    return ax, fig


def get_final_key_size_plot(
    db: DataBase,
    amplification_protocol: type[AmplificationProtocol],
    reconciliation_protocol: type[ReconciliationProtocol],
    environment: type[Environment],
    distribution_protocols: list[type[DistributionProtocol]],
    env_prob_param: str,
    key_len_params: dict[type[DistributionProtocol], str],
    target_key_length: int,
    **kwargs: dict[str, Any],
) -> tuple[Axes, Figure]:
    """
    TODO : COMPLETE
    Produces a plot of the final key rate in terms of the key length parameter
    of the protocol.

    :param db: The database to get the data from
    :type db: DataBase
    :param distribution_protocols: The list of the names of the protocol to
        plot. Will be used to find the data inside the db and the other
        inputs.
    :type distribution_protocols: list[str]
    :param environments: The list of
    :param len_param_name: The name of the parameter that sets the key
        length during the distribution. IMPORTANT - Must be defined for all
        protocols in protocols
    :type len_param_name: dict[str,str]
    :param kwargs: The optional keywords you can use.
    :type kwargs: dict[str,Any]
    :keyword dict[str,str] colors: The colors to use for each protocol. If
        it's ot defined for a protocol, defaults to red.
    :keyword dict[str,Callable[Number],Number] theoretical_functions: The
        theoretical functions of the key rate in terms of the key length parameter. If it's not defined for a protocol, defaults to None.
    :keyword dict[str,str] renaming: The name to use for the labels of the
        plot. If it's not defined, defaults to the name in protocols.
    :return: The axis and the figure of the corresponding plot
    :rtype: tuple[Axes, Figure]"""
    fig, ax = plt.subplots()

    boundaries = PlotBoundariesData(
        x=AxisBoundariesData(scaling=1.01),
        y=AxisBoundariesData(
            axis_min=0,
            min_is_smallest=True,
            is_min_fix=True,
        ),
    )

    colors: dict[type[Recordable], str] = kwargs.get("colors", {})
    theoretical_functions: dict[
        type[DistributionProtocol], Callable[[Number], Number]
    ] = kwargs.get("theoretical_functions", {})
    renaming: dict[type[Recordable], str] = kwargs.get("renaming", {})
    all_amp_infos = db.amplification[
        db.amplification[AmpCols.PROTOCOL_NAME]
        == amplification_protocol.get_name()
    ]

    all_rec_infos = db.reconciliation[
        (
            db.reconciliation[RecCols.PROTOCOL_NAME]
            == reconciliation_protocol.get_name()
        )
        & (
            db.reconciliation[RecCols.ID].isin(
                all_amp_infos[AmpCols.RECONCILIATION_ID]
            )
        )
    ]

    all_run_infos = db.run[
        db.run[RunCols.ID].isin(all_rec_infos[RecCols.RUN_ID])
    ]

    for dist_prot in distribution_protocols:

        run_infos = all_run_infos[
            (all_run_infos[RunCols.PROTOCOL_NAME] == dist_prot.get_name())
            & (
                all_run_infos[RunCols.ENVIRONMENT_NAME]
                == environment.get_name()
            )
        ]

        run_params = db.distribution_params[
            (
                db.distribution_params[DistParamsCols.RUN_ID].isin(
                    run_infos[RunCols.ID]
                )
            )
            & (
                db.distribution_params[DistParamsCols.NAME]
                == key_len_params[dist_prot]
            )
            & (
                db.distribution_params[DistParamsCols.VALUE]
                == target_key_length
            )
        ]

        run_infos = run_infos[
            (run_infos[RunCols.ID].isin(run_params[DistParamsCols.RUN_ID]))
        ]

        env_probs = db.environment_params[
            (
                db.environment_params[EnvParamsCols.RUN_ID].isin(
                    run_infos[RunCols.ID]
                )
            )
            & (db.environment_params[EnvParamsCols.NAME] == env_prob_param)
        ]

        rec_infos = all_rec_infos[
            all_rec_infos[RecCols.RUN_ID].isin(run_infos[RunCols.ID])
        ]
        amp_infos = all_amp_infos[
            all_amp_infos[AmpCols.RECONCILIATION_ID].isin(
                rec_infos[RecCols.ID]
            )
        ]

        if len(run_infos) == 0 or len(env_probs) == 0 or len(amp_infos) == 0:
            continue

        RUN_SUFFIX = "_run"
        ENV_SUFFIX = "_env"
        REC_SUFFIX = "_rec"
        AMP_SUFFIX = "_amp"
        run_infos = run_infos.add_suffix(RUN_SUFFIX)
        env_probs = env_probs.add_suffix(ENV_SUFFIX)
        rec_infos = rec_infos.add_suffix(REC_SUFFIX)
        amp_infos = amp_infos.add_suffix(AMP_SUFFIX)

        # Merge the tables together
        merged = pd.merge(
            run_infos,
            env_probs,
            left_on=RunCols.ID + RUN_SUFFIX,
            right_on=EnvParamsCols.RUN_ID + ENV_SUFFIX,
            how="right",
        )

        merged = pd.merge(
            merged,
            rec_infos,
            left_on=RunCols.ID + RUN_SUFFIX,
            right_on=RecCols.RUN_ID + REC_SUFFIX,
            how="right",
        )

        merged = pd.merge(
            merged,
            amp_infos,
            left_on=RecCols.ID + REC_SUFFIX,
            right_on=AmpCols.RECONCILIATION_ID + AMP_SUFFIX,
            how="right",
        )

        points = [
            (prob, len(decompress_string(alice_key)))
            for prob, alice_key in zip(
                merged[EnvParamsCols.VALUE + ENV_SUFFIX],
                merged[AmpCols.ALICE_KEY + AMP_SUFFIX],
            )
        ]

        color = colors.get(dist_prot, "r")
        dist_prot_name = renaming.get(dist_prot, dist_prot.get_name())
        theoretical = theoretical_functions.get(dist_prot, None)

        add_means_and_standard_deviations_to_plot(
            ax,
            boundaries,
            points,
            errorbar_color=color,
            errorbar_ecolor=color,
            errorbar_label=f"{dist_prot_name} data",
            errorbar_fmt="o",
            plot_color=color,
            plot_linestyle="",
        )

        if theoretical is not None:

            add_smooth_function_to_plot(
                ax,
                boundaries,
                [p[0] for p in points],
                200,
                theoretical,
                color=color,
                linestyle=":",
                label=f"{dist_prot_name} theoretical",
            )

    ax.set_xlim(*boundaries.get_x_boundaries())
    ax.set_ylim(*boundaries.get_y_boundaries())
    ax.set_xlabel(r"Environment probability $(p)$")
    ax.set_ylabel(r"Final key size $(l)$")
    ax.grid(True, linestyle="--")
    ax.legend()

    return ax, fig


def get_final_key_rate_plot(
    db: DataBase,
    amplification_protocol: type[AmplificationProtocol],
    reconciliation_protocol: type[ReconciliationProtocol],
    environment: type[Environment],
    distribution_protocols: list[type[DistributionProtocol]],
    env_prob_param: str,
    key_len_params: dict[type[DistributionProtocol], str],
    target_key_length: int,
    **kwargs: dict[str, Any],
) -> tuple[Axes, Figure]:
    """
    TODO : COMPLETE
    Produces a plot of the final key rate in terms of the key length parameter
    of the protocol.

    :param db: The database to get the data from
    :type db: DataBase
    :param distribution_protocols: The list of the names of the protocol to
        plot. Will be used to find the data inside the db and the other
        inputs.
    :type distribution_protocols: list[DistributionProtocol]
    :param environments: The list of
    :param len_param_name: The name of the parameter that sets the key
        length during the distribution. IMPORTANT - Must be defined for all
        protocols in protocols
    :type len_param_name: dict[str,str]
    :param kwargs: The optional keywords you can use.
    :type kwargs: dict[str,Any]
    :keyword dict[str,str] colors: The colors to use for each protocol. If
        it's ot defined for a protocol, defaults to red.
    :keyword dict[str,Callable[Number],Number] theoretical_functions: The
        theoretical functions of the key rate in terms of the key length parameter. If it's not defined for a protocol, defaults to None.
    :keyword dict[str,str] renaming: The name to use for the labels of the
        plot. If it's not defined, defaults to the name in protocols.
    :return: The axis and the figure of the corresponding plot
    :rtype: tuple[Axes, Figure]"""
    fig, ax = plt.subplots()

    boundaries = PlotBoundariesData(
        x=AxisBoundariesData(scaling=1.01),
        y=AxisBoundariesData(
            axis_min=0,
            min_is_smallest=True,
            is_min_fix=True,
        ),
    )

    colors: dict[type[Recordable], str] = kwargs.get("colors", {})
    theoretical_functions: dict[
        type[DistributionProtocol], Callable[[Number], Number]
    ] = kwargs.get("theoretical_functions", {})
    renaming: dict[type[Recordable], str] = kwargs.get("renaming", {})

    all_amp_infos = db.amplification[
        db.amplification[AmpCols.PROTOCOL_NAME]
        == amplification_protocol.get_name()
    ]

    all_rec_infos = db.reconciliation[
        (
            db.reconciliation[RecCols.PROTOCOL_NAME]
            == reconciliation_protocol.get_name()
        )
        & (
            db.reconciliation[RecCols.ID].isin(
                all_amp_infos[AmpCols.RECONCILIATION_ID]
            )
        )
    ]

    all_run_infos = db.run[
        db.run[RunCols.ID].isin(all_rec_infos[RecCols.RUN_ID])
    ]

    for dist_prot in distribution_protocols:

        run_infos = all_run_infos[
            (all_run_infos[RunCols.PROTOCOL_NAME] == dist_prot.get_name())
            & (
                all_run_infos[RunCols.ENVIRONMENT_NAME]
                == environment.get_name()
            )
        ]

        run_params = db.distribution_params[
            (
                db.distribution_params[DistParamsCols.RUN_ID].isin(
                    run_infos[RunCols.ID]
                )
            )
            & (
                db.distribution_params[DistParamsCols.NAME]
                == key_len_params[dist_prot]
            )
            & (
                db.distribution_params[DistParamsCols.VALUE]
                == target_key_length
            )
        ]

        run_infos = run_infos[
            (run_infos[RunCols.ID].isin(run_params[DistParamsCols.RUN_ID]))
        ]

        env_probs = db.environment_params[
            (
                db.environment_params[EnvParamsCols.RUN_ID].isin(
                    run_infos[RunCols.ID]
                )
            )
            & (db.environment_params[EnvParamsCols.NAME] == env_prob_param)
        ]

        rec_infos = all_rec_infos[
            all_rec_infos[RecCols.RUN_ID].isin(run_infos[RunCols.ID])
        ]
        amp_infos = all_amp_infos[
            all_amp_infos[AmpCols.RECONCILIATION_ID].isin(
                rec_infos[RecCols.ID]
            )
        ]

        if len(run_infos) == 0 or len(env_probs) == 0 or len(amp_infos) == 0:
            continue

        RUN_SUFFIX = "_run"
        ENV_SUFFIX = "_env"
        REC_SUFFIX = "_rec"
        AMP_SUFFIX = "_amp"
        run_infos = run_infos.add_suffix(RUN_SUFFIX)
        env_probs = env_probs.add_suffix(ENV_SUFFIX)
        rec_infos = rec_infos.add_suffix(REC_SUFFIX)
        amp_infos = amp_infos.add_suffix(AMP_SUFFIX)

        # Merge the tables together
        merged = pd.merge(
            run_infos,
            env_probs,
            left_on=RunCols.ID + RUN_SUFFIX,
            right_on=EnvParamsCols.RUN_ID + ENV_SUFFIX,
            how="right",
        )

        merged = pd.merge(
            merged,
            rec_infos,
            left_on=RunCols.ID + RUN_SUFFIX,
            right_on=RecCols.RUN_ID + REC_SUFFIX,
            how="right",
        )

        merged = pd.merge(
            merged,
            amp_infos,
            left_on=RecCols.ID + REC_SUFFIX,
            right_on=AmpCols.RECONCILIATION_ID + AMP_SUFFIX,
            how="right",
        )

        points = [
            (prob, len(decompress_string(alice_key)) / n)
            for prob, alice_key, n in zip(
                merged[EnvParamsCols.VALUE + ENV_SUFFIX],
                merged[AmpCols.ALICE_KEY + AMP_SUFFIX],
                merged[RunCols.NUM_ITERATIONS + RUN_SUFFIX],
            )
        ]

        color = colors.get(dist_prot, "r")
        dist_prot_name = renaming.get(dist_prot, dist_prot.get_name())
        theoretical = theoretical_functions.get(dist_prot, None)

        add_means_and_standard_deviations_to_plot(
            ax,
            boundaries,
            points,
            errorbar_color=color,
            errorbar_ecolor=color,
            errorbar_label=f"{dist_prot_name} data",
            errorbar_fmt="o",
            plot_color=color,
            plot_linestyle="",
        )

        if theoretical is not None:

            add_smooth_function_to_plot(
                ax,
                boundaries,
                [p[0] for p in points],
                200,
                theoretical,
                color=color,
                linestyle=":",
                label=f"{dist_prot_name} theoretical",
            )

    ax.set_xlim(*boundaries.get_x_boundaries())
    ax.set_ylim(*boundaries.get_y_boundaries())
    ax.set_xlabel(r"Environment probability $(p)$")
    ax.set_ylabel(r"Final key rate $(r)$")
    ax.grid(True, linestyle="--")
    ax.legend()

    return ax, fig


def get_plot_evolution_bad_key_post_reconciliation(
    db: DataBase,
    reconciliation_protocol: type[ReconciliationProtocol],
    environment: type[Environment],
    distribution_protocols: list[type[DistributionProtocol]],
    env_prob_param: str,
    key_len_params: dict[type[DistributionProtocol], str],
    targeted_key_len: InterruptedError,
    **kwargs: dict[str, Any],
) -> tuple[Axes, Figure]:
    fig, ax = plt.subplots()

    boundaries = PlotBoundariesData(
        x=AxisBoundariesData(scaling=1.01),
        y=AxisBoundariesData(
            axis_min=-0.01,
            is_min_fix=True,
            min_is_smallest=True,
            axis_max=0.05,
        ),
    )
    colors: dict[type[Recordable], str] = kwargs.get("colors", {})
    renaming: dict[type[Recordable], str] = kwargs.get("renaming", {})

    chosen_rec_infos = db.reconciliation[
        db.reconciliation[RecCols.PROTOCOL_NAME]
        == reconciliation_protocol.get_name()
    ]

    chosen_run_info = db.run[
        (db.run[RunCols.ID].isin(chosen_rec_infos[RecCols.RUN_ID]))
        & (db.run[RunCols.ENVIRONMENT_NAME] == environment.get_name())
    ]

    chosen_run_probs = db.environment_params[
        db.environment_params[EnvParamsCols.RUN_ID].isin(
            chosen_run_info[RunCols.ID]
        )
        & (db.environment_params[EnvParamsCols.NAME] == env_prob_param)
    ]

    for dist_prot in distribution_protocols:
        prot_runs = chosen_run_info[
            chosen_run_info[RunCols.PROTOCOL_NAME] == dist_prot.get_name()
        ]

        ids_run_correct_len = db.distribution_params[
            (
                db.distribution_params[DistParamsCols.RUN_ID].isin(
                    prot_runs[RunCols.ID]
                )
            )
            & (
                db.distribution_params[DistParamsCols.NAME]
                == key_len_params[dist_prot]
            )
            & (
                db.distribution_params[DistParamsCols.VALUE]
                == targeted_key_len
            )
        ][DistParamsCols.RUN_ID].unique()

        if len(ids_run_correct_len) == 0:
            continue

        env_probs_correct_len = chosen_run_probs[
            chosen_run_probs[EnvParamsCols.RUN_ID].isin(ids_run_correct_len)
        ]

        all_env_probs = env_probs_correct_len[EnvParamsCols.VALUE].unique()
        all_env_probs.sort()

        remaining_error_counts = []

        for p in all_env_probs:
            run_ids_correct_prob = env_probs_correct_len[
                (env_probs_correct_len[EnvParamsCols.VALUE] == p)
            ][EnvParamsCols.RUN_ID]
            rec_correct_probs = chosen_rec_infos[
                chosen_rec_infos[RecCols.RUN_ID].isin(run_ids_correct_prob)
            ]
            remaining_error_counts.append(
                (
                    p,
                    sum(
                        a != b
                        for a, b in zip(
                            rec_correct_probs[RecCols.ALICE_KEY],
                            rec_correct_probs[RecCols.BOB_KEY],
                        )
                    ),
                )
            )

        color = colors.get(dist_prot, "r")
        prot_name = renaming.get(dist_prot, dist_prot.get_name())

        add_means_and_standard_deviations_to_plot(
            ax,
            boundaries,
            remaining_error_counts,
            errorbar_color=color,
            errorbar_ecolor=color,
            errorbar_label=f"{prot_name} data",
            errorbar_fmt="o",
            plot_color=color,
            plot_linestyle="-.",
        )

    ax.set_xlim(*boundaries.get_x_boundaries())
    ax.set_ylim(*boundaries.get_y_boundaries())
    ax.set_xlabel(r"Environment probability $(p)$")
    ax.set_ylabel(r"Number of invalid key")
    ax.grid(True, linestyle="--")
    ax.legend()

    return ax, fig

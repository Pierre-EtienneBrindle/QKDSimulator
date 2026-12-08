"""Module containing functions to produce graphs with matplotlib"""

from typing import Callable, Concatenate

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from matplotlib.axes import Axes

from scipy.optimize import curve_fit

from src.data_management import DataBase, RunCols, DistParamsCols
from src.visualisation.models import PlotBoundariesData, AxisBoundariesData
from src.execution import decompress_string


def get_key_rate_before_IR_plot(
    db: DataBase,
    protocols_to_plot: list[str],
    length_param_name: dict[str, str],
    boundaries: PlotBoundariesData = None,
    colors: dict[str, str] = None,
    theoretical_functions: dict[str, Callable[[int], float]] = None,
    curves_to_fit: dict[str, Callable[Concatenate[int, ...], float]] = None,
    renaming: dict[str, str] = None,
) -> tuple[Axes, Figure]:
    fig, ax = plt.subplots()

    if boundaries is None:
        boundaries = PlotBoundariesData(
            x=AxisBoundariesData(axis_min=0, min_is_smallest=True),
        )
    if colors is None:
        colors = {}
    if theoretical_functions is None:
        theoretical_functions = {}
    if curves_to_fit is None:
        curves_to_fit = {}
    if renaming is None:
        renaming = {}

    for name in protocols_to_plot:
        # Get the runs where the protocol was used
        run_infos = db.run[db.run[RunCols.PROTOCOL_NAME] == name]

        # Get the value of the key_length parameter for each run
        param_infos = db.distribution_params[
            db.distribution_params[DistParamsCols.RUN_ID].isin(
                run_infos[RunCols.ID]
            )
        ]
        param_infos = param_infos[
            param_infos[DistParamsCols.NAME] == length_param_name[name]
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

        color = "r"
        if name in colors:
            color = colors[name]

        name_to_use = name
        if name in renaming:
            name_to_use = renaming[name]

        theoretical = None
        if name in theoretical_functions:
            theoretical = theoretical_functions[name]

        curve = None
        if name in curves_to_fit:
            curve = curves_to_fit[name]

        add_key_rate_to_plot(
            ax,
            boundaries,
            name_to_use,
            points,
            color,
            theoretical,
            curve,
        )

    ax.set_xlim(*boundaries.get_x_boundaries())
    ax.set_ylim(*boundaries.get_y_boundaries())
    ax.set_xlabel(r"$n$")
    ax.set_ylabel(r"Key rate $r$")
    ax.grid(True, linestyle="--")
    ax.legend()

    return ax, fig


def add_key_rate_to_plot(
    ax: Axes,
    boundaries: PlotBoundariesData,
    name: str,
    points: list[int, float],
    color: str = "r",
    theoretical: Callable[[int], float] = None,
    curve: Callable[Concatenate[int, ...], float] = None,
) -> None:

    categorized: dict[int, list[float]] = {}
    for n, rate in points:
        if n not in categorized:
            categorized[n] = []
        categorized[n].append(rate)

    # Get the position from the name
    xs = np.array(sorted(list(categorized)))
    means = np.array([np.mean(categorized[x]) for x in xs])
    deviations = np.array([np.std(categorized[x]) for x in xs])

    ax.errorbar(
        xs,
        means,
        yerr=deviations,
        fmt="o",
        ecolor="black",
        color=color,
        label=f"{name} data",
    )

    min_x = xs.min()
    max_x = xs.max()
    min_y = (means - deviations).min()
    max_y = (means + deviations).max()

    steps = np.linspace(
        min_x, max_x, endpoint=True, num=max(len(points), 200)
    )

    for x, _ in points:
        if x not in steps:
            steps = np.append(steps, x)

    steps = np.sort(steps)

    if theoretical is not None:

        ys = [theoretical(s) for s in steps]
        min_y = min(min_y, *ys)
        max_y = max(max_y, *ys)

        ax.plot(
            steps,
            ys,
            color=color,
            linestyle="--",
            label=f"{name} theoretical",
        )

    if curve is not None:

        params = curve_fit(
            curve,
            [p[0] for p in points],
            [p[1] for p in points],
        )

        ys = [curve(s, *params) for s in steps]
        min_y = min(min_y, *ys)
        max_y = max(max_y, *ys)

        ax.plot(
            steps,
            [curve(s, *params) for s in steps],
            color=color,
            linestyle="-",
            label=f"{name} approximation",
        )

    boundaries.update(min_x, max_x, min_y, max_y)


def get_error_rate_plot(db: DataBase) -> list[tuple[str, str, Axes, Figure]]:

    all_environment_names = db.run[RunCols.ENVIRONMENT_NAME].unique()
    all_protocol_names = db.run[RunCols.PROTOCOL_NAME].unique()

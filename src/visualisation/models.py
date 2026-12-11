"""Data container to help with setting up a graph"""


class AxisBoundariesData:
    axis_min: float
    axis_max: float
    is_min_fix: bool
    is_max_fix: bool
    scaling: float
    min_is_smallest: bool
    max_is_biggest: bool

    def __init__(
        self,
        axis_min: float = float("inf"),
        axis_max: float = float("-inf"),
        is_min_fix: bool = False,
        is_max_fix: bool = False,
        scaling: float = 1.1,
        min_is_smallest: bool = False,
        max_is_biggest: bool = False,
    ):
        self.axis_min = axis_min
        self.axis_max = axis_max
        self.is_min_fix = is_min_fix
        self.is_max_fix = is_max_fix
        self.scaling = scaling
        self.min_is_smallest = min_is_smallest
        self.max_is_biggest = max_is_biggest

    def update(
        self,
        new_min: float,
        new_max: float,
    ) -> None:
        if not self.is_min_fix:
            self.axis_min = min(self.axis_min, new_min)
        if not self.is_max_fix:
            self.axis_max = max(self.axis_max, new_max)

    def get_delta(self) -> float:
        return self.axis_max - self.axis_min

    def get_boundaries(self) -> tuple[float, float]:
        center = (self.axis_min + self.axis_max) / 2
        delta = self.get_delta() * self.scaling

        bound_min = center - delta / 2
        if self.min_is_smallest:
            bound_min = self.axis_min

        bound_max = center + delta / 2
        if self.max_is_biggest:
            bound_max = self.axis_max
        return bound_min, bound_max


class PlotBoundariesData:
    x: AxisBoundariesData
    y: AxisBoundariesData

    def __init__(self, x=AxisBoundariesData(), y=AxisBoundariesData()):
        self.x = x
        self.y = y

    def update(
        self,
        min_x: float,
        max_x: float,
        min_y: float,
        max_y: float,
    ) -> None:
        self.x.update(min_x, max_x)
        self.y.update(min_y, max_y)

    def get_delta_x(self) -> float:
        return self.x.get_delta()

    def get_x_boundaries(self) -> tuple[float, float]:
        return self.x.get_boundaries()

    def get_delta_y(self) -> float:
        return self.y.get_delta()

    def get_y_boundaries(self) -> tuple[float, float]:
        return self.y.get_boundaries()

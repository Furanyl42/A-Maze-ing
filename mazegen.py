import random
from collections.abc import Iterable

NORTH = 1 << 0
EAST = 1 << 1
SOUTH = 1 << 2
WEST = 1 << 3

ALL_WALLS = NORTH | EAST | SOUTH | WEST

OPPOSITE: dict[int, int] = {
    NORTH: SOUTH,
    EAST: WEST,
    SOUTH: NORTH,
    WEST: EAST,
}


class MazeGenerationError(ValueError):
    """ERROR"""


class MazeGenerator:
    width: int
    height: int
    entry: tuple[int, int]
    exit: tuple[int, int]
    perfect: bool = True
    seed: int
    blocked_cells: frozenset[tuple[int, int]]

    def __init__(
        self,
        width: int,
        height: int,
        entry: tuple[int, int],
        exit: tuple[int, int],
        *,
        perfect: bool = True,
        seed: int | None = None,
        blocked_cells: Iterable[tuple[int, int]] = (),
    ) -> None:
        self.width = width
        self.height = height
        self.entry = entry
        self.exit = exit
        self.perfect = perfect
        self._grid: list[list[int]] = []
        self.generate(seed)

    def generate(seed: int | None = None) -> None:
        if seed is None:
            seed = random.randrange(2**31)

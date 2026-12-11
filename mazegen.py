from collections.abc import Iterable

NORTH = 1 << 0
EAST = 1 << 1
SOUTH = 1 << 2
WEST = 1 << 3

OPPOSITE: dict[int, int] = {
    NORTH: SOUTH,
    EAST: WEST,
    SOUTH: NORTH,
    WEST: EAST,
}


class MazeGenerationError(Exception): ...


class MazeGenerator:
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
    ) -> None: ...

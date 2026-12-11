"""Tests for the mazegen.MazeGenerator public contract."""

from collections import deque
from collections.abc import Iterable

import pytest

from mazegen import MazeGenerationError, MazeGenerator

NORTH, EAST, SOUTH, WEST = 1, 2, 4, 8
ALL_WALLS = NORTH | EAST | SOUTH | WEST
_DIRECTIONS: tuple[tuple[int, int, int], ...] = (
    (NORTH, 0, -1),
    (EAST, 1, 0),
    (SOUTH, 0, 1),
    (WEST, -1, 0),
)
_OPPOSITE: dict[int, int] = {
    NORTH: SOUTH, SOUTH: NORTH, EAST: WEST, WEST: EAST,
}
_STEP_TO_CHAR: dict[tuple[int, int], str] = {
    (0, -1): "N", (1, 0): "E", (0, 1): "S", (-1, 0): "W",
}


def _gen(
    width: int = 20,
    height: int = 15,
    entry: tuple[int, int] = (0, 0),
    exit_cell: tuple[int, int] = (19, 14),
    seed: int | None = 7,
    blocked_cells: Iterable[tuple[int, int]] = (),
) -> MazeGenerator:
    """Build a MazeGenerator with sensible defaults for tests."""
    return MazeGenerator(
        width, height, entry, exit_cell,
        seed=seed, blocked_cells=blocked_cells,
    )


def _reachable_cells(gen: MazeGenerator) -> set[tuple[int, int]]:
    """BFS from the entry through open walls, skipping blocked cells."""
    seen = {gen.entry}
    queue: deque[tuple[int, int]] = deque([gen.entry])
    while queue:
        x, y = queue.popleft()
        for bit, dx, dy in _DIRECTIONS:
            nx, ny = x + dx, y + dy
            if not (0 <= nx < gen.width and 0 <= ny < gen.height):
                continue
            if (nx, ny) in seen or (nx, ny) in gen.blocked_cells:
                continue
            if gen.grid[y][x] & bit or gen.grid[ny][nx] & _OPPOSITE[bit]:
                continue
            seen.add((nx, ny))
            queue.append((nx, ny))
    return seen


def _open_passages(gen: MazeGenerator) -> int:
    """Count open passages between neighbouring cells, each once."""
    count = 0
    for y in range(gen.height):
        for x in range(gen.width):
            if (x, y) in gen.blocked_cells:
                continue
            if x + 1 < gen.width and not gen.grid[y][x] & EAST:
                count += 1
            if y + 1 < gen.height and not gen.grid[y][x] & SOUTH:
                count += 1
    return count


def _assert_walls_coherent(gen: MazeGenerator) -> None:
    """Each shared wall must be encoded the same by both neighbours."""
    for y in range(gen.height):
        for x in range(gen.width):
            for bit, dx, dy in _DIRECTIONS:
                nx, ny = x + dx, y + dy
                if not (0 <= nx < gen.width and 0 <= ny < gen.height):
                    continue
                assert bool(gen.grid[y][x] & bit) == bool(
                    gen.grid[ny][nx] & _OPPOSITE[bit]
                )


# --------------------------------------------------------------------- #
# Structure, reproducibility, properties over several sizes
# --------------------------------------------------------------------- #
def test_parameters_are_exposed() -> None:
    gen = _gen()
    assert gen.width == 20
    assert gen.height == 15
    assert gen.entry == (0, 0)
    assert gen.exit == (19, 14)
    assert gen.perfect is True
    assert gen.blocked_cells == frozenset()
    assert gen.seed == 7


def test_grid_dimensions_and_value_range() -> None:
    gen = _gen()
    assert len(gen.grid) == gen.height
    assert all(len(row) == gen.width for row in gen.grid)
    assert all(0 <= cell <= ALL_WALLS for row in gen.grid for cell in row)


def test_same_seed_reproduces_same_grid() -> None:
    assert _gen(seed=7).grid == _gen(seed=7).grid
    assert _gen(seed=123).grid == _gen(seed=123).grid


def test_different_seeds_produce_different_grids() -> None:
    assert _gen(seed=7).grid != _gen(seed=8).grid


def test_none_seed_resolves_to_reproducible_int() -> None:
    gen = _gen(seed=None)
    assert type(gen.seed) is int
    clone = _gen(seed=gen.seed)
    assert clone.grid == gen.grid


@pytest.mark.parametrize(
    "width, height", [(2, 1), (1, 2), (5, 5), (20, 15)]
)
def test_maze_properties_across_sizes(width: int, height: int) -> None:
    gen = _gen(width, height, (0, 0), (width - 1, height - 1))
    # Outer walls all closed.
    assert all(gen.grid[0][x] & NORTH for x in range(width))
    assert all(gen.grid[height - 1][x] & SOUTH for x in range(width))
    assert all(gen.grid[y][0] & WEST for y in range(height))
    assert all(gen.grid[y][width - 1] & EAST for y in range(height))
    # Coherent shared walls.
    _assert_walls_coherent(gen)
    # Fully connected: every cell reachable from the entry.
    assert len(_reachable_cells(gen)) == width * height
    # Perfect: a spanning tree has exactly cells - 1 open passages.
    assert _open_passages(gen) == width * height - 1


def test_grid_returns_a_copy() -> None:
    gen = _gen()
    exported = gen.grid
    exported[0][0] = 999
    assert gen.grid[0][0] != 999


# --------------------------------------------------------------------- #
# Solution
# --------------------------------------------------------------------- #
def test_solution_is_a_valid_simple_path() -> None:
    gen = _gen()
    solution = gen.solution()
    assert solution[0] == gen.entry
    assert solution[-1] == gen.exit
    assert len(set(solution)) == len(solution)
    for (x, y), (nx, ny) in zip(solution, solution[1:]):
        step = (nx - x, ny - y)
        assert step in _STEP_TO_CHAR
        bit = _DIRECTIONS[[d[1:] for d in _DIRECTIONS].index(step)][0]
        assert not gen.grid[y][x] & bit
        assert not gen.grid[ny][nx] & _OPPOSITE[bit]


def test_solution_path_string_matches_solution() -> None:
    gen = _gen()
    solution = gen.solution()
    expected = "".join(
        _STEP_TO_CHAR[(nx - x, ny - y)]
        for (x, y), (nx, ny) in zip(solution, solution[1:])
    )
    assert gen.solution_path() == expected
    assert set(gen.solution_path()) <= {"N", "E", "S", "W"}


def test_solution_returns_a_copy() -> None:
    gen = _gen()
    solution = gen.solution()
    solution.append((-1, -1))
    assert gen.solution()[-1] == gen.exit


def test_generate_with_explicit_seed_reproduces() -> None:
    gen = _gen(seed=1)
    gen.generate(seed=7)
    assert gen.seed == 7
    assert gen.grid == _gen(seed=7).grid


# --------------------------------------------------------------------- #
# Blocked cells (reserved for the "42" pattern)
# --------------------------------------------------------------------- #
def test_blocked_cells_are_closed_and_excluded_from_maze() -> None:
    blocked = {(1, 1), (2, 1), (1, 2), (2, 2)}
    gen = _gen(10, 8, (0, 0), (9, 7), blocked_cells=blocked)
    assert gen.blocked_cells == frozenset(blocked)
    assert all(gen.grid[y][x] == ALL_WALLS for x, y in blocked)
    assert _reachable_cells(gen).isdisjoint(blocked)
    assert len(_reachable_cells(gen)) == 10 * 8 - len(blocked)
    assert _open_passages(gen) == 10 * 8 - len(blocked) - 1
    assert all(cell not in blocked for cell in gen.solution())


@pytest.mark.parametrize(
    "blocked",
    [[(1, 1)], {(1, 1)}, ((1, 1),)],
)
def test_blocked_cells_accept_any_iterable(
    blocked: Iterable[tuple[int, int]],
) -> None:
    gen = _gen(10, 8, (0, 0), (9, 7), blocked_cells=blocked)
    assert gen.blocked_cells == frozenset({(1, 1)})


def test_blocked_cells_disconnecting_maze_raises() -> None:
    wall = {(2, y) for y in range(5)}
    with pytest.raises(MazeGenerationError):
        _gen(5, 5, (0, 0), (4, 0), blocked_cells=wall)


# --------------------------------------------------------------------- #
# Invalid parameters
# --------------------------------------------------------------------- #
@pytest.mark.parametrize(
    "width, height", [(0, 5), (-1, 5), (5, 0), (5, -2)]
)
def test_invalid_dimensions_raise(width: int, height: int) -> None:
    with pytest.raises(MazeGenerationError):
        MazeGenerator(width, height, (0, 0), (1, 1))


@pytest.mark.parametrize("entry", [(5, 0), (-1, 0), (0, 5), (0, -1)])
def test_entry_out_of_bounds_raises(entry: tuple[int, int]) -> None:
    with pytest.raises(MazeGenerationError):
        _gen(5, 5, entry, (4, 4))


@pytest.mark.parametrize("exit_cell", [(5, 0), (-1, 0), (0, 5), (0, -1)])
def test_exit_out_of_bounds_raises(exit_cell: tuple[int, int]) -> None:
    with pytest.raises(MazeGenerationError):
        _gen(5, 5, (0, 0), exit_cell)


def test_entry_equal_to_exit_raises() -> None:
    with pytest.raises(MazeGenerationError):
        _gen(5, 5, (2, 2), (2, 2))


@pytest.mark.parametrize(
    "blocked",
    [{(0, 0)}, {(4, 4)}, {(5, 0)}, {(0, -1)}],
)
def test_invalid_blocked_cells_raise(
    blocked: Iterable[tuple[int, int]],
) -> None:
    with pytest.raises(MazeGenerationError):
        _gen(5, 5, (0, 0), (4, 4), blocked_cells=blocked)

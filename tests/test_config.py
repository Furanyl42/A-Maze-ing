"""Tests for app.config parsing and validation."""

from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

from app.config import (
    Config,
    ConfigError,
    ConfigParseError,
    ConfigValidationError,
)

BASE_VALUES: dict[str, str] = {
    "WIDTH": "20",
    "HEIGHT": "15",
    "ENTRY": "0,0",
    "EXIT": "19,14",
    "OUTPUT_FILE": "maze.txt",
    "PERFECT": "True",
    "SEED": "7",
}


def _config_text(
    overrides: dict[str, str] | None = None,
    omit: str | None = None,
    extra: str = "",
) -> str:
    """Build a config file text from BASE_VALUES with tweaks."""
    values = dict(BASE_VALUES)
    if omit is not None:
        values.pop(omit)
    if overrides is not None:
        values.update(overrides)
    text = "\n".join(f"{key}={val}" for key, val in values.items())
    text += "\n"
    if extra:
        if not extra.endswith("\n"):
            extra += "\n"
        text += extra
    return text


def _write(tmp_path: Path, text: str) -> Path:
    """Write *text* to a config file inside *tmp_path*."""
    path = tmp_path / "config.txt"
    path.write_text(text, encoding="utf-8")
    return path


def _load(tmp_path: Path, text: str) -> Config:
    """Write *text* to *tmp_path* and parse it as a Config."""
    return Config.from_file(str(_write(tmp_path, text)))


# --------------------------------------------------------------------- #
# Valid configurations
# --------------------------------------------------------------------- #
def test_valid_config_with_seed(tmp_path: Path) -> None:
    config = _load(tmp_path, _config_text())
    assert config.width == 20
    assert config.height == 15
    assert config.entry == (0, 0)
    assert config.exit == (19, 14)
    assert config.output_file == "maze.txt"
    assert config.perfect is True
    assert config.seed == 7


def test_valid_config_without_seed_defaults_to_42(tmp_path: Path) -> None:
    config = _load(tmp_path, _config_text(omit="SEED"))
    assert config.seed == 42


def test_comments_and_blank_lines_are_ignored(tmp_path: Path) -> None:
    text = "# leading comment\n\n" + _config_text()
    text = text.replace("HEIGHT=15\n", "HEIGHT=15\n\n# mid comment\n")
    config = _load(tmp_path, text)
    assert config.height == 15


def test_spaces_around_equals_are_accepted(tmp_path: Path) -> None:
    text = _config_text().replace("WIDTH=20", "WIDTH = 20")
    config = _load(tmp_path, text)
    assert config.width == 20


@pytest.mark.parametrize(
    "raw, expected",
    [("True", True), ("TRUE", True), ("false", False), ("False", False)],
)
def test_perfect_is_case_insensitive(
    tmp_path: Path, raw: str, expected: bool
) -> None:
    config = _load(tmp_path, _config_text({"PERFECT": raw}))
    assert config.perfect is expected


def test_unknown_key_is_ignored(tmp_path: Path) -> None:
    config = _load(tmp_path, _config_text(extra="EXTRA_KEY=anything\n"))
    assert config.width == 20


def test_repo_default_config_is_valid() -> None:
    path = Path(__file__).resolve().parents[1] / "config.txt"
    config = Config.from_file(str(path))
    assert config.width > 0
    assert config.height > 0
    assert config.entry != config.exit
    assert config.output_file


def test_config_is_frozen(tmp_path: Path) -> None:
    config = _load(tmp_path, _config_text())
    with pytest.raises(FrozenInstanceError):
        config.width = 5  # type: ignore[misc]


def test_exception_hierarchy() -> None:
    assert issubclass(ConfigParseError, ConfigError)
    assert issubclass(ConfigValidationError, ConfigError)


# --------------------------------------------------------------------- #
# Parse errors: unreadable file, bad syntax, bad conversions
# --------------------------------------------------------------------- #
def test_missing_file_raises_parse_error(tmp_path: Path) -> None:
    with pytest.raises(ConfigParseError, match="Error while opening file"):
        Config.from_file(str(tmp_path / "absent.txt"))


@pytest.mark.parametrize(
    "key", ["WIDTH", "HEIGHT", "ENTRY", "EXIT", "OUTPUT_FILE", "PERFECT"]
)
def test_missing_mandatory_key(tmp_path: Path, key: str) -> None:
    with pytest.raises(
        ConfigParseError, match=f"Missing mandatory key: {key}"
    ):
        _load(tmp_path, _config_text(omit=key))


def test_duplicate_key_raises_parse_error(tmp_path: Path) -> None:
    with pytest.raises(ConfigParseError, match="Duplicate key: WIDTH"):
        _load(tmp_path, _config_text(extra="WIDTH=30\n"))


def test_line_without_equals_raises_parse_error(tmp_path: Path) -> None:
    with pytest.raises(ConfigParseError, match="KEY=VALUE"):
        _load(tmp_path, _config_text(extra="WIDTH20\n"))


@pytest.mark.parametrize(
    "key, value",
    [("WIDTH", "abc"), ("WIDTH", "3.5"), ("HEIGHT", ""), ("SEED", "x")],
)
def test_invalid_int_raises_parse_error(tmp_path: Path, key: str,
                                        value: str) -> None:
    with pytest.raises(ConfigParseError, match=key):
        _load(tmp_path, _config_text({key: value}))


@pytest.mark.parametrize("value", ["oui", "yes", "1", ""])
def test_invalid_bool_raises_parse_error(tmp_path: Path, value: str) -> None:
    with pytest.raises(ConfigParseError, match="PERFECT"):
        _load(tmp_path, _config_text({"PERFECT": value}))


@pytest.mark.parametrize("value", ["2-2", "2", "2,2,2", "a,b", ","])
def test_invalid_coord_raises_parse_error(tmp_path: Path,
                                          value: str) -> None:
    with pytest.raises(ConfigParseError, match="ENTRY"):
        _load(tmp_path, _config_text({"ENTRY": value}))


# --------------------------------------------------------------------- #
# Validation errors: parsed values that break semantic constraints
# --------------------------------------------------------------------- #
@pytest.mark.parametrize(
    "overrides",
    [{"WIDTH": "0"}, {"WIDTH": "-3"}, {"HEIGHT": "0"}, {"HEIGHT": "-1"}],
)
def test_non_positive_dimensions_raise_validation_error(
    tmp_path: Path, overrides: dict[str, str]
) -> None:
    with pytest.raises(ConfigValidationError, match="positive"):
        _load(tmp_path, _config_text(overrides))


@pytest.mark.parametrize("entry", ["20,0", "-1,0", "0,15", "0,-1"])
def test_entry_out_of_bounds_raises_validation_error(
    tmp_path: Path, entry: str
) -> None:
    with pytest.raises(ConfigValidationError, match="ENTRY out of bounds"):
        _load(tmp_path, _config_text({"ENTRY": entry}))


def test_exit_out_of_bounds_raises_validation_error(tmp_path: Path) -> None:
    with pytest.raises(ConfigValidationError, match="EXIT out of bounds"):
        _load(tmp_path, _config_text({"EXIT": "0,15"}))


def test_entry_equal_exit_raises_validation_error(tmp_path: Path) -> None:
    with pytest.raises(ConfigValidationError, match="must differ"):
        _load(tmp_path, _config_text({"ENTRY": "19,14"}))


@pytest.mark.parametrize("value", ["", "   "])
def test_empty_output_file_raises_validation_error(tmp_path: Path,
                                                   value: str) -> None:
    with pytest.raises(ConfigValidationError, match="OUTPUT_FILE"):
        _load(tmp_path, _config_text({"OUTPUT_FILE": value}))


def test_direct_construction_is_validated_without_file() -> None:
    with pytest.raises(ConfigValidationError, match="ENTRY out of bounds"):
        Config(width=10, height=10, entry=(10, 0), exit=(0, 0),
               output_file="maze.txt", perfect=True, seed=1)

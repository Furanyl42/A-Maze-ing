import sys
from dataclasses import dataclass

REQUIRED_KEYS: list[str] = [
    "WIDTH",
    "HEIGHT",
    "ENTRY",
    "EXIT",
    "OUTPUT_FILE",
    "PERFECT",
]

OPTIONAL_KEYS: list[str] = ["SEED"]


class ConfigError(Exception):
    """Base class for all configuration errors."""


class ConfigParseError(ConfigError):
    """The file cannot be read or its syntax/conversions are invalid."""


class ConfigValidationError(ConfigError):
    """The parsed values violate a semantic constraint."""


def _parse_int(key: str, value: str) -> int:
    """Convert *value* to int, naming *key* in the error if it fails."""
    try:
        return int(value.strip())
    except ValueError:
        raise ConfigParseError(f"{key}: {value} is not an integer") from None


def _parse_bool(key: str, value: str) -> bool:
    """Convert *value* to bool; only 'True'/'False' (any case) allowed."""
    normalized = value.strip().lower()
    if normalized == "true":
        return True
    if normalized == "false":
        return False
    raise ConfigParseError(f"{key}: {value} is not a bool")


def _parse_coord(key: str, value: str) -> tuple[int, int]:
    """Convert an 'x,y' string to an (x, y) tuple of ints."""
    parts = value.split(",")
    if len(parts) != 2:
        raise ConfigParseError(
            f"{key}: {value} is not valid coordinates 'x,y'"
        )
    try:
        x = int(parts[0].strip())
        y = int(parts[1].strip())
    except ValueError:
        raise ConfigParseError(f"{key}: {value} is not an integer") from None
    return (x, y)


@dataclass(frozen=True)
class Config:
    width: int
    height: int
    entry: tuple[int, int]
    exit: tuple[int, int]
    output_file: str
    perfect: bool
    seed: int

    def __post_init__(self) -> None:
        if self.width <= 0 or self.height <= 0:
            raise ConfigValidationError("WIDTH and HEIGHT must be positive")
        if self.entry == self.exit:
            raise ConfigValidationError("ENTRY and EXIT must differ")
        for name, (x, y) in (("ENTRY", self.entry), ("EXIT", self.exit)):
            if not (0 <= x < self.width and 0 <= y < self.height):
                raise ConfigValidationError(f"{name} out of bounds: {x},{y}")
        if not self.output_file.strip():
            raise ConfigValidationError("OUTPUT_FILE must not be empty")

    @classmethod
    def from_file(cls, filepath: str) -> "Config":
        raw: dict[str, str] = {}
        try:
            with open(filepath) as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#"):
                        continue
                    args = line.split("=")
                    if len(args) != 2:
                        raise ConfigParseError(
                            "KEY=VALUE syntax not respected"
                        )
                    if args[0].strip() in raw:
                        raise ConfigParseError(
                            f"Duplicate key: {args[0].strip()}"
                        )
                    if args[0].strip() in [*REQUIRED_KEYS, *OPTIONAL_KEYS]:
                        raw.update({args[0].strip(): args[1].strip()})
            for key in REQUIRED_KEYS:
                if key not in raw:  # .get(key):
                    raise ConfigParseError(f"Missing mandatory key: {key}")
            return cls(
                width=_parse_int("WIDTH", raw["WIDTH"]),
                height=_parse_int("HEIGHT", raw["HEIGHT"]),
                entry=_parse_coord("ENTRY", raw["ENTRY"]),
                exit=_parse_coord("EXIT", raw["EXIT"]),
                output_file=raw["OUTPUT_FILE"].strip(),
                perfect=_parse_bool("PERFECT", raw["PERFECT"]),
                seed=_parse_int("SEED", raw["SEED"]) if "SEED" in raw else 42,
            )
        except (
            FileNotFoundError,
            PermissionError,
            IsADirectoryError,
            OSError,
            UnicodeDecodeError,
        ) as e:
            raise ConfigParseError(f"Error while opening file: {e}")

    def __str__(self) -> str:
        return f"""Config:
WIDTH: {self.width}
HEIGHT: {self.height}
ENTRY: {self.entry}
EXIT: {self.exit}
OUTPUT_FILE: {self.output_file}
PERFECT: {self.perfect}
SEED: {self.seed}"""


def main() -> None:
    if len(sys.argv) != 2:
        print("Need one argument")
        return
    filepath = sys.argv[1]
    try:
        config = Config.from_file(filepath)
        print(config)
    except ConfigError as e:
        print(e, file=sys.stderr)


if __name__ == "__main__":
    main()

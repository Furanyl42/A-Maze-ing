import sys


VALID_KEYS: list[str] = [
    "WIDTH",
    "HEIGHT",
    "ENTRY",
    "EXIT",
    "OUTPUT_FILE",
    "PERFECT",
]


class ConfigParseError(Exception):
    def __init__(
        self, message: str = "Error while parsing config file"
    ) -> None:
        super().__init__(message)


def get_config(filepath: str = "config.txt") -> dict[str, str]:
    config: dict[str, str] = {}
    try:
        with open(filepath) as f:
            for line in f:
                line = line.strip()
                if not line.startswith("#"):
                    args = line.split("=")
                    if len(args) != 2:
                        print("KEY=VALUE syntax not respected")
                        raise ConfigParseError(
                            "KEY=VALUE syntax not respected"
                        )

                    if args[0] in VALID_KEYS:
                        config.update({args[0].strip(): args[1].strip()})
        for key in VALID_KEYS:
            if key not in config:  # .get(key):
                raise ConfigParseError(f"Missing mandatory key: {key}")
        return config
    except (
        FileNotFoundError,
        PermissionError,
        IsADirectoryError,
        OSError,
        UnicodeDecodeError,
    ) as e:
        raise ConfigParseError(f"Error while opening file: {e}")


def main() -> None:

    if len(sys.argv) != 2:
        print("Need one argument")
        return
    filepath = sys.argv[1]
    try:
        config = get_config(filepath)
        for key, value in config.items():
            print(f"{key}={value}")

    except ConfigParseError as e:
        print(e)


if __name__ == "__main__":
    main()

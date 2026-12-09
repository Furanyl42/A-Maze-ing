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
        super().__init__(self, message)


def get_config() -> dict[str, str] | None:
    config = {}
    try:
        with open("config.txt") as f:
            for line in f:
                if not line.startswith("#"):
                    args = line.split("=")
                    if len(args) != 2:
                        print("KEY=VALUE syntax not respected")
                        return None
                        # raise ConfigParseError("KEY=VALUE syntax not respected")

                    if args[0] in VALID_KEYS:
                        config.update(
                            {args[0].strip("\n"): args[1].strip("\n")}
                        )
        missing = False
        for key in VALID_KEYS:
            if not config.get(key):
                missing = True
                print(f"Missing mandatory key: {key}")
        if missing:
            return None
        return config
    except (
        FileNotFoundError,
        PermissionError,
        IsADirectoryError,
        OSError,
        UnicodeDecodeError,
    ) as e:
        print(f"Error while opening file: {e}")
        return None


def main() -> None:
    config = get_config()
    if config:
        for key, value in config.items():
            print(f"{key}={value}")


if __name__ == "__main__":
    main()

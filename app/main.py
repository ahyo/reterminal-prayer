from __future__ import annotations

import argparse
import sys
import time

from .config import load_config
from .engine import PrayerEngine
from .ui.main_window import run_app


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Aplikasi jadwal sholat untuk reTerminal.")
    parser.add_argument(
        "--config",
        type=str,
        default=None,
        help="Path ke file konfigurasi TOML (default: config/app_config.toml).",
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Jalankan tanpa antarmuka grafis.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    config = load_config() if args.config is None else load_config(args.config)
    engine = PrayerEngine(config)

    if args.headless:
        engine.start()
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            engine.stop()
        return 0

    run_app(engine, config)
    return 0


if __name__ == "__main__":
    sys.exit(main())

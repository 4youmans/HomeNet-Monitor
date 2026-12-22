"""Stage-one command-line entry point for the SpiderNet inventory."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from app.core.config import ConfigError, app_data_dir, load_or_create_config
from app.core.loader import Device, DeviceFileError, load_devices
from app.core.logging_setup import configure_logging


def print_inventory(devices: list[Device]) -> None:
    """Print a compact view of the validated inventory."""
    if not devices:
        print("Список устройств пуст.")
        return
    rows = [
        ("IP", "MAC", "Производитель", "Имя", "Тип", "Первое появление", "Последнее появление"),
        *[
            (
                device.ip,
                device.mac,
                device.vendor or "—",
                device.hostname or "—",
                device.type.value,
                device.first_seen.isoformat(timespec="seconds"),
                device.last_seen.isoformat(timespec="seconds"),
            )
            for device in devices
        ],
    ]
    widths = [max(len(row[column]) for row in rows) for column in range(len(rows[0]))]
    for index, row in enumerate(rows):
        print("  ".join(value.ljust(widths[column]) for column, value in enumerate(row)))
        if index == 0:
            print("  ".join("─" * width for width in widths))
    print(f"Устройств в файле — {len(devices)}")


def main(argv: Sequence[str] | None = None) -> int:
    """Load settings and display a local inventory without network access."""
    parser = argparse.ArgumentParser(description="Просмотр локального списка устройств SpiderNet")
    parser.add_argument("--config", type=Path, help="Путь к файлу настроек")
    parser.add_argument("--devices", type=Path, help="Путь к devices.json для этого запуска")
    args = parser.parse_args(argv)
    config_path = (args.config or app_data_dir() / "config.json").expanduser().absolute()
    logger = configure_logging(config_path.parent / "log")
    try:
        config = load_or_create_config(config_path)
        devices_path = args.devices.expanduser().absolute() if args.devices else config.devices_file
        devices = load_devices(devices_path)
    except (ConfigError, DeviceFileError) as exc:
        logger.error("%s", exc)
        print(f"Ошибка — {exc}", file=sys.stderr)
        return 1
    logger.info("Loaded %d devices from %s", len(devices), devices_path)
    print_inventory(devices)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

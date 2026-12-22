"""Read a user-maintained local inventory from JSON."""

from __future__ import annotations

import ipaddress
import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import StrEnum
from pathlib import Path
from typing import Any


class DeviceFileError(ValueError):
    """The inventory file could not be read or validated."""


class DeviceType(StrEnum):
    """Supported categories for nodes in the inventory."""

    ROUTER = "router"
    PC = "pc"
    LAPTOP = "laptop"
    PHONE = "phone"
    IOT = "iot"
    ACCESS_POINT = "access_point"
    OTHER = "other"


@dataclass(frozen=True, slots=True)
class Device:
    """A device from the inventory. Times are normalized to UTC."""

    ip: str
    mac: str
    vendor: str
    hostname: str
    type: DeviceType
    first_seen: datetime
    last_seen: datetime


def _text(record: dict[str, Any], field: str, *, optional: bool = False) -> str:
    value = record.get(field)
    if optional and value is None:
        return ""
    if not isinstance(value, str) or (not optional and not value.strip()):
        raise DeviceFileError(f"Поле {field} должно быть {'строкой' if optional else 'непустой строкой'}.")
    return value.strip()


def _mac(value: str) -> str:
    patterns = (
        r"(?:[0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}",
        r"(?:[0-9a-fA-F]{2}-){5}[0-9a-fA-F]{2}",
        r"[0-9a-fA-F]{12}",
    )
    if not any(re.fullmatch(pattern, value) for pattern in patterns):
        raise DeviceFileError("mac должен содержать шесть шестнадцатеричных октетов.")
    compact = value.replace(":", "").replace("-", "").upper()
    return ":".join(compact[i:i + 2] for i in range(0, 12, 2))


def _timestamp(value: str, field: str) -> datetime:
    try:
        result = datetime.fromisoformat(value)
    except ValueError as exc:
        raise DeviceFileError(f"{field} должен содержать дату ISO 8601.") from exc
    if result.tzinfo is None:
        result = result.replace(tzinfo=timezone.utc)
    return result.astimezone(timezone.utc)


def parse_device(record: object) -> Device:
    """Validate one record and normalize its addresses and timestamps."""
    if not isinstance(record, dict):
        raise DeviceFileError("Каждое устройство должно быть объектом JSON.")
    try:
        ip = str(ipaddress.ip_address(_text(record, "ip")))
    except ValueError as exc:
        raise DeviceFileError("ip должен содержать корректный адрес IPv4 или IPv6.") from exc
    mac = _mac(_text(record, "mac"))
    try:
        kind = DeviceType(_text(record, "type").lower())
    except ValueError as exc:
        allowed = ", ".join(item.value for item in DeviceType)
        raise DeviceFileError(f"Недопустимый type. Возможные значения — {allowed}.") from exc
    first = _timestamp(_text(record, "first_seen"), "first_seen")
    last = _timestamp(_text(record, "last_seen"), "last_seen")
    if last < first:
        raise DeviceFileError("last_seen не может быть раньше first_seen.")
    return Device(
        ip=ip,
        mac=mac,
        vendor=_text(record, "vendor", optional=True),
        hostname=_text(record, "hostname", optional=True),
        type=kind,
        first_seen=first,
        last_seen=last,
    )


def load_devices(path: Path) -> list[Device]:
    """Load the entire inventory, rejecting invalid or duplicate records."""
    try:
        with path.open(encoding="utf-8-sig") as stream:
            records = json.load(stream)
    except json.JSONDecodeError as exc:
        raise DeviceFileError(
            f"Некорректный JSON в {path}, строка {exc.lineno}, столбец {exc.colno}."
        ) from exc
    except (OSError, UnicodeError) as exc:
        raise DeviceFileError(f"Не удалось прочитать список {path} — {exc}") from exc
    if not isinstance(records, list):
        raise DeviceFileError("Список устройств должен быть массивом JSON.")

    devices: list[Device] = []
    seen: set[str] = set()
    for index, record in enumerate(records, start=1):
        try:
            device = parse_device(record)
            if device.mac in seen:
                raise DeviceFileError(f"Повторяется MAC {device.mac}.")
        except DeviceFileError as exc:
            raise DeviceFileError(f"Устройство {index} — {exc}") from exc
        seen.add(device.mac)
        devices.append(device)
    return devices

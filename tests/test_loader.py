"""Tests for the local JSON inventory reader."""

import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from app.core.loader import DeviceFileError, DeviceType, load_devices, parse_device


def record(**changes: object) -> dict[str, object]:
    result: dict[str, object] = {
        "ip": "192.0.2.10",
        "mac": "02-00-00-00-00-10",
        "vendor": "Example",
        "hostname": "laptop",
        "type": "laptop",
        "first_seen": "2026-01-10T09:00:00Z",
        "last_seen": "2026-01-10T12:00:00+02:00",
    }
    return result | changes


class LoaderTests(unittest.TestCase):
    def setUp(self) -> None:
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "devices.json"

    def write(self, data: object) -> None:
        self.path.write_text(json.dumps(data), encoding="utf-8")

    def test_normalizes_record(self) -> None:
        device = parse_device(record())
        self.assertEqual(device.mac, "02:00:00:00:00:10")
        self.assertEqual(device.type, DeviceType.LAPTOP)
        self.assertEqual(device.last_seen, datetime(2026, 1, 10, 10, tzinfo=timezone.utc))

    def test_optional_fields_and_naive_dates(self) -> None:
        device = parse_device(record(vendor=None, hostname="", first_seen="2026-01-10", last_seen="2026-01-11"))
        self.assertEqual(device.vendor, "")
        self.assertEqual(device.first_seen.tzinfo, timezone.utc)

    def test_ipv6_and_compact_mac(self) -> None:
        device = parse_device(record(ip="2001:db8::1", mac="0200000000ab"))
        self.assertEqual(device.ip, "2001:db8::1")
        self.assertEqual(device.mac, "02:00:00:00:00:AB")

    def test_invalid_fields(self) -> None:
        for changes in (
            {"ip": "not-an-address"},
            {"mac": "invalid"},
            {"type": "unknown"},
            {"first_seen": "yesterday"},
            {"last_seen": "2025-01-01"},
            {"vendor": 42},
        ):
            with self.subTest(changes=changes):
                with self.assertRaises(DeviceFileError):
                    parse_device(record(**changes))

    def test_missing_and_invalid_json(self) -> None:
        with self.assertRaises(DeviceFileError):
            load_devices(self.path)
        self.path.write_text("{", encoding="utf-8")
        with self.assertRaisesRegex(DeviceFileError, "строка 1"):
            load_devices(self.path)

    def test_root_must_be_array(self) -> None:
        self.write(record())
        with self.assertRaisesRegex(DeviceFileError, "массивом"):
            load_devices(self.path)

    def test_duplicate_mac_is_rejected(self) -> None:
        self.write([record(), record(mac="02:00:00:00:00:10")])
        with self.assertRaisesRegex(DeviceFileError, "Повторяется MAC"):
            load_devices(self.path)

    def test_invalid_record_reports_position(self) -> None:
        self.write([record(), 3])
        with self.assertRaisesRegex(DeviceFileError, "Устройство 2"):
            load_devices(self.path)

    def test_empty_inventory_and_utf8_bom(self) -> None:
        self.path.write_text("[]", encoding="utf-8-sig")
        self.assertEqual(load_devices(self.path), [])

    def test_loads_multiple_records(self) -> None:
        self.write([record(), record(ip="192.0.2.11", mac="020000000011")])
        self.assertEqual(len(load_devices(self.path)), 2)


if __name__ == "__main__":
    unittest.main()

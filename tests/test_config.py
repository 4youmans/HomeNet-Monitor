"""Tests for local settings."""

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.core.config import (
    Config,
    ConfigError,
    app_data_dir,
    load_config,
    load_or_create_config,
    save_config,
)


class ConfigTests(unittest.TestCase):
    def setUp(self) -> None:
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.path = self.root / "settings" / "config.json"

    def write_settings(self, data: object) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(data), encoding="utf-8")

    def test_windows_data_directory(self) -> None:
        with patch.dict(os.environ, {"LOCALAPPDATA": str(self.root)}):
            self.assertEqual(app_data_dir(), self.root / "SpiderNet")

    def test_round_trip(self) -> None:
        config = Config(self.root / "devices.json", "light", False)
        save_config(config, self.path)
        self.assertEqual(load_config(self.path), config)

    def test_relative_path_is_based_on_config_directory(self) -> None:
        self.write_settings({"devices_file": "../devices.json"})
        self.assertEqual(load_config(self.path).devices_file, self.path.parent / "../devices.json")

    def test_first_run_creates_settings(self) -> None:
        config = load_or_create_config(self.path)
        self.assertTrue(self.path.is_file())
        self.assertEqual(load_config(self.path), config)
        self.assertEqual(config.theme, "dark")

    def test_invalid_settings_are_not_overwritten(self) -> None:
        self.path.parent.mkdir(parents=True)
        self.path.write_text("{broken", encoding="utf-8")
        with self.assertRaises(ConfigError):
            load_or_create_config(self.path)
        self.assertEqual(self.path.read_text(encoding="utf-8"), "{broken")

    def test_invalid_fields(self) -> None:
        for data in (
            [],
            {},
            {"devices_file": ""},
            {"devices_file": "devices.json", "theme": "unknown"},
            {"devices_file": "devices.json", "animations": 1},
        ):
            with self.subTest(data=data):
                self.write_settings(data)
                with self.assertRaises(ConfigError):
                    load_config(self.path)


if __name__ == "__main__":
    unittest.main()

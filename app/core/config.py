"""Load and save SpiderNet's local settings."""

from __future__ import annotations

import json
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, cast

Theme = Literal["dark", "light", "system"]
THEMES = {"dark", "light", "system"}


class ConfigError(ValueError):
    """The settings file could not be read, validated, or saved."""


@dataclass(frozen=True, slots=True)
class Config:
    """Settings shared by the command line and the future desktop window."""

    devices_file: Path
    theme: Theme = "dark"
    animations: bool = True


def app_data_dir() -> Path:
    """Return the per-user application data directory."""
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        base = Path(local_app_data)
    elif os.name == "nt":
        base = Path.home() / "AppData" / "Local"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", str(Path.home() / ".local" / "share")))
    return base / "SpiderNet"


def default_config() -> Config:
    """Use devices.json in the working directory on first launch."""
    return Config(devices_file=Path.cwd() / "devices.json")


def save_config(config: Config, path: Path) -> None:
    """Replace the settings file atomically after writing its contents."""
    payload = {
        "devices_file": str(config.devices_file),
        "theme": config.theme,
        "animations": config.animations,
    }
    temporary: Path | None = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent, delete=False
        ) as stream:
            temporary = Path(stream.name)
            json.dump(payload, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
        os.replace(temporary, path)
    except OSError as exc:
        raise ConfigError(f"Не удалось сохранить настройки в {path} — {exc}") from exc
    finally:
        if temporary is not None:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass


def load_config(path: Path) -> Config:
    """Load settings. Relative device paths are relative to the settings file."""
    try:
        with path.open(encoding="utf-8-sig") as stream:
            data = json.load(stream)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ConfigError(f"Не удалось прочитать настройки из {path} — {exc}") from exc

    if not isinstance(data, dict):
        raise ConfigError("Настройки должны быть объектом JSON.")
    devices_file = data.get("devices_file")
    theme = data.get("theme", "dark")
    animations = data.get("animations", True)
    if not isinstance(devices_file, str) or not devices_file.strip():
        raise ConfigError("devices_file должен содержать непустой путь.")
    if not isinstance(theme, str) or theme not in THEMES:
        raise ConfigError("theme должен быть dark, light или system.")
    if not isinstance(animations, bool):
        raise ConfigError("animations должен быть логическим значением.")

    device_path = Path(devices_file).expanduser()
    if not device_path.is_absolute():
        device_path = path.parent / device_path
    return Config(device_path, cast(Theme, theme), animations)


def load_or_create_config(path: Path) -> Config:
    """Create defaults only when the settings file does not exist."""
    if path.exists():
        return load_config(path)
    config = default_config()
    save_config(config, path)
    return config

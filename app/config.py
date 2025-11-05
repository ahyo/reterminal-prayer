from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Mapping
import tomllib


CONFIG_FILE = Path("config/app_config.toml")


@dataclass(slots=True)
class LocationSettings:
    city: str
    country: str
    latitude: float
    longitude: float
    timezone: str


@dataclass(slots=True)
class CalculationSettings:
    method: str = "MWL"
    asr_juristic: str = "shafii"
    high_latitude_rule: str = "night_middle"


@dataclass(slots=True)
class AlarmSettings:
    enabled: bool = True
    audio_file: Path | None = None
    volume: float = 1.0
    duration_minutes: int = 3
    prayers: list[str] = field(default_factory=lambda: ["Fajr", "Dhuhr", "Asr", "Maghrib", "Isha"])


@dataclass(slots=True)
class IotSettings:
    enabled: bool = False
    provider: str = "mqtt"
    topic: str = "reterminal/prayer/{event}"
    host: str = "localhost"
    port: int = 1883
    username: str | None = None
    password: str | None = None


@dataclass(slots=True)
class PrayerAppConfig:
    location: LocationSettings
    calculation: CalculationSettings
    alarms: AlarmSettings
    iot: IotSettings

    @property
    def audio_file(self) -> Path | None:
        return self.alarms.audio_file


def load_config(config_file: Path | str | None = None) -> PrayerAppConfig:
    """Load the application configuration from TOML."""
    file_path = Path(config_file) if config_file else CONFIG_FILE
    data = _read_toml(file_path)

    location = data.get("location", {})
    calculation = data.get("calculation", {})
    alarms = data.get("alarms", {})
    iot = data.get("iot", {})

    alarm_audio = alarms.get("audio_file")
    audio_path = Path(alarm_audio) if alarm_audio else None

    return PrayerAppConfig(
        location=LocationSettings(
            city=str(location.get("city", "Jakarta")),
            country=str(location.get("country", "Indonesia")),
            latitude=float(location.get("latitude", -6.2088)),
            longitude=float(location.get("longitude", 106.8456)),
            timezone=str(location.get("timezone", "Asia/Jakarta")),
        ),
        calculation=CalculationSettings(
            method=str(calculation.get("method", "MWL")),
            asr_juristic=str(calculation.get("asr_juristic", "shafii")),
            high_latitude_rule=str(calculation.get("high_latitude_rule", "night_middle")),
        ),
        alarms=AlarmSettings(
            enabled=bool(alarms.get("enabled", True)),
            audio_file=audio_path,
            volume=float(alarms.get("volume", 1.0)),
            duration_minutes=int(alarms.get("duration_minutes", 3)),
            prayers=_ensure_str_list(alarms.get("prayers", ["Fajr", "Dhuhr", "Asr", "Maghrib", "Isha"])),
        ),
        iot=IotSettings(
            enabled=bool(iot.get("enabled", False)),
            provider=str(iot.get("provider", "mqtt")),
            topic=str(iot.get("topic", "reterminal/prayer/{event}")),
            host=str(iot.get("host", "localhost")),
            port=int(iot.get("port", 1883)),
            username=_optional_str(iot.get("username")),
            password=_optional_str(iot.get("password")),
        ),
    )


def _read_toml(path: Path) -> Mapping[str, Any]:
    if not path.exists():
        msg = f"Config file not found: {path}"
        raise FileNotFoundError(msg)
    with path.open("rb") as f:
        return tomllib.load(f)


def _optional_str(value: Any) -> str | None:
    if value in (None, "", "null", "None"):
        return None
    return str(value)


def _ensure_str_list(values: Any) -> list[str]:
    if values is None:
        return []
    if isinstance(values, str):
        return [values]
    if isinstance(values, Iterable):
        return [str(item) for item in values]
    return [str(values)]

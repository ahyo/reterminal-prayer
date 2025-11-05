from __future__ import annotations

import threading
import time
from pathlib import Path
from typing import Optional

from .scheduler import PrayerEvent

try:
    import simpleaudio  # type: ignore
except ImportError:  # pragma: no cover - optional dependency
    simpleaudio = None  # type: ignore


class AlarmManager:
    """Manage audio alarms for prayer events."""

    def __init__(
        self,
        audio_file: Optional[Path],
        volume: float = 1.0,
        duration_minutes: int = 3,
    ) -> None:
        self.audio_file = audio_file
        self.volume = max(0.0, min(volume, 1.0))
        self.duration_seconds = max(30, int(duration_minutes * 60))
        self._lock = threading.Lock()

    def trigger_alarm(self, event: PrayerEvent) -> None:
        threading.Thread(
            target=self._play_alarm,
            args=(event,),
            name=f"Alarm-{event.name}",
            daemon=True,
        ).start()

    def _play_alarm(self, event: PrayerEvent) -> None:
        has_played = False
        if self.audio_file and self.audio_file.exists() and self.audio_file.suffix.lower() == ".wav":
            has_played = self._play_wave_file(self.audio_file)

        if not has_played:
            self._fallback_beep(event)

    def _play_wave_file(self, path: Path) -> bool:
        if simpleaudio is None:
            return False

        try:
            wave_obj = simpleaudio.WaveObject.from_wave_file(str(path))
        except Exception:
            return False

        play_obj = wave_obj.play()
        time.sleep(min(self.duration_seconds, wave_obj.num_frames / wave_obj.sample_rate))
        play_obj.stop()
        return True

    def _fallback_beep(self, event: PrayerEvent) -> None:
        # Fallback simple beep; can be replaced with custom command.
        end_time = time.time() + self.duration_seconds
        while time.time() < end_time:
            print(f"\a[ALARM] {event.name} - {event.time:%H:%M}")
            time.sleep(2)

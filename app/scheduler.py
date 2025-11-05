from __future__ import annotations

import datetime as dt
import threading
from dataclasses import dataclass
from typing import Callable, Iterable, List, Optional


@dataclass(slots=True)
class PrayerEvent:
    name: str
    time: dt.datetime
    enabled: bool = True


class PrayerScheduler:
    """Threaded scheduler that fires prayer events at their scheduled times."""

    def __init__(self, on_trigger: Callable[[PrayerEvent], None]) -> None:
        self._on_trigger = on_trigger
        self._events: List[PrayerEvent] = []
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._update_event = threading.Event()
        self._thread: Optional[threading.Thread] = None

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run, name="PrayerScheduler", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        self._update_event.set()
        if self._thread:
            self._thread.join(timeout=2.0)

    def update_schedule(self, events: Iterable[PrayerEvent]) -> None:
        with self._lock:
            self._events = sorted(events, key=lambda e: e.time)
        self._update_event.set()

    def upcoming_event(self, now: dt.datetime | None = None) -> PrayerEvent | None:
        reference = now or dt.datetime.now(dt.timezone.utc)
        with self._lock:
            for event in self._events:
                if event.time > reference and event.enabled:
                    return event
        return None

    def _run(self) -> None:
        while not self._stop_event.is_set():
            event = self._next_event()
            if not event:
                self._wait_for_update(timeout=60.0)
                continue

            wait_seconds = (event.time - dt.datetime.now(event.time.tzinfo)).total_seconds()
            if wait_seconds > 0:
                if self._wait_for_update(timeout=wait_seconds):
                    continue

            if event.enabled:
                try:
                    self._on_trigger(event)
                finally:
                    self._remove_event(event)
            else:
                self._remove_event(event)

    def _next_event(self) -> PrayerEvent | None:
        now = dt.datetime.now(dt.timezone.utc)
        with self._lock:
            for event in self._events:
                if event.time > now:
                    return event
        return None

    def _remove_event(self, event: PrayerEvent) -> None:
        with self._lock:
            self._events = [e for e in self._events if e != event]

    def _wait_for_update(self, timeout: float) -> bool:
        triggered = self._update_event.wait(timeout=timeout)
        if triggered:
            self._update_event.clear()
        return triggered

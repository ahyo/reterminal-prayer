from __future__ import annotations

import datetime as dt
import threading
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional

from zoneinfo import ZoneInfo

from .alarm import AlarmManager
from .config import PrayerAppConfig
from .iot import IoTBridge
from .prayer_calculator import PRAYER_ORDER, PrayerTimeCalculator, PrayerTimes
from .scheduler import PrayerEvent, PrayerScheduler


EventListener = Callable[[PrayerEvent], None]


@dataclass(slots=True)
class DailyPrayerSchedule:
    date: dt.date
    times: PrayerTimes


class PrayerEngine:
    """High-level application engine coordinating schedule, alarms, and IoT bridge."""

    def __init__(self, config: PrayerAppConfig) -> None:
        self.config = config
        self._timezone = ZoneInfo(config.location.timezone)
        self._calculator = PrayerTimeCalculator(
            method=config.calculation.method,
            asr_juristic=config.calculation.asr_juristic,
            high_latitude_rule=config.calculation.high_latitude_rule,
        )
        self._scheduler = PrayerScheduler(self._on_prayer_event)
        self._alarm_manager = AlarmManager(
            audio_file=config.alarms.audio_file,
            volume=config.alarms.volume,
            duration_minutes=config.alarms.duration_minutes,
        )
        self._iot_bridge = IoTBridge(
            enabled=config.iot.enabled,
            topic_template=config.iot.topic,
            host=config.iot.host,
            port=config.iot.port,
            username=config.iot.username,
            password=config.iot.password,
        )
        self._listeners: List[EventListener] = []
        self._refresh_timer: Optional[threading.Timer] = None
        self._schedules: Dict[dt.date, DailyPrayerSchedule] = {}
        self._lock = threading.Lock()

    def add_listener(self, listener: EventListener) -> None:
        self._listeners.append(listener)

    @property
    def timezone(self) -> ZoneInfo:
        return self._timezone

    def start(self) -> None:
        self._iot_bridge.start()
        self._scheduler.start()
        self.refresh_schedule()
        self._schedule_refresh_timer()

    def stop(self) -> None:
        self._scheduler.stop()
        self._iot_bridge.stop()
        if self._refresh_timer:
            self._refresh_timer.cancel()

    def refresh_schedule(self) -> None:
        today = dt.date.today()
        schedules: Dict[dt.date, DailyPrayerSchedule] = {}
        events: List[PrayerEvent] = []
        enabled_prayers = {name.lower() for name in self.config.alarms.prayers}
        alarms_enabled = self.config.alarms.enabled

        for day_offset in range(2):
            target_date = today + dt.timedelta(days=day_offset)
            times = self._calculator.calculate_day(
                target_date,
                self.config.location.latitude,
                self.config.location.longitude,
                self.config.location.timezone,
            )
            schedules[target_date] = DailyPrayerSchedule(date=target_date, times=times)
            times_dict = times.as_dict()
            for prayer_name in PRAYER_ORDER:
                if prayer_name == "Sunrise":
                    continue
                event_time = times_dict[prayer_name]
                enabled = alarms_enabled and prayer_name.lower() in enabled_prayers
                events.append(PrayerEvent(prayer_name, event_time, enabled))

        with self._lock:
            self._schedules = schedules

        self._scheduler.update_schedule(events)

    def upcoming_event(self) -> PrayerEvent | None:
        return self._scheduler.upcoming_event()

    def get_schedule(self, date: dt.date | None = None) -> Optional[DailyPrayerSchedule]:
        target_date = date or dt.date.today()
        with self._lock:
            return self._schedules.get(target_date)

    def _schedule_refresh_timer(self) -> None:
        now = dt.datetime.now(self._timezone)
        next_run = dt.datetime.combine(now.date() + dt.timedelta(days=1), dt.time(0, 5), tzinfo=self._timezone)
        delay = max(60.0, (next_run - now).total_seconds())

        def _refresh() -> None:
            self.refresh_schedule()
            self._schedule_refresh_timer()

        timer = threading.Timer(delay, _refresh)
        timer.daemon = True
        try:
            timer.name = "ScheduleRefresher"
        except Exception:
            pass
        timer.start()
        self._refresh_timer = timer

    def _on_prayer_event(self, event: PrayerEvent) -> None:
        if event.enabled:
            self._alarm_manager.trigger_alarm(event)
        self._iot_bridge.publish_event(event)
        for listener in list(self._listeners):
            try:
                listener(event)
            except Exception as exc:
                print(f"[Engine] Listener error: {exc}")

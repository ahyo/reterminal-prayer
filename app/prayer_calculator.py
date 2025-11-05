from __future__ import annotations

import datetime as dt
import math
from dataclasses import dataclass
from typing import Dict, Iterable, Mapping

from zoneinfo import ZoneInfo


SECONDS_PER_HOUR = 3600
RISE_SET_ANGLE = 0.833  # atmospheric refraction + solar radius


CALCULATION_METHODS: Mapping[str, Dict[str, float | int]] = {
    "MWL": {"fajr": 18.0, "isha": 17.0},
    "ISNA": {"fajr": 15.0, "isha": 15.0},
    "Egypt": {"fajr": 19.5, "isha": 17.5},
    "Karachi": {"fajr": 18.0, "isha": 18.0},
    "Makkah": {"fajr": 18.5, "isha_interval": 90},
    "Tehran": {"fajr": 17.7, "isha": 14.0, "maghrib": 4.5},
    "Jafari": {"fajr": 16.0, "isha": 14.0, "maghrib": 4.0},
}


PRAYER_ORDER: tuple[str, ...] = ("Fajr", "Sunrise", "Dhuhr", "Asr", "Maghrib", "Isha")


@dataclass(slots=True)
class PrayerTimes:
    fajr: dt.datetime
    sunrise: dt.datetime
    dhuhr: dt.datetime
    asr: dt.datetime
    maghrib: dt.datetime
    isha: dt.datetime

    def as_dict(self) -> Dict[str, dt.datetime]:
        return {
            "Fajr": self.fajr,
            "Sunrise": self.sunrise,
            "Dhuhr": self.dhuhr,
            "Asr": self.asr,
            "Maghrib": self.maghrib,
            "Isha": self.isha,
        }


class PrayerTimeCalculator:
    """Prayer time calculator based on the PrayTimes algorithm."""

    def __init__(
        self,
        method: str = "MWL",
        asr_juristic: str = "shafii",
        high_latitude_rule: str = "night_middle",
    ) -> None:
        method_key = method if method in CALCULATION_METHODS else "MWL"
        self.method = method_key
        self.params = CALCULATION_METHODS[method_key]
        self.asr_factor = 1 if asr_juristic.lower() == "shafii" else 2
        self.high_latitude_rule = high_latitude_rule

    def calculate_day(
        self,
        date: dt.date,
        latitude: float,
        longitude: float,
        timezone_name: str,
    ) -> PrayerTimes:
        tz = ZoneInfo(timezone_name)
        tz_offset_hours = self._timezone_offset_hours(date, tz)
        julian_date = self._julian_day(date) - longitude / (15 * 24)

        times = {
            "Fajr": 5.0,
            "Sunrise": 6.0,
            "Dhuhr": 12.0,
            "Asr": 13.0,
            "Sunset": 18.0,
            "Maghrib": 18.0,
            "Isha": 19.0,
        }

        for _ in range(5):
            times = self._compute_times(times, julian_date, latitude)

        times = self._adjust_times(times, tz_offset_hours, longitude)
        times = self._apply_high_latitude_adjustments(times, latitude)

        prayer_datetimes = {
            name: self._float_time_to_datetime(times[name], date, tz)
            for name in PRAYER_ORDER
        }

        return PrayerTimes(
            fajr=prayer_datetimes["Fajr"],
            sunrise=prayer_datetimes["Sunrise"],
            dhuhr=prayer_datetimes["Dhuhr"],
            asr=prayer_datetimes["Asr"],
            maghrib=prayer_datetimes["Maghrib"],
            isha=prayer_datetimes["Isha"],
        )

    # --- Core PrayTimes implementation -------------------------------------------------

    def _compute_times(
        self,
        times: Dict[str, float],
        julian_date: float,
        latitude: float,
    ) -> Dict[str, float]:
        day_portions = {name: val / 24 for name, val in times.items()}

        fajr = self._sun_angle_time(self.params["fajr"], day_portions["Fajr"], julian_date, latitude, -1)
        sunrise = self._sun_angle_time(RISE_SET_ANGLE, day_portions["Sunrise"], julian_date, latitude, -1)
        dhuhr = self._mid_day(day_portions["Dhuhr"], julian_date)
        asr = self._asr_time(self.asr_factor, day_portions["Asr"], julian_date, latitude)
        sunset = self._sun_angle_time(RISE_SET_ANGLE, day_portions["Sunset"], julian_date, latitude, 1)

        if "maghrib" in self.params:
            maghrib = self._sun_angle_time(self.params["maghrib"], day_portions["Maghrib"], julian_date, latitude, 1)
        elif "maghrib_interval" in self.params:
            maghrib = sunset + float(self.params["maghrib_interval"]) / 60
        else:
            maghrib = sunset

        if "isha" in self.params:
            isha = self._sun_angle_time(self.params["isha"], day_portions["Isha"], julian_date, latitude, 1)
        elif "isha_interval" in self.params:
            isha = sunset + float(self.params["isha_interval"]) / 60
        else:
            isha = sunset + 1.5

        return {
            "Fajr": fajr,
            "Sunrise": sunrise,
            "Dhuhr": dhuhr,
            "Asr": asr,
            "Sunset": sunset,
            "Maghrib": maghrib,
            "Isha": isha,
        }

    def _mid_day(self, time_portion: float, julian_date: float) -> float:
        eq_time = self._equation_of_time(julian_date + time_portion)
        return _fix_hour(12 - eq_time)

    def _sun_angle_time(
        self,
        angle: float,
        time_portion: float,
        julian_date: float,
        latitude: float,
        direction: int,
    ) -> float:
        declination = self._sun_declination(julian_date + time_portion)
        noon = self._mid_day(time_portion, julian_date)

        lat_rad = math.radians(latitude)
        decl_rad = math.radians(declination)
        angle_rad = math.radians(angle)

        numerator = -math.sin(angle_rad) - math.sin(lat_rad) * math.sin(decl_rad)
        denominator = math.cos(lat_rad) * math.cos(decl_rad)
        denominator = max(denominator, 1e-9)

        t = math.degrees(math.acos(_clamp(numerator / denominator, -1.0, 1.0))) / 15.0
        return noon + direction * t

    def _asr_time(
        self,
        factor: float,
        time_portion: float,
        julian_date: float,
        latitude: float,
    ) -> float:
        declination = self._sun_declination(julian_date + time_portion)
        lat_rad = math.radians(latitude)
        decl_rad = math.radians(declination)
        angle = -math.degrees(math.atan(1.0 / (factor + math.tan(abs(lat_rad - decl_rad)))))
        return self._sun_angle_time(abs(angle), time_portion, julian_date, latitude, 1)

    def _adjust_times(
        self,
        times: Dict[str, float],
        timezone_offset_hours: float,
        longitude: float,
    ) -> Dict[str, float]:
        adjusted: Dict[str, float] = {}
        for name, value in times.items():
            adjusted[name] = _fix_hour(value + timezone_offset_hours - longitude / 15.0)
        return adjusted

    def _apply_high_latitude_adjustments(
        self,
        times: Dict[str, float],
        latitude: float,
    ) -> Dict[str, float]:
        if self.high_latitude_rule not in {"night_middle", "one_seventh", "angle_based"}:
            return times

        sunrise = times["Sunrise"]
        sunset = times["Sunset"]
        night = self._time_diff(sunset, sunrise, future=True)

        # Fajr adjustment
        fajr_diff = self._time_diff(times["Fajr"], sunrise)
        fajr_limit = self._night_portion(self.params["fajr"], night)
        if math.isnan(fajr_diff) or fajr_diff > fajr_limit:
            times["Fajr"] = sunrise - fajr_limit

        # Isha adjustment
        isha_angle = self.params.get("isha", 0.0)
        if "isha_interval" in self.params:
            isha_limit = self.params["isha_interval"] / 60.0
        else:
            isha_limit = self._night_portion(float(isha_angle), night)

        isha_diff = self._time_diff(sunset, times["Isha"])
        if math.isnan(isha_diff) or isha_diff > isha_limit:
            times["Isha"] = sunset + isha_limit

        # Maghrib adjustment (for methods that depend on angle)
        if "maghrib" in self.params:
            maghrib_diff = self._time_diff(sunset, times["Maghrib"])
            maghrib_limit = self._night_portion(float(self.params["maghrib"]), night)
            if math.isnan(maghrib_diff) or maghrib_diff > maghrib_limit:
                times["Maghrib"] = sunset + maghrib_limit

        return times

    # --- Math helpers ------------------------------------------------------------------

    def _timezone_offset_hours(self, date: dt.date, tz: ZoneInfo) -> float:
        reference = dt.datetime.combine(date, dt.time(12, 0, tzinfo=tz))
        offset = reference.utcoffset() or dt.timedelta()
        return offset.total_seconds() / SECONDS_PER_HOUR

    def _julian_day(self, date: dt.date) -> float:
        year = date.year
        month = date.month
        day = date.day

        if month <= 2:
            year -= 1
            month += 12

        a = math.floor(year / 100)
        b = 2 - a + math.floor(a / 4)
        return (
            math.floor(365.25 * (year + 4716))
            + math.floor(30.6001 * (month + 1))
            + day
            + b
            - 1524.5
        )

    def _sun_position(self, julian_date: float) -> tuple[float, float]:
        d = julian_date - 2451545.0
        g = math.radians(_fix_angle(357.529 + 0.98560028 * d))
        q = _fix_angle(280.459 + 0.98564736 * d)
        l = math.radians(_fix_angle(q + 1.915 * math.sin(g) + 0.020 * math.sin(2 * g)))
        e = math.radians(23.439 - 0.00000036 * d)

        ra = math.degrees(math.atan2(math.cos(e) * math.sin(l), math.cos(l))) / 15.0
        ra = _fix_hour(ra)
        decl = math.degrees(math.asin(math.sin(e) * math.sin(l)))
        eq_time = q / 15.0 - ra
        return decl, eq_time

    def _sun_declination(self, julian_date: float) -> float:
        decl, _ = self._sun_position(julian_date)
        return decl

    def _equation_of_time(self, julian_date: float) -> float:
        _, eq_time = self._sun_position(julian_date)
        return eq_time

    def _night_portion(self, angle: float, night_duration: float) -> float:
        rule = self.high_latitude_rule
        if rule == "angle_based":
            return night_duration * angle / 60.0
        if rule == "one_seventh":
            return night_duration / 7.0
        return night_duration / 2.0

    def _time_diff(self, time1: float, time2: float, future: bool = False) -> float:
        diff = _fix_hour(time2 - time1)
        if future and diff < 0:
            diff += 24
        return diff

    def _float_time_to_datetime(self, hours: float, date: dt.date, tz: ZoneInfo) -> dt.datetime:
        hours = _fix_hour(hours)
        days_offset = math.floor(hours / 24.0)
        hour_fraction = hours - days_offset * 24.0
        base = dt.datetime.combine(date, dt.time(0, tzinfo=tz))
        delta = dt.timedelta(hours=hour_fraction)
        return base + dt.timedelta(days=days_offset) + delta


def _fix_angle(angle: float) -> float:
    return angle - 360.0 * math.floor(angle / 360.0)


def _fix_hour(hour: float) -> float:
    return hour - 24.0 * math.floor(hour / 24.0)


def _clamp(value: float, minimum: float, maximum: float) -> float:
    return max(min(value, maximum), minimum)

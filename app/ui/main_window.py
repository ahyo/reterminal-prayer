from __future__ import annotations

import datetime as dt

from PySide6.QtCore import QObject, Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..config import PrayerAppConfig
from ..engine import PrayerEngine
from ..prayer_calculator import PRAYER_ORDER
from ..scheduler import PrayerEvent
from .styles import BASE_STYLESHEET


class UiEventBridge(QObject):
    prayer_triggered = Signal(str, str)

    def emit_event(self, event: PrayerEvent) -> None:
        self.prayer_triggered.emit(event.name, event.time.isoformat())


class MainWindow(QMainWindow):
    """Qt main window showing daily prayer schedule and upcoming events."""

    def __init__(self, engine: PrayerEngine, config: PrayerAppConfig) -> None:
        super().__init__()
        self.engine = engine
        self.config = config
        self.event_bridge = UiEventBridge()
        self.event_bridge.prayer_triggered.connect(self._on_prayer_triggered)

        self.setWindowTitle("Jadwal Sholat reTerminal")
        self.resize(800, 480)
        self.setStyleSheet(BASE_STYLESHEET)

        self.title_label = QLabel("Jadwal Sholat reTerminal", alignment=Qt.AlignCenter)
        self.title_label.setObjectName("TitleLabel")

        self.location_label = QLabel(f"{config.location.city}, {config.location.country}", alignment=Qt.AlignCenter)
        self.location_label.setObjectName("LocationLabel")

        self.time_label = QLabel("", alignment=Qt.AlignCenter)
        self.time_label.setObjectName("SecondaryValue")

        info_grid = QGridLayout()
        info_grid.setSpacing(16)

        next_card, self.next_prayer_value, self.next_prayer_detail = self._create_info_card("Sholat berikutnya")
        countdown_card, self.countdown_value, self.countdown_detail = self._create_info_card("Waktu tersisa")
        last_card, self.last_event_value, self.last_event_detail = self._create_info_card("Alarm terakhir")

        info_grid.addWidget(next_card, 0, 0)
        info_grid.addWidget(countdown_card, 0, 1)
        info_grid.addWidget(last_card, 0, 2)
        info_grid.setColumnStretch(0, 1)
        info_grid.setColumnStretch(1, 1)
        info_grid.setColumnStretch(2, 1)

        self.schedule_table = QTableWidget(len(PRAYER_ORDER), 2)
        self.schedule_table.setHorizontalHeaderLabels(["Waktu", "Jam"])
        self.schedule_table.verticalHeader().setVisible(False)
        self.schedule_table.horizontalHeader().setStretchLastSection(True)
        self.schedule_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.schedule_table.setFocusPolicy(Qt.NoFocus)
        self.schedule_table.setSelectionMode(QTableWidget.NoSelection)
        self.schedule_table.setAlternatingRowColors(True)
        self.schedule_table.setShowGrid(False)
        self.schedule_table.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.schedule_table.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        for row_index in range(len(PRAYER_ORDER)):
            self.schedule_table.setRowHeight(row_index, 44)

        self.refresh_button = QPushButton("Perbarui Jadwal")
        self.refresh_button.clicked.connect(self._refresh_schedule)

        layout = QVBoxLayout()
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(18)
        layout.addWidget(self.title_label)
        layout.addWidget(self.location_label)
        layout.addWidget(self.time_label)

        info_container = QHBoxLayout()
        info_container.setContentsMargins(0, 0, 0, 0)
        info_container.addLayout(info_grid)
        layout.addLayout(info_container)

        layout.addWidget(self.schedule_table)
        layout.addWidget(self.refresh_button, alignment=Qt.AlignRight)

        self.next_prayer_value.setText("--")
        self.next_prayer_detail.setText("Menunggu jadwal")
        self.countdown_value.setText("--:--:--")
        self.countdown_detail.setText("")
        self.last_event_value.setText("Belum aktif")
        self.last_event_detail.setText("Menunggu jadwal")

        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)
        QTimer.singleShot(0, self.showFullScreen)

        self.engine.add_listener(self._handle_engine_event)
        self.engine.start()

        self._update_schedule_table()
        self._update_clock()

        self.clock_timer = QTimer(self)
        self.clock_timer.timeout.connect(self._update_clock)
        self.clock_timer.start(1000)

    def _refresh_schedule(self) -> None:
        self.engine.refresh_schedule()
        self._update_schedule_table()

    def _handle_engine_event(self, event: PrayerEvent) -> None:
        self.event_bridge.emit_event(event)

    def _on_prayer_triggered(self, name: str, iso_time: str) -> None:
        timestamp = dt.datetime.fromisoformat(iso_time)
        self.last_event_value.setText(name)
        self.last_event_detail.setText(timestamp.strftime("%d %b %Y • %H:%M:%S"))
        self._update_clock()

    def _update_schedule_table(self) -> None:
        schedule = self.engine.get_schedule()
        if not schedule:
            return
        times = schedule.times.as_dict()
        for row, prayer_name in enumerate(PRAYER_ORDER):
            name_item = QTableWidgetItem(prayer_name)
            name_item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            time_item = QTableWidgetItem(times[prayer_name].strftime("%H:%M"))
            time_item.setTextAlignment(Qt.AlignCenter)
            self.schedule_table.setItem(row, 0, name_item)
            self.schedule_table.setItem(row, 1, time_item)

    def _update_clock(self) -> None:
        now = dt.datetime.now(dt.timezone.utc).astimezone(self.engine.timezone)
        self.time_label.setText(now.strftime("%A, %d %B %Y %H:%M:%S"))

        upcoming = self.engine.upcoming_event()
        if upcoming:
            self.next_prayer_value.setText(upcoming.name)
            self.next_prayer_detail.setText(upcoming.time.strftime("%d %b %Y • %H:%M"))
            delta = upcoming.time - now.astimezone(upcoming.time.tzinfo)
            if delta.total_seconds() < 0:
                delta = dt.timedelta(0)
            self.countdown_value.setText(self._format_timedelta(delta))
            self.countdown_detail.setText("Menuju waktu adzan")
        else:
            self.next_prayer_value.setText("Selesai")
            self.next_prayer_detail.setText("Semua jadwal terlewat")
            self.countdown_value.setText("--:--:--")
            self.countdown_detail.setText("Menunggu hari berikutnya")

    @staticmethod
    def _format_timedelta(delta: dt.timedelta) -> str:
        seconds = int(delta.total_seconds())
        hours, remainder = divmod(seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        return f"{hours:02}:{minutes:02}:{seconds:02}"

    def _create_info_card(self, title: str) -> tuple[QFrame, QLabel, QLabel]:
        frame = QFrame()
        frame.setObjectName("InfoCard")
        frame_layout = QVBoxLayout(frame)
        frame_layout.setSpacing(6)

        title_label = QLabel(title.upper())
        title_label.setObjectName("InfoTitle")

        value_label = QLabel("--")
        value_label.setObjectName("InfoValue")

        detail_label = QLabel("")
        detail_label.setObjectName("SecondaryValue")

        frame_layout.addWidget(title_label)
        frame_layout.addWidget(value_label)
        frame_layout.addWidget(detail_label)
        frame_layout.addStretch()

        return frame, value_label, detail_label


def run_app(engine: PrayerEngine, config: PrayerAppConfig) -> None:
    app = QApplication.instance() or QApplication([])
    window = MainWindow(engine, config)
    window.show()
    app.exec()

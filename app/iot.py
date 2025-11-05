from __future__ import annotations

import json
import threading
from typing import Optional

from .scheduler import PrayerEvent

try:
    import paho.mqtt.client as mqtt  # type: ignore
except ImportError:  # pragma: no cover - optional dependency
    mqtt = None  # type: ignore


class IoTBridge:
    """Minimal IoT bridge that can publish prayer events to MQTT."""

    def __init__(
        self,
        enabled: bool,
        topic_template: str,
        host: str,
        port: int,
        username: Optional[str],
        password: Optional[str],
    ) -> None:
        self.enabled = enabled and mqtt is not None
        self.topic_template = topic_template
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self._client: Optional[mqtt.Client] = None
        self._lock = threading.Lock()

    def start(self) -> None:
        if not self.enabled:
            return
        with self._lock:
            if self._client:
                return
            client = mqtt.Client()
            if self.username:
                client.username_pw_set(self.username, self.password)
            try:
                client.connect(self.host, self.port, keepalive=60)
                client.loop_start()
            except Exception as exc:  # pragma: no cover - network dependent
                print(f"[IoT] Failed to connect to MQTT broker: {exc}")
                self.enabled = False
                return
            self._client = client

    def stop(self) -> None:
        with self._lock:
            if self._client:
                self._client.loop_stop()
                self._client.disconnect()
                self._client = None

    def publish_event(self, event: PrayerEvent) -> None:
        if not self.enabled:
            return
        payload = {
            "event": event.name,
            "time": event.time.isoformat(),
        }
        topic = self.topic_template.format(event=event.name.lower())
        with self._lock:
            client = self._client
        if client is None:
            return
        try:
            client.publish(topic, json.dumps(payload), qos=1)
        except Exception as exc:  # pragma: no cover - network dependent
            print(f"[IoT] Failed to publish MQTT message: {exc}")

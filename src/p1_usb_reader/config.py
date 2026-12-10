"""Settings, read from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass

TRUE = {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Config:
    serial_device: str
    dsmr_version: str
    replay_file: str | None
    mqtt_host: str
    mqtt_port: int
    mqtt_user: str
    mqtt_password: str
    mqtt_base_topic: str
    ha_discovery: bool
    ha_discovery_prefix: str
    tcp_port: int

    @classmethod
    def from_env(cls, env: dict[str, str] | None = None) -> "Config":
        env = os.environ if env is None else env
        return cls(
            serial_device=env.get("SERIAL_DEVICE", "/dev/ttyUSB0"),
            dsmr_version=env.get("DSMR_VERSION", "5"),
            # shortcut: replay paces one file pass per second and ignores the meter's
            # real timing, upgrade if timing fidelity ever matters
            replay_file=env.get("REPLAY_FILE") or None,
            mqtt_host=env.get("MQTT_HOST", "mosquitto"),
            mqtt_port=int(env.get("MQTT_PORT", "1883")),
            mqtt_user=env.get("MQTT_USER", ""),
            mqtt_password=env.get("MQTT_PASSWORD", ""),
            mqtt_base_topic=env.get("MQTT_BASE_TOPIC", "p1-reader").strip("/"),
            ha_discovery=env.get("MQTT_HA_DISCOVERY", "true").lower() in TRUE,
            ha_discovery_prefix=env.get("MQTT_DISCOVERY_PREFIX", "homeassistant").strip("/"),
            tcp_port=int(env.get("TCP_PORT", "3020")),
        )

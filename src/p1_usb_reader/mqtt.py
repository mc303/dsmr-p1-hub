"""Publishes telegrams to MQTT, with Home Assistant discovery messages."""

from __future__ import annotations

import json
import logging

import paho.mqtt.client as mqtt

from . import sensors
from .config import Config

logger = logging.getLogger(__name__)


def discovery_topic(prefix: str, component: str, node: str, slug: str) -> str:
    return f"{prefix}/{component}/{node}/{slug}/config"


def discovery_payload(entity: sensors.Entity, state_topic: str, node: str) -> str:
    payload = {
        "name": entity.name,
        "state_topic": state_topic,
        "unique_id": f"{node}_{entity.slug}",
        "device": {"identifiers": [node], "name": "P1 Reader"},
    }
    if entity.unit:
        payload["unit_of_measurement"] = entity.unit
    if entity.device_class:
        payload["device_class"] = entity.device_class
    if entity.state_class:
        payload["state_class"] = entity.state_class
    return json.dumps(payload)


class Publisher:
    def __init__(self, config: Config, client=None):
        self._config = config
        self._node = config.mqtt_base_topic.replace("/", "-")
        self._client = client or mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="p1-usb-reader")
        if config.mqtt_user and client is None:
            self._client.username_pw_set(config.mqtt_user, config.mqtt_password)
        self._client.on_connect = self.on_connect
        self._client.on_connect_fail = self.on_connect_fail
        self._client.reconnect_delay_set(1, 60)
        self._announced: set[str] = set()

    def start(self) -> None:
        """Connect in the background; paho keeps retrying while the broker is unreachable."""
        self._client.connect_async(self._config.mqtt_host, self._config.mqtt_port, 60)
        self._client.loop_start()

    def publish_telegram(self, raw: str, telegram: object) -> None:
        client = self._client
        client.publish(f"{self._config.mqtt_base_topic}/telegram", raw, retain=True)
        if self._config.ha_discovery:
            self._announce(sensors.mbus_entities(telegram))
        for slug, state in sensors.states(telegram):
            client.publish(sensors.state_topic(self._config.mqtt_base_topic, slug), state, retain=True)

    def _announce(self, entities) -> None:
        for entity in entities:
            if entity.slug in self._announced:
                continue
            base = self._config.mqtt_base_topic
            topic = discovery_topic(self._config.ha_discovery_prefix, entity.component, self._node, entity.slug)
            self._client.publish(topic, discovery_payload(entity, sensors.state_topic(base, entity.slug), self._node), retain=True)
            self._announced.add(entity.slug)

    def on_connect(self, client, userdata, flags, reason_code, properties) -> None:
        """MQTT callback, also the hook that re-announces entities after a reconnect."""
        logger.info(
            "Connected to MQTT broker %s:%s (%s)",
            self._config.mqtt_host, self._config.mqtt_port, reason_code,
        )
        self._announced.clear()  # a restarted broker may have lost the retained messages
        if self._config.ha_discovery:
            self._announce(sensors.ENTITIES)

    def on_connect_fail(self, client, userdata) -> None:
        """MQTT callback: the broker could not be reached; paho waits and tries again."""
        logger.warning("MQTT broker %s:%s not reached, trying again",
                       self._config.mqtt_host, self._config.mqtt_port)

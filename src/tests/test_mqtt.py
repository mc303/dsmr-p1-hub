import json

from p1_usb_reader import config, mqtt, sensors


class FakeClient:
    """Records what would be sent to the broker."""

    def __init__(self):
        self.published = []

    def publish(self, topic, payload=None, qos=0, retain=False):
        self.published.append((topic, payload, retain))

    def reconnect_delay_set(self, min_delay, max_delay):
        pass

    def username_pw_set(self, username, password=None):
        raise AssertionError("credentials must not be handed to an injected client")


def make_publisher(**overrides):
    values = dict(
        serial_device="/dev/ttyUSB0", dsmr_version="5", replay_file=None,
        mqtt_host="mosquitto", mqtt_port=1883, mqtt_user="user", mqtt_password="secret",
        mqtt_base_topic="p1-reader", ha_discovery=True, ha_discovery_prefix="homeassistant",
        tcp_port=3020,
    )
    values.update(overrides)
    client = FakeClient()
    return client, mqtt.Publisher(config.Config(**values), client)


def discovery_messages(client):
    return [topic for topic, _, _ in client.published if topic.startswith("homeassistant/")]


def test_discovery_payload_for_a_measurement():
    entity = next(e for e in sensors.ENTITIES if e.slug == "power_delivered")
    payload = json.loads(mqtt.discovery_payload(entity, sensors.state_topic("p1-reader", entity.slug), "p1-reader"))
    assert payload == {
        "name": "Power Consumed",
        "state_topic": "p1-reader/sensor/power_delivered/state",
        "unique_id": "p1-reader_power_delivered",
        "device": {"identifiers": ["p1-reader"], "name": "P1 Reader"},
        "unit_of_measurement": "kW",
        "device_class": "power",
        "state_class": "measurement",
    }


def test_discovery_payload_for_text_has_no_measurement_fields():
    entity = next(e for e in sensors.ENTITIES if e.slug == "equipment_id")
    payload = json.loads(mqtt.discovery_payload(entity, "p1-reader/sensor/equipment_id/state", "p1-reader"))
    assert payload["name"] == "Equipment ID"
    assert not {"unit_of_measurement", "device_class", "state_class"} & payload.keys()


def test_discovery_topic_follows_the_home_assistant_convention():
    assert (mqtt.discovery_topic("homeassistant", "sensor", "p1-reader", "power_delivered")
            == "homeassistant/sensor/p1-reader/power_delivered/config")


def test_text_values_are_plain_sensors_with_string_states():
    """Seen on Home Assistant 2026.12.2: its "text" type must be writable and it ignores "text_sensor"."""
    client, publisher = make_publisher()
    publisher.on_connect(None, None, None, 0, None)
    assert not any("/text" in topic for topic in discovery_messages(client))
    for slug in ("dsmr_version", "electricity_tariff", "equipment_id"):
        [payload] = [json.loads(p) for t, p, _ in client.published
                     if t == f"homeassistant/sensor/p1-reader/{slug}/config"]
        assert set(payload) == {"name", "state_topic", "unique_id", "device"}


def test_connected_announces_every_entity_once():
    client, publisher = make_publisher()
    publisher.on_connect(None, None, None, 0, None)
    assert sorted(set(discovery_messages(client))) == sorted(discovery_messages(client))
    assert len(discovery_messages(client)) == len(sensors.ENTITIES)


def test_telegram_publishes_states_raw_copy_and_new_mbus_entities(telegram):
    client, publisher = make_publisher()
    publisher.on_connect(None, None, None, 0, None)
    client.published.clear()
    raw = "/ISk5\\2MT382-1000\r\n\r\n!0000\r\n"

    publisher.publish_telegram(raw, telegram)
    publisher.publish_telegram(raw, telegram)

    # The gas meter is announced the first time it shows up, and not again.
    assert sorted(discovery_messages(client)) == [
        "homeassistant/sensor/p1-reader/mbus1_gas/config",
        "homeassistant/sensor/p1-reader/mbus1_gas_timestamp/config",
    ]
    states = {topic: payload for topic, payload, _ in client.published if topic.startswith("p1-reader/sensor/")}
    assert states["p1-reader/sensor/power_delivered/state"] == "1.193"
    assert states["p1-reader/sensor/mbus1_gas/state"] == "12785.123"
    assert ("p1-reader/telegram", raw, True) in client.published


def test_reconnect_announces_everything_again(telegram):
    client, publisher = make_publisher()
    for _ in range(2):
        publisher.on_connect(None, None, None, 0, None)
        publisher.publish_telegram("raw", telegram)
    assert len(discovery_messages(client)) == 2 * (len(sensors.ENTITIES) + 2)


def test_discovery_can_be_switched_off(telegram):
    client, publisher = make_publisher(ha_discovery=False)
    publisher.on_connect(None, None, None, 0, None)
    publisher.publish_telegram("raw", telegram)
    assert discovery_messages(client) == []
    assert ("p1-reader/telegram", "raw", True) in client.published


def test_config_comes_from_the_environment():
    defaults = config.Config.from_env({})
    assert (defaults.dsmr_version, defaults.mqtt_host, defaults.mqtt_base_topic, defaults.tcp_port) == (
        "5", "mosquitto", "p1-reader", 3020,
    )
    assert (defaults.ha_discovery, defaults.replay_file, defaults.mqtt_user) == (True, None, "")
    custom = config.Config.from_env({
        "MQTT_BASE_TOPIC": "/smartmeter/", "MQTT_HA_DISCOVERY": "false",
        "REPLAY_FILE": "", "MQTT_PORT": "8883",
    })
    assert (custom.mqtt_base_topic, custom.ha_discovery, custom.replay_file, custom.mqtt_port) == (
        "smartmeter", False, None, 8883,
    )

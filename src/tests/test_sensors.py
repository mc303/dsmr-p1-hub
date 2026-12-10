from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace

from p1_usb_reader import sensors


def test_states_for_the_example_in_the_standard(telegram, utc_plus_one):
    states = dict(sensors.states(telegram))
    assert states["energy_delivered_tariff1"] == "123456.789"
    assert states["power_delivered"] == "1.193"
    assert states["power_returned"] == "0.000"
    assert states["voltage_l1"] == "220.1"
    assert states["current_l2"] == "2"
    assert states["electricity_tariff"] == "0002"
    assert states["equipment_id"] == "4B384547303034303436333935353037"
    assert states["dsmr_version"] == "50"
    assert states["message_timestamp"] == "2010-12-09T11:30:20+01:00"
    assert states["mbus1_gas"] == "12785.123"
    assert states["mbus1_gas_timestamp"] == "2010-12-09T11:25:00+01:00"


def test_values_absent_from_the_telegram_are_not_published():
    class Empty:
        pass

    assert sensors.states(Empty()) == []
    assert sensors.mbus_entities(Empty()) == []


def test_gas_meter_entities(telegram):
    reading, stamp = sensors.mbus_entities(telegram)
    assert (reading.component, reading.slug, reading.name) == ("sensor", "mbus1_gas", "Gas Reading")
    assert (reading.unit, reading.device_class, reading.state_class) == ("m3", "gas", "total_increasing")
    assert (stamp.slug, stamp.device_class) == ("mbus1_gas_timestamp", "timestamp")


def test_unknown_mbus_type_keeps_its_code():
    device = SimpleNamespace(
        channel_id=2,
        MBUS_DEVICE_TYPE=SimpleNamespace(value="009"),
        MBUS_METER_READING=SimpleNamespace(
            value=Decimal("1.5"), unit="GJ", datetime=datetime(2026, 12, 10, tzinfo=timezone.utc)
        ),
    )
    reading, stamp = sensors.mbus_entities(SimpleNamespace(MBUS_DEVICES=[device]))
    assert (reading.slug, reading.name, reading.unit, reading.device_class) == (
        "mbus2_type9", "M-Bus 2 Reading", "GJ", None,
    )


def test_every_static_entity_is_complete():
    slugs = [entity.slug for entity in sensors.ENTITIES]
    assert len(set(slugs)) == len(slugs)
    for entity in sensors.ENTITIES:
        assert entity.component in ("sensor", "text_sensor")
        assert entity.attr and entity.name
        if entity.device_class in ("energy", "power", "voltage", "current"):
            assert entity.unit and entity.state_class
    assert sensors.state_topic("p1-reader", "power_delivered") == "p1-reader/sensor/power_delivered/state"

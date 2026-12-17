"""Mapping from parsed telegram attributes to MQTT topics and Home Assistant entities."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import NamedTuple


class Entity(NamedTuple):
    """One published value: an MQTT state topic and, optionally, a Home Assistant entity."""

    component: str  # Home Assistant discovery component
    slug: str  # last path element of the state topic, and the entity's object id
    name: str
    unit: str | None
    device_class: str | None
    state_class: str | None
    attr: str | None  # telegram attribute, None for M-Bus devices


def state_topic(base_topic: str, slug: str) -> str:
    return f"{base_topic}/sensor/{slug}/state"


# (telegram attribute, slug, name, unit, Home Assistant device class)
MEASUREMENTS = (
    ("ELECTRICITY_USED_TARIFF_1", "energy_delivered_tariff1", "Energy Consumed Tariff 1", "kWh", "energy"),
    ("ELECTRICITY_USED_TARIFF_2", "energy_delivered_tariff2", "Energy Consumed Tariff 2", "kWh", "energy"),
    ("ELECTRICITY_DELIVERED_TARIFF_1", "energy_returned_tariff1", "Energy Produced Tariff 1", "kWh", "energy"),
    ("ELECTRICITY_DELIVERED_TARIFF_2", "energy_returned_tariff2", "Energy Produced Tariff 2", "kWh", "energy"),
    ("CURRENT_ELECTRICITY_USAGE", "power_delivered", "Power Consumed", "kW", "power"),
    ("CURRENT_ELECTRICITY_DELIVERY", "power_returned", "Power Produced", "kW", "power"),
    ("INSTANTANEOUS_VOLTAGE_L1", "voltage_l1", "Voltage L1", "V", "voltage"),
    ("INSTANTANEOUS_VOLTAGE_L2", "voltage_l2", "Voltage L2", "V", "voltage"),
    ("INSTANTANEOUS_VOLTAGE_L3", "voltage_l3", "Voltage L3", "V", "voltage"),
    ("INSTANTANEOUS_CURRENT_L1", "current_l1", "Current L1", "A", "current"),
    ("INSTANTANEOUS_CURRENT_L2", "current_l2", "Current L2", "A", "current"),
    ("INSTANTANEOUS_CURRENT_L3", "current_l3", "Current L3", "A", "current"),
)

# (telegram attribute, slug, name): values published as text
TEXTS = (
    ("EQUIPMENT_IDENTIFIER", "equipment_id", "Equipment ID"),
    ("ELECTRICITY_ACTIVE_TARIFF", "electricity_tariff", "Electricity Tariff"),
    ("P1_MESSAGE_HEADER", "dsmr_version", "DSMR Version"),  # line 1-3:0.2.8, e.g. 50 for DSMR 5.0
)

TIMESTAMP = Entity(
    "sensor", "message_timestamp", "Telegram Timestamp", None, "timestamp", None,
    "P1_MESSAGE_TIMESTAMP",
)

ENTITIES = tuple(
    [Entity("sensor", slug, name, unit, device_class,
            "total_increasing" if device_class == "energy" else "measurement", attr)
     for attr, slug, name, unit, device_class in MEASUREMENTS]
    + [TIMESTAMP]
    # Text values as plain sensors: Home Assistant's "text" type must be writable and it ignores "text_sensor".
    + [Entity("sensor", slug, name, None, None, None, attr) for attr, slug, name in TEXTS]
)

# Units as the meter sends them, in the spelling Home Assistant requires for the device class
MBUS_UNITS = {"m3": "m³"}

# M-Bus device type code -> (slug part, Home Assistant device class)
MBUS_TYPES = {
    "2": ("electricity", "energy"),
    "3": ("gas", "gas"),
    "4": ("heat", None),
    "5": ("cool", None),
    "7": ("water", "water"),
}


def text(value: object) -> str:
    """State payload: plain decimals, local-time ISO timestamps, anything else as is."""
    if isinstance(value, Decimal):
        return format(value, "f")
    if isinstance(value, datetime):
        return value.astimezone().isoformat()
    return str(value)


def mbus_kind(device: object) -> tuple[str, str | None]:
    """(slug part, Home Assistant device class) of an M-Bus device, from its device type."""
    code = str(device.MBUS_DEVICE_TYPE.value).lstrip("0") or "0"
    return MBUS_TYPES.get(code, (f"type{code}", None))


def mbus_slug(device: object) -> str:
    return f"mbus{device.channel_id}_{mbus_kind(device)[0]}"


def mbus_entities(telegram: object) -> list[Entity]:
    """Reading and capture time of every M-Bus device in the telegram (gas, water, heat)."""
    entities = []
    for device in getattr(telegram, "MBUS_DEVICES", ()):
        slug = mbus_slug(device)
        kind, device_class = mbus_kind(device)
        name = f"{kind.capitalize()} Reading" if kind in ("electricity", "gas", "heat", "cool", "water") \
            else f"M-Bus {device.channel_id} Reading"
        reading = device.MBUS_METER_READING
        unit = MBUS_UNITS.get(reading.unit, reading.unit)
        entities.append(Entity("sensor", slug, name, unit, device_class, "total_increasing", None))
        entities.append(Entity("sensor", f"{slug}_timestamp", f"{name} Timestamp", None, "timestamp", None, None))
    return entities


def states(telegram: object) -> list[tuple[str, str]]:
    """(slug, state) for every value the telegram carries."""
    found = []
    for entity in ENTITIES:
        value = getattr(getattr(telegram, entity.attr, None), "value", None)
        if value is not None:
            found.append((entity.slug, text(value)))
    for device in getattr(telegram, "MBUS_DEVICES", ()):
        reading = device.MBUS_METER_READING
        slug = mbus_slug(device)
        found.append((slug, text(reading.value)))
        found.append((f"{slug}_timestamp", text(reading.datetime)))
    return found

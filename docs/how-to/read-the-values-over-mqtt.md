# Read the values over MQTT

Once a second, the container publishes every value of the meter's telegram to a topic
of its own, and the whole telegram to one more topic. Each message stays with the
broker, so a subscriber that connects later still gets the last value of every topic.

## What you need

- An MQTT client, for example `mosquitto_sub`.
- The login of an account on your broker. The one the container uses works.

## Read the values

The example uses `192.168.1.10` for the broker and asks for the password, so that it
stays out of your shell history:

```bash
read -rs -p "Broker password: " PASSWORD; echo
mosquitto_sub -h 192.168.1.10 -u p1-reader -P "$PASSWORD" -t 'p1-reader/#' -v -W 5
```

Each line is a topic and its value. `Timed out` at the end is how the command stops
after five seconds. Does your broker run in a container named `mosquitto`? Then you
can ask it from the host, without a password:

```bash
docker exec mosquitto mosquitto_sub -t 'p1-reader/#' -v -W 5
```

The start of the topics is `MQTT_BASE_TOPIC`, `p1-reader` unless you changed it.

## The topics

| Topic | Content |
|---|---|
| `p1-reader/sensor/<slug>/state` | One value, as plain text |
| `p1-reader/telegram` | The latest telegram, as the meter sent it |

A value is a number like `1.193`, a time like `2026-12-17T14:25:52+01:00`, or text
like `0002`. The times come out in the zone of `TZ`.

## The values

| Slug | Value |
|---|---|
| `energy_delivered_tariff1`, `energy_delivered_tariff2` | Energy you used, per tariff (kWh) |
| `energy_returned_tariff1`, `energy_returned_tariff2` | Energy you produced, per tariff (kWh) |
| `power_delivered` | Power you draw at the moment (kW) |
| `power_returned` | Power you feed back at the moment (kW) |
| `voltage_l1`, `voltage_l2`, `voltage_l3` | Voltage on each phase (V) |
| `current_l1`, `current_l2`, `current_l3` | Current on each phase (A) |
| `message_timestamp` | The time of the telegram |
| `equipment_id` | The serial number of the meter |
| `electricity_tariff` | The tariff in use, `0001` or `0002` |
| `dsmr_version` | The version in the telegram, `50` for DSMR 5 |
| `mbus1_gas`, `mbus1_gas_timestamp` | The gas meter on channel 1: its reading (m³) and the time of that reading |

The last row stands for every extra meter the telegram carries: `gas`, `water`,
`heat`, `cool` or `electricity`, and the digit is its channel. A meter of another
type is called `mbus<channel>_type<number>`.

## What you do not get as a value

A telegram holds more than this table, such as the power per phase, the power
failure counter and voltage sags. Those lines are not published as separate topics.
You find them in the whole telegram, on `p1-reader/telegram` or over the
[TCP socket](read-the-raw-telegrams-over-tcp.md).

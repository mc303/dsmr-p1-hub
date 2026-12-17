# Use the values in Home Assistant

With Home Assistant discovery on, which is the default, Home Assistant creates a
device named "P1 Reader" and fills it with the values of your meter. You configure
nothing in Home Assistant beyond its MQTT connection.

Tested with Home Assistant 2026.12.2.

## What you need

- The MQTT integration of Home Assistant, connected to the same broker as the
  container, with discovery on.
- `MQTT_HA_DISCOVERY` on. [Change the settings](change-the-settings.md) tells how
  to check.
- The container started. It announces the values when it connects to the broker, and
  again after each reconnect. A gas, water or heat meter is announced when it first
  shows up in a telegram.

## What you get

Sixteen entities, plus two for each gas, water or heat meter the telegram carries:

- four energy counters in kWh and two power readings in kW, which fit the Energy
  dashboard;
- three voltages and three currents;
- the time of the telegram;
- three text values: the serial number of the meter, the tariff in use and the DSMR
  version. They are ordinary sensors whose state is text, so the tariff keeps its
  leading zeros;
- for each extra meter, its reading (m³ for gas and water) and the time of that
  reading.

## Use one path, not two

Home Assistant can also read the meter itself, through its DSMR integration and the
[TCP socket](read-the-raw-telegrams-over-tcp.md). Do not use that on top of
discovery: every entity appears twice. If you prefer the DSMR integration, set
`MQTT_HA_DISCOVERY` to `false` before you start the container.

## If a value is missing

The broker keeps every announcement, also one that Home Assistant rejects. A
rejection shows in one place only: the log of Home Assistant, as an error that
mentions `MQTT discovery`. Search that log for those words.

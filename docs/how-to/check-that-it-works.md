# Check that it works

Four checks, in the order that finds the usual causes fastest. Each one names the
page that helps when it fails.

## 1. The log of the container

```bash
docker logs p1-reader
```

After the start you find these three lines, in any order:

| Line | It means |
|---|---|
| `Opened /dev/ttyUSB0` | The cable is open |
| `First valid telegram received (DSMR version 50)` | A telegram arrived and passed its checksum. `50` stands for DSMR 5. |
| `Connected to MQTT broker mosquitto:1883 (Success)` | The broker accepted the login |

After that the log stays quiet, apart from one summary every five minutes:

```
300 valid telegrams published, 0 skipped, 49 TCP connections served
```

The middle number counts telegrams that were skipped, in practice one with a failed
checksum. The last number grows while a program reads over TCP, and stays the same
when none does.

A line is missing, or a number is wrong? [Fix problems](fix-problems.md).

## 2. The values over MQTT

Run the command from [Read the values over MQTT](read-the-values-over-mqtt.md). You
see each topic with a value.

## 3. The raw telegrams over TCP

With the address of the host instead of `192.168.1.10`:

```bash
nc 192.168.1.10 3020
```

Telegram after telegram, one a second. More about this in
[Read the raw telegrams over TCP](read-the-raw-telegrams-over-tcp.md).

## 4. Home Assistant

The device "P1 Reader" is there with its entities, each one once. Is a value missing,
or does every entity appear twice? [Use the values in Home Assistant](use-the-values-in-home-assistant.md).

## 5. DSMR Reader

When DSMR Reader reads from this container, its dashboard shows readings from the
last minute again. [Connect DSMR Reader](connect-dsmr-reader.md) describes the
switch.

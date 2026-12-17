# p1-usb-reader

Reads a Dutch smart meter's P1 port through a USB-serial cable and shares the
telegrams from one Docker container: over MQTT for Home Assistant and any other
app, and over a TCP socket as the raw stream for anything that parses DSMR itself.

```
smart meter P1 ─ USB cable ─ /dev/ttyUSB0 ─ p1-reader ─┬─ MQTT: one topic per value,
                                                       │   one raw telegram topic,
                                                       │   Home Assistant discovery
                                                       └─ TCP 3020: every raw telegram,
                                                           for any number of clients
```

A serial port has one reader. If another program reads the same cable, both get
fragments and both fail their CRC checks. This container is meant to be that one
reader, with everything else downstream of it. [DSMR Reader](#dsmr-reader) and
Home Assistant's own DSMR integration can both read from the TCP socket.

## Topics

| Topic | Payload |
|---|---|
| `<base>/telegram` | The latest raw telegram, as the meter sent it |
| `<base>/sensor/<slug>/state` | One value, see the slugs below |

All messages are retained, so a new subscriber sees the last values at once.
`<base>` is `MQTT_BASE_TOPIC`, `p1-reader` by default.

| Slug | Value |
|---|---|
| `energy_delivered_tariff1`, `energy_delivered_tariff2` | Energy consumed, per tariff (kWh) |
| `energy_returned_tariff1`, `energy_returned_tariff2` | Energy produced, per tariff (kWh) |
| `power_delivered`, `power_returned` | Current power consumed and produced (kW) |
| `voltage_l1` to `voltage_l3` | Voltage per phase (V) |
| `current_l1` to `current_l3` | Current per phase (A) |
| `mbus<N>_<kind>` and `mbus<N>_<kind>_timestamp` | Reading and capture time of M-Bus device on channel N: `gas`, `water`, `heat`, `cool` or `electricity` |
| `message_timestamp` | Timestamp of the telegram |
| `equipment_id`, `electricity_tariff`, `dsmr_version` | Meter serial number, active tariff, DSMR version (for example `50`) |

With discovery on, Home Assistant shows these as 16 entities plus two per M-Bus
device, all on one device named "P1 Reader". The three text values are plain
sensors whose state is the text. Use either discovery or the TCP socket in Home
Assistant, not both, or every entity appears twice.

## Settings

All settings are environment variables.

| Variable | Default | Meaning |
|---|---|---|
| `SERIAL_DEVICE` | `/dev/ttyUSB0` | Serial port inside the container |
| `DSMR_VERSION` | `5` | `2.2`, `4` or `5`: sets baud rate, framing and telegram layout |
| `MQTT_HOST`, `MQTT_PORT` | `mosquitto`, `1883` | Broker |
| `MQTT_USER`, `MQTT_PASSWORD` | empty | Broker login |
| `MQTT_BASE_TOPIC` | `p1-reader` | Prefix of all topics |
| `MQTT_HA_DISCOVERY` | `true` | Publish Home Assistant discovery messages |
| `MQTT_DISCOVERY_PREFIX` | `homeassistant` | Prefix of the discovery topics |
| `TCP_PORT` | `3020` | Raw telegram socket |
| `TZ` | UTC | Time zone for timestamp values |
| `REPLAY_FILE` | unset | Read telegrams from a file instead of the port, for testing |

## Tests

Python on the development machine has no pip, so the tests run in a container:

```bash
docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$PWD/src:/app" -w /app python:3.13-slim \
  sh -c "python -m venv /tmp/venv && /tmp/venv/bin/pip install -q -e '.[dev]' && /tmp/venv/bin/pytest -q -p no:cacheprovider"
```

The parser tests use the example telegram from the P1 standard, section 6.13.
`src/tests/make_fixture.py` builds it and explains why its checksum differs from
the one printed in the standard.

## Try it without a meter

```bash
docker build -t p1-usb-reader:local src/
docker run --rm -p 127.0.0.1:3020:3020 -e REPLAY_FILE=/telegrams.txt \
  -v "$PWD/src/tests/dsmr5_example.txt:/telegrams.txt:ro" p1-usb-reader:local
```

This sends the example telegram once per second to MQTT (which fails harmlessly
until a broker is reachable) and to the TCP socket. Read the socket with
`nc 127.0.0.1 3020` in a second terminal.

## Deploy on the host

The service runs from a stack folder on the host with the same layout as your
other stacks. That folder holds your own stack files (`.compose.env`, `start.sh`,
`stop.sh` and the environment files); they are not part of this repository. The
repository supplies what belongs to the service itself.

1. Copy the compose file and the sources into the stack folder:
   ```bash
   rsync -av --exclude='__pycache__' --exclude='*.egg-info' docker-compose-p1-reader.yaml src \
     you@<host>:compose/p1-reader/
   ```
2. Put the settings in the stack's environment files. `.env.example` lists them.
   The compose file requires `MQTT_USER`, `MQTT_PASSWORD` and `SERIAL_DEVICE`;
   the rest has a default.
3. Build, then start. The first build takes about a minute and a half on the host:
   ```bash
   cd ~/compose/p1-reader
   docker compose --env-file ./.env --env-file ./.env.sec -p p1-reader -f docker-compose-p1-reader.yaml build
   ./start.sh
   ```
   Starting also opens the serial port. If something else still reads the cable,
   build first and start only when you switch.
4. Check the log, then verify as described below:
   ```bash
   docker logs p1-reader
   ```

`./stop.sh` stops and removes the container. After a code change, copy again and
build: `start.sh` on the host does not build by itself.

GitHub Actions builds the same image for amd64 and arm64 and publishes it privately to
`ghcr.io/mc303/dsmr-p1-hub`: tag `main` for every push to `main`, and `1.2.3`, `1.2` and `latest` for
a version tag `v1.2.3`. The steps above build on the host itself, so they do not pull from there.

## DSMR Reader

DSMR Reader can take its telegrams from this container over TCP instead of
reading the cable itself. Its datalogger takes the input method from its own
database, not from environment variables, so the switch is made in two places:

1. In its web UI, under Configuration: set the input method to
   "Network socket (IPv4)", the address to `p1-reader` and the port to `3020`.
2. In its compose file, service `dsmr`: take out the cable, so that a reset of the
   setting cannot put two readers on one port:
   ```yaml
   # devices:
   #   - /dev/serial/by-id/usb-FTDI_FT232R_USB_UART_XXXXXXXX-if00-port0:/dev/ttyUSB0
   ```

Both containers must share a Docker network, `smarthome` in the compose file
above, so that `p1-reader` resolves. The datalogger reads the setting only when it
starts, so switch over in this order to keep the gap to a minute or two: save the
setting, stop DSMR Reader, start p1-reader, wait for its first valid telegram in
the log, then start DSMR Reader.

DSMR Reader opens a new TCP connection for every reading, so p1-reader logs
connections at debug level and counts the connections it served in the summary
line it writes every five minutes.

To roll back, restore the previous compose file, set the input method back to
"Serial port", stop p1-reader and start DSMR Reader.

## Verify

```bash
docker logs p1-reader                                   # "First valid telegram received"
docker exec mosquitto mosquitto_sub -u p1-reader \
  -P "$(sed -n 's/^MQTT_PASSWORD=//p' ~/compose/p1-reader/.env.sec)" \
  -t 'p1-reader/#' -v -W 5 </dev/null                   # values for 5 seconds
nc <host> 3020                                        # raw telegrams, one per second
```

The broker refuses anonymous connections, so the subscribe command logs in with the
account from the stack's environment files (`.env.sec` above). `not authorised` means
that login does not match the broker, and `Timed out` after five seconds is normal:
the command stops itself.

In Home Assistant, the device "P1 Reader" appears with its entities, 18 for a
meter with one M-Bus device.

## Troubleshooting

- **`Serial port ... failed` in the log**: the cable is missing or mapped under
  another path. Check `ls -l /dev/serial/by-id/` on the host. On Ubuntu, `brltty`
  can claim USB-serial chips, so that no device appears at all.
- **Many `Skipping telegram (InvalidChecksumError ...)` lines**: something else
  is reading the same serial port, or the `DSMR_VERSION` does not match the meter.
- **No MQTT connection**: the log shows the broker's reason code; `5` means the
  login was rejected.
- **A value is missing in Home Assistant**: the broker keeps every discovery
  message, also a rejected one. Look for an error with `MQTT discovery` in the
  Home Assistant log.

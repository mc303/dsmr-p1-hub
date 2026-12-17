# Change the settings

Every setting is an environment variable that the container reads when it starts.
You change one by editing the stack's environment files and starting the container
again.

## Where the values come from

The compose file passes each setting to the container by name, in a `${...}` place
that Compose fills in. Compose looks for the values in this order, and the first
place that has the name wins:

1. The shell you run `start.sh` from.
2. The files named `--env-file` on the command line, in order. With `.env` and then
   `.env.sec`, a setting that is in both gets its value from `.env.sec`.
3. A file named `.env` in the folder, only when no `--env-file` is given.

Compose does not read `.compose.env`. It is there for `start.sh` and `stop.sh`.

Only the settings in the `environment:` list of the compose file reach the container.
`PUID`, `PGID` and whatever else the environment files hold stay outside.

To see the values Compose uses, run this in the stack folder. Compose lists every
variable it may use, so the filter keeps the settings of the container. The password
is among them:

```bash
docker compose --env-file ./.env --env-file ./.env.sec -f docker-compose-p1-reader.yaml config --environment | grep -E '^(MQTT|SERIAL|DSMR|TCP|TZ)'
```

## The settings

The compose file refuses to start without `MQTT_USER`, `MQTT_PASSWORD` and
`SERIAL_DEVICE`. The rest has a default.

| Setting | Default | Meaning |
|---|---|---|
| `SERIAL_DEVICE` | `/dev/ttyUSB0` | The serial port inside the container |
| `DSMR_VERSION` | `5` | `2.2`, `4` or `5`: sets the port speed and the telegram layout |
| `MQTT_HOST`, `MQTT_PORT` | `mosquitto`, `1883` | The broker |
| `MQTT_USER`, `MQTT_PASSWORD` | empty | The login for the broker |
| `MQTT_BASE_TOPIC` | `p1-reader` | The start of every topic the container publishes to |
| `MQTT_HA_DISCOVERY` | `true` | Announce the values to Home Assistant |
| `MQTT_DISCOVERY_PREFIX` | `homeassistant` | The start of the announcement topics |
| `TCP_PORT` | `3020` | The port for the raw telegrams |
| `TZ` | UTC | The time zone of the timestamps |
| `REPLAY_FILE` | unset | Read telegrams from a file instead of the cable |

### The cable

Give `SERIAL_DEVICE` the stable path of the cable on the host. The list shows it; a
path under `/dev/serial/by-id/` survives a reboot, a name like `/dev/ttyUSB1` does
not:

```bash
ls -l /dev/serial/by-id/
```

The compose file maps that path to `/dev/ttyUSB0` inside the container.

### The DSMR version

Every telegram names its version on the line `1-3:0.2.8`. `50` means DSMR 5, `42`
means DSMR 4.2, for which you set `4`. With any other value the container exits at
once and prints `DSMR_VERSION '...' is unknown, use one of ['2.2', '4', '5']`.

### Timestamps

The timestamps in the values come out in the zone of `TZ`. The container itself
defaults to UTC; the compose file asks for `Europe/Amsterdam` unless the environment
files set `TZ`.

### Home Assistant discovery

`MQTT_HA_DISCOVERY` is on when its value is `1`, `true`, `yes` or `on`, and off for
anything else. [Use the values in Home Assistant](use-the-values-in-home-assistant.md)
explains when to turn it off.

### Replay

`REPLAY_FILE` is for trying the container without a meter. The compose file does not
pass it; [Try it without a meter](try-it-without-a-meter.md) does.

## Change a setting

1. Edit the value in the stack's environment files. The password belongs in
   `.env.sec`.
2. Start the container again, because it reads its settings only at start:

   ```bash
   cd ~/compose/p1-reader && ./start.sh
   ```

## If the change has no effect

- The container was not started again. Settings apply at start only.
- The name is in two places and the wrong one wins. A value in your shell beats both
  environment files, and `.env.sec` beats `.env`. `config --environment` above shows
  which value Compose picked.
- **`required variable MQTT_USER is missing a value: set MQTT_USER in .env`**: the
  setting is in none of the environment files.

# Fix problems

Find what you see in the first column. Compose prints some of these messages when you
start, the container writes the others to its log, which `docker logs p1-reader`
shows.

## It does not start

| What you see | Cause | What to do |
|---|---|---|
| `required variable MQTT_USER is missing a value: set MQTT_USER in .env` | The setting is in none of the environment files | Add it. The message names whichever of the three required settings is missing. |
| `network smarthome declared as external, but could not be found` | The host has no network of that name | Create it, or change the network in the compose file to the one your broker is on. |
| `failed to authorize: failed to fetch anonymous token`, ending in `401` | The host is not logged in to the registry | Log in with `docker login ghcr.io -u mc303` and the token as password. |
| `error gathering device information while adding custom device "/dev/..."` | The path in `SERIAL_DEVICE` does not exist on the host | Find the cable with `ls -l /dev/serial/by-id/`. |
| `DSMR_VERSION '...' is unknown, use one of ['2.2', '4', '5']` | `DSMR_VERSION` has another value | Set it to the version the meter prints on the line `1-3:0.2.8`: `50` is `5`, `42` is `4`. See [Change the settings](change-the-settings.md). |

## It runs, but something is wrong

| What you see | Cause | What to do |
|---|---|---|
| `Serial port ... failed ([Errno 2] No such file or directory: '...'), retrying in 5 s`, every five seconds | The container cannot open the cable | Check the path with `ls -l /dev/serial/by-id/` on the host. On Ubuntu, the `brltty` service takes some USB-serial chips, so that no device appears at all. |
| The log stops after `Opened /dev/ttyUSB0` | The port is open, but the meter sends nothing | Check that the cable sits in the P1 port and asks for data. A ready-made P1 cable does that itself; a plain USB-serial adapter needs +5 V on the Data Request pin, pin 2 of the P1 socket. |
| `Skipping telegram (InvalidChecksumError ...)`, line after line | Two readers on one cable, or a `DSMR_VERSION` that does not match the meter | Stop the other reader, or set the right version. |
| `Connected to MQTT broker ... (Not authorized)`, again and again | The broker refuses the login | Check `MQTT_USER` and `MQTT_PASSWORD`. Despite the word "Connected", the line means that the broker answered and said no. |
| No line with `Connected to MQTT broker` at all, and no values over MQTT | The broker is unreachable | Check `MQTT_HOST` and `MQTT_PORT`. The container logs nothing while it keeps trying. |
| Values over MQTT, but nothing in Home Assistant | Discovery is off, Home Assistant listens to another broker, or it rejected an announcement | Check `MQTT_HA_DISCOVERY` and search the log of Home Assistant for `MQTT discovery`. See [Use the values in Home Assistant](use-the-values-in-home-assistant.md). |
| Home Assistant shows every entity twice | Discovery and the DSMR integration of Home Assistant both read the meter | Use one of the two: [Use the values in Home Assistant](use-the-values-in-home-assistant.md). |
| `Dropping TCP client ...: more than 64 KB unsent` | A client stopped reading | Nothing to do. The client can connect again. |
| Stopping or restarting takes about ten seconds | The container ignores the stop signal of Docker | Nothing to do. Docker ends it with a kill after its grace period, and nothing is lost. |

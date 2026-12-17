# dsmr-p1-hub

Reads a Dutch smart meter's P1 port through a USB-serial cable and shares what it
reads, from one Docker container: every value over MQTT, for Home Assistant and any
other app, and every raw telegram over a TCP socket, for programs that parse DSMR
themselves.

```
smart meter P1 ─ USB cable ─ /dev/ttyUSB0 ─ p1-reader ─┬─ MQTT: one topic per value,
                                                       │   one raw telegram topic,
                                                       │   Home Assistant discovery
                                                       └─ TCP 3020: every raw telegram,
                                                           for any number of clients
```

## Before you start

- **One reader per cable.** A serial port that two programs read at once gives both
  of them broken telegrams. Stop whatever reads the cable today before you start
  this container.
- **The image is private.** Pulling it takes a GitHub token with `read:packages`.
- **The compose file expects your usual stack.** It joins a Docker network named
  `smarthome`, reaches the broker as `mosquitto`, and takes its settings from
  your stack's environment files. On a host without those, change the compose file.
- **The TCP port has no login.** Anyone who can reach the host can read the raw
  telegrams there.

The image is `ghcr.io/mc303/dsmr-p1-hub` and runs on amd64 and arm64.

## Install

On the host, in the stack folder:

```bash
docker login ghcr.io -u mc303             # once per host, with the token as password
cd ~/compose/p1-reader && ./start.sh
docker logs p1-reader                     # look for "First valid telegram received"
```

The folder holds `docker-compose-p1-reader.yaml` from this repository, next to your
own stack files. [Install on a host](docs/how-to/install-on-a-host.md) has every
step and [Change the settings](docs/how-to/change-the-settings.md) the settings.

No meter at hand? [Try it without a meter](docs/how-to/try-it-without-a-meter.md)
runs the container on an example telegram.

## What you get

- **MQTT:** one topic per value, each kept by the broker, and the whole telegram on
  one topic. [Read the values over MQTT](docs/how-to/read-the-values-over-mqtt.md)
- **Home Assistant:** a device named "P1 Reader" with sixteen entities, plus two for
  each gas, water or heat meter the telegram carries.
  [Use the values in Home Assistant](docs/how-to/use-the-values-in-home-assistant.md)
- **TCP:** the raw telegrams, for DSMR Reader, Home Assistant's DSMR integration or
  your own scripts. [Read the raw telegrams over TCP](docs/how-to/read-the-raw-telegrams-over-tcp.md)

## All how-tos

- [Install on a host](docs/how-to/install-on-a-host.md)
- [Change the settings](docs/how-to/change-the-settings.md)
- [Check that it works](docs/how-to/check-that-it-works.md)
- [Try it without a meter](docs/how-to/try-it-without-a-meter.md)
- [Read the values over MQTT](docs/how-to/read-the-values-over-mqtt.md)
- [Use the values in Home Assistant](docs/how-to/use-the-values-in-home-assistant.md)
- [Read the raw telegrams over TCP](docs/how-to/read-the-raw-telegrams-over-tcp.md)
- [Connect DSMR Reader](docs/how-to/connect-dsmr-reader.md)
- [Fix problems](docs/how-to/fix-problems.md)
- [Build from the source and run the tests](docs/how-to/build-from-the-source.md)

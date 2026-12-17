# Try it without a meter

You run the container on the example telegram from the DSMR standard, on your own
machine, and read what it produces.

## What you need

- Docker.
- A checkout of this repository. You build the image from the source.

**Use a broker of your own for this, not the one Home Assistant listens to.** The
example values and the Home Assistant announcements would otherwise land on it, and
Home Assistant would show them as a real meter.

## Run it

From the root of the checkout:

```bash
docker network create p1-demo
docker run -d --name mosquitto --network p1-demo eclipse-mosquitto:2
docker build -t p1-usb-reader:local src/
docker run -d --name p1-reader --network p1-demo -p 127.0.0.1:3020:3020 \
  -e REPLAY_FILE=/telegrams.txt \
  -v "$PWD/src/tests/dsmr5_example.txt:/telegrams.txt:ro" p1-usb-reader:local
```

The broker container is named `mosquitto`, so the container finds it with its default
setting.

## Look at the output

```bash
docker logs p1-reader
docker exec mosquitto mosquitto_sub -t 'p1-reader/#' -v -W 5
nc 127.0.0.1 3020
```

- **The log** shows three lines: the start, `Connected to MQTT broker` and
  `First valid telegram received`.
- **`mosquitto_sub`** shows each topic with its value, for example
  `p1-reader/sensor/power_delivered/state 1.193`. `Timed out` is how it stops after
  five seconds.
- **`nc`** shows the telegram line by line. Stop it with Ctrl+C.

## Clean up

```bash
docker rm -f p1-reader mosquitto
docker network rm p1-demo
```

The `-f` skips the ten seconds a normal stop takes.

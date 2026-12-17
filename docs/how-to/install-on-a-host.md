# Install on a host

You install the container from a stack folder, the way your other services run. After
the last step it reads the meter, publishes over MQTT and serves the raw telegrams
over TCP.

The steps use `~/compose/p1-reader` on the host and `192.168.1.10` as its address.
Replace the address with yours.

## What you need

- **A stack folder** with your `.compose.env`, `start.sh`, `stop.sh` and environment
  files. For this service they have to do two things. `.compose.env` names the
  compose file:

  ```
  DOCKERCOMPOSE_NAME="p1-reader"
  DOCKERCOMPOSE_FILE="docker-compose-p1-reader.yaml"
  ```

  and `start.sh` hands both environment files to Compose:

  ```bash
  docker compose --env-file ./.env --env-file ./.env.sec -p $DOCKERCOMPOSE_NAME -f $DOCKERCOMPOSE_FILE up -d --force-recreate --remove-orphans
  ```

- **A GitHub token with `read:packages`**, because the image is private.
- **A Docker network named `smarthome`**, with your MQTT broker reachable on it
  as `mosquitto`. Is yours named differently? Change the network and `MQTT_HOST` in
  the compose file first.
- **Nothing else reading the cable.** Two readers on one port break both.

## Install

1. Log in to the registry on the host, with the GitHub account that can read the
   image. The password is the token:

   ```bash
   docker login ghcr.io -u mc303
   ```

2. Put the compose file in the stack folder, from a checkout of this repository:

   ```bash
   rsync -av docker-compose-p1-reader.yaml you@192.168.1.10:compose/p1-reader/
   ```

3. Put the settings in the stack's environment files. Three are required:
   `MQTT_USER`, `MQTT_PASSWORD` and `SERIAL_DEVICE`.
   [Change the settings](change-the-settings.md) lists the rest and their defaults.

4. Start the container. This opens the serial port, so stop any other reader of the
   cable first:

   ```bash
   cd ~/compose/p1-reader && ./start.sh
   ```

5. [Check that it works](check-that-it-works.md).

## Update to a newer image

The compose file uses the tag `main`, which moves with every change on the branch.
Your `start.sh` does not pull, so pull first:

```bash
cd ~/compose/p1-reader
docker compose --env-file ./.env --env-file ./.env.sec -p p1-reader -f docker-compose-p1-reader.yaml pull
./start.sh
```

## Stop and remove

```bash
cd ~/compose/p1-reader && ./stop.sh
```

This takes about ten seconds: the container does not react to Docker's stop signal,
so Docker ends it with a kill after its grace period. Nothing is lost when that
happens.

## If it does not start

[Fix problems](fix-problems.md) lists the messages Compose gives, with their causes.

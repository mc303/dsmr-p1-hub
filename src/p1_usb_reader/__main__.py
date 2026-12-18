"""Entry point: one serial reader feeding the TCP socket and MQTT."""

from __future__ import annotations

import asyncio
import logging
import signal
import threading

from . import __version__, mqtt, reader, sensors
from .config import Config
from .tcp import RawStream

logger = logging.getLogger("p1_usb_reader")
SUMMARY_EVERY = 300  # valid telegrams between progress log lines


async def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    config = Config.from_env()
    try:
        serial_settings, specification = reader.PROFILES[config.dsmr_version]
    except KeyError:
        raise SystemExit(f"DSMR_VERSION {config.dsmr_version!r} is unknown, use one of {sorted(reader.PROFILES)}")

    source = f"replaying {config.replay_file}" if config.replay_file else f"serial {config.serial_device}"
    logger.info("p1-usb-reader %s: DSMR %s from %s, MQTT %s:%s, TCP port %s",
                __version__, config.dsmr_version, source, config.mqtt_host, config.mqtt_port, config.tcp_port)

    stream = RawStream()
    await stream.start(config.tcp_port)
    publisher = mqtt.Publisher(config)
    publisher.start()

    loop = asyncio.get_running_loop()
    queue: asyncio.Queue = asyncio.Queue()
    # Ctrl+C or docker stop: None on the queue ends the loop below
    for signum in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(signum, queue.put_nowait, None)

    def produce() -> None:
        # Runs in its own thread: serial reading blocks, the event loop must not.
        chunks = (reader.replay_chunks(config.replay_file) if config.replay_file
                  else reader.serial_chunks(config.serial_device, serial_settings))
        for raw, telegram, error in reader.parse_telegrams(chunks, specification):
            try:
                loop.call_soon_threadsafe(queue.put_nowait, (raw, telegram, error))
            except RuntimeError:  # event loop already closed at shutdown
                return

    threading.Thread(target=produce, name="serial-reader", daemon=True).start()

    valid = skipped = 0
    while True:
        item = await queue.get()
        if item is None:
            break
        raw, telegram, error = item
        if error is not None:
            skipped += 1
            logger.warning("Skipping telegram (%s: %s)", type(error).__name__, error)
            continue
        valid += 1
        stream.broadcast(raw.encode("ascii"))
        publisher.publish_telegram(raw, telegram)
        if valid == 1:
            version = getattr(telegram, "P1_MESSAGE_HEADER", None)
            logger.info("First valid telegram received (DSMR version %s)", getattr(version, "value", "?"))
        if valid % SUMMARY_EVERY == 0:
            logger.info("%d valid telegrams published, %d skipped, %d TCP connections served",
                        valid, skipped, stream.connections)

    logger.info("Stopped: %d valid telegrams published, %d skipped, %d TCP connections served",
                valid, skipped, stream.connections)
    await stream.stop()


if __name__ == "__main__":
    asyncio.run(main())

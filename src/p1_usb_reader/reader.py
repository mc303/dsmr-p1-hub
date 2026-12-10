"""Reads DSMR telegrams from the serial port, or from a replay file, and parses them.

Buffering and parsing are dsmr-parser's own. This module only feeds it and keeps the
raw telegram text, which the TCP socket and the raw MQTT topic hand on unchanged.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Iterable, Iterator

import serialx
from dsmr_parser import telegram_specifications
from dsmr_parser.clients import (
    SERIAL_SETTINGS_V2_2,
    SERIAL_SETTINGS_V4,
    SERIAL_SETTINGS_V5,
)
from dsmr_parser.clients.telegram_buffer import TelegramBuffer
from dsmr_parser.exceptions import InvalidChecksumError, ParseError
from dsmr_parser.parsers import TelegramParser

logger = logging.getLogger(__name__)

# DSMR version -> (serial settings, telegram specification)
PROFILES = {
    "2.2": (SERIAL_SETTINGS_V2_2, telegram_specifications.V2_2),
    "4": (SERIAL_SETTINGS_V4, telegram_specifications.V4),
    "5": (SERIAL_SETTINGS_V5, telegram_specifications.V5),
}
RECONNECT_DELAY = 5  # seconds between attempts to reopen the serial port


def serial_chunks(device: str, serial_settings: dict) -> Iterator[str]:
    """Yield text chunks from the serial port, reopening it when the cable drops."""
    while True:
        try:
            with serialx.serial_for_url(device, **serial_settings) as port:
                logger.info("Opened %s", device)
                while True:
                    # Ask only for bytes already received, as dsmr-parser's own reader does.
                    data = port.read(max(1, min(1024, port.num_unread_bytes())))
                    if data:
                        yield data.decode("ascii", errors="replace")
        except (OSError, serialx.SerialException) as error:
            logger.error(
                "Serial port %s failed (%s), retrying in %s s", device, error, RECONNECT_DELAY
            )
            time.sleep(RECONNECT_DELAY)


def replay_chunks(path: str, interval: float = 1.0) -> Iterator[str]:
    """Yield a file's telegrams forever, one pass per interval: a stand-in for the meter."""
    with open(path, encoding="ascii", newline="") as source:  # keep CRLF: telegrams need it
        text = source.read()
    while True:
        yield text
        time.sleep(interval)


def parse_telegrams(
    chunks: Iterable[str], specification: dict
) -> Iterator[tuple[str, object, Exception | None]]:
    """Yield (raw text, parsed telegram, error) for every telegram in the chunk stream.

    A telegram that fails its CRC check or cannot be parsed comes back as
    (raw, None, error) so the caller can count and log it; the stream carries on.
    """
    buffer = TelegramBuffer()
    parser = TelegramParser(specification)
    for chunk in chunks:
        buffer.append(chunk)
        for raw in buffer.get_all():
            try:
                yield raw, parser.parse(raw, throw_ex=True), None
            except InvalidChecksumError as error:
                yield raw, None, error
            except ParseError as error:
                yield raw, None, error

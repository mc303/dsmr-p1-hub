import os
import pathlib
import time

import pytest

import make_fixture
from p1_usb_reader import reader

FIXTURE = pathlib.Path(__file__).with_name("dsmr5_example.txt")


def chunks(text: str, size: int = 7) -> list[str]:
    """The text in small pieces, so telegrams are split at arbitrary points."""
    return [text[i:i + size] for i in range(0, len(text), size)]


@pytest.fixture
def telegram_text() -> str:
    return make_fixture.telegram_text()


@pytest.fixture
def telegram(telegram_text):
    """The example telegram from the standard, parsed with the DSMR 5 profile."""
    [(raw, parsed, error)] = reader.parse_telegrams(chunks(telegram_text), reader.PROFILES["5"][1])
    assert error is None, error
    assert raw == telegram_text
    return parsed


@pytest.fixture
def utc_plus_one():
    """Local time at UTC+1, set without depending on tzdata being installed."""
    previous = os.environ.get("TZ")
    os.environ["TZ"] = "UTC-1"  # POSIX notation: the offset is west-positive
    time.tzset()
    yield
    if previous is None:
        os.environ.pop("TZ", None)
    else:
        os.environ["TZ"] = previous
    time.tzset()

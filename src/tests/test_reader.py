from itertools import islice

import pytest
import serialx

import make_fixture
from conftest import FIXTURE, chunks
from p1_usb_reader import reader


def test_the_fixture_file_matches_the_generator():
    assert FIXTURE.read_bytes() == make_fixture.telegram_text().encode("ascii")


def test_example_telegram_parses_whatever_the_chunking(telegram_text):
    results = list(reader.parse_telegrams(chunks(telegram_text), reader.PROFILES["5"][1]))
    assert len(results) == 1
    raw, telegram, error = results[0]
    assert (raw, telegram is not None, error) == (telegram_text, True, None)


def test_values_match_the_example_in_the_standard(telegram):
    assert str(telegram.ELECTRICITY_USED_TARIFF_1.value) == "123456.789"
    assert str(telegram.ELECTRICITY_DELIVERED_TARIFF_2.value) == "123456.789"
    assert telegram.CURRENT_ELECTRICITY_USAGE.unit == "kW"
    assert str(telegram.CURRENT_ELECTRICITY_USAGE.value) == "1.193"
    assert str(telegram.INSTANTANEOUS_VOLTAGE_L2.value) == "220.2"
    assert str(telegram.INSTANTANEOUS_CURRENT_L3.value) == "3"
    assert telegram.ELECTRICITY_ACTIVE_TARIFF.value == "0002"
    assert telegram.EQUIPMENT_IDENTIFIER.value == "4B384547303034303436333935353037"
    [gas] = telegram.MBUS_DEVICES
    assert str(gas.channel_id) == "1"
    assert str(gas.MBUS_METER_READING.value) == "12785.123"
    assert gas.MBUS_METER_READING.unit == "m3"


def test_telegram_with_bad_crc_is_reported_and_the_stream_carries_on(telegram_text):
    broken = telegram_text.replace("123456.789", "123456.790", 1)
    results = list(reader.parse_telegrams(chunks(broken + telegram_text), reader.PROFILES["5"][1]))
    assert [(telegram is None, error is not None) for _, telegram, error in results] == [
        (True, True),
        (False, False),
    ]
    assert results[1][0] == telegram_text  # the good telegram arrives intact


def test_telegram_that_is_cut_off_is_not_emitted(telegram_text):
    results = list(reader.parse_telegrams(chunks(telegram_text[:-12]), reader.PROFILES["5"][1]))
    assert results == []


def test_replay_repeats_the_file(tmp_path, monkeypatch):
    monkeypatch.setattr(reader.time, "sleep", lambda seconds: None)
    replay = tmp_path / "telegrams.txt"
    replay.write_text("abc\r\n")
    assert list(islice(reader.replay_chunks(str(replay)), 3)) == ["abc\r\n"] * 3


@pytest.mark.parametrize("version, baudrate, bytesize, parity", [
    ("5", 115200, serialx.EIGHTBITS, serialx.PARITY_NONE),
    ("4", 115200, serialx.SEVENBITS, serialx.PARITY_EVEN),
    ("2.2", 9600, serialx.SEVENBITS, serialx.PARITY_EVEN),
])
def test_serial_settings_per_dsmr_version(version, baudrate, bytesize, parity):
    settings, _ = reader.PROFILES[version]
    assert (settings["baudrate"], settings["bytesize"], settings["parity"]) == (baudrate, bytesize, parity)

"""Builds the example telegram from the P1 standard, section 6.13, as a test fixture.

The standard prints this telegram with the checksum EF2F, which does not match the
printed text. The fixture therefore carries the checksum computed over the text, so
that a real CRC check passes.

Regenerate the file from the repository root with:  python3 src/tests/make_fixture.py
"""

from __future__ import annotations

import pathlib

TEXT_MESSAGE = "0-0:96.13.0(" + "303132333435363738393A3B3C3D3E3F" * 6 + ")"

LINES = [
    "/ISk5\\2MT382-1000",
    "",
    "1-3:0.2.8(50)",
    "0-0:1.0.0(101209113020W)",
    "0-0:96.1.1(4B384547303034303436333935353037)",
    "1-0:1.8.1(123456.789*kWh)",
    "1-0:1.8.2(123456.789*kWh)",
    "1-0:2.8.1(123456.789*kWh)",
    "1-0:2.8.2(123456.789*kWh)",
    "0-0:96.14.0(0002)",
    "1-0:1.7.0(01.193*kW)",
    "1-0:2.7.0(00.000*kW)",
    "0-0:96.7.21(00004)",
    "0-0:96.7.9(00002)",
    "1-0:99.97.0(2)(0-0:96.7.19)(101208152415W)(0000000240*s)(101208151004W)(0000000301*s)",
    "1-0:32.32.0(00002)",
    "1-0:52.32.0(00001)",
    "1-0:72.32.0(00000)",
    "1-0:32.36.0(00000)",
    "1-0:52.36.0(00003)",
    "1-0:72.36.0(00000)",
    TEXT_MESSAGE,
    "1-0:32.7.0(220.1*V)",
    "1-0:52.7.0(220.2*V)",
    "1-0:72.7.0(220.3*V)",
    "1-0:31.7.0(001*A)",
    "1-0:51.7.0(002*A)",
    "1-0:71.7.0(003*A)",
    "1-0:21.7.0(01.111*kW)",
    "1-0:41.7.0(02.222*kW)",
    "1-0:61.7.0(03.333*kW)",
    "1-0:22.7.0(04.444*kW)",
    "1-0:42.7.0(05.555*kW)",
    "1-0:62.7.0(06.666*kW)",
    "0-1:24.1.0(003)",
    "0-1:96.1.0(3232323241424344313233343536373839)",
    "0-1:24.2.1(101209112500W)(12785.123*m3)",
]


def crc16(data: bytes) -> int:
    """CRC-16 with polynomial x16+x15+x2+1, least significant bit first, no XOR in or out."""
    crc = 0
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = (crc >> 1) ^ 0xA001 if crc & 1 else crc >> 1
    return crc


def telegram_text() -> str:
    """The telegram as the meter sends it: CRLF line endings, checksum line last."""
    body = "\r\n".join(LINES) + "\r\n!"
    return body + f"{crc16(body.encode('ascii')):04X}\r\n"


if __name__ == "__main__":
    target = pathlib.Path(__file__).with_name("dsmr5_example.txt")
    target.write_bytes(telegram_text().encode("ascii"))
    print("wrote", target)

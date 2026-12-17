import asyncio
import logging
from types import SimpleNamespace

from p1_usb_reader import tcp

PAYLOAD = b"/ISk5\\2MT382-1000\r\n\r\n1-0:1.7.0(01.193*kW)\r\n!0000\r\n"


def test_every_client_receives_the_raw_telegram_and_leaving_clients_are_forgotten(caplog):
    async def run():
        stream = tcp.RawStream()
        await stream.start(0)
        # DSMR Reader reconnects for every reading, so connecting is not worth an info line.
        with caplog.at_level(logging.INFO, logger="p1_usb_reader.tcp"):
            first_reader, first_writer = await asyncio.open_connection("127.0.0.1", stream.port)
            second_reader, second_writer = await asyncio.open_connection("127.0.0.1", stream.port)
            await asyncio.sleep(0.05)
            assert stream.client_count == 2
            assert stream.connections == 2

            stream.broadcast(PAYLOAD)

            assert await asyncio.wait_for(first_reader.readexactly(len(PAYLOAD)), 1) == PAYLOAD
            assert await asyncio.wait_for(second_reader.readexactly(len(PAYLOAD)), 1) == PAYLOAD

            first_writer.close()
            await asyncio.sleep(0.05)
            assert stream.client_count == 1
            assert stream.connections == 2  # a disconnect does not undo a connection
        assert "TCP client" not in caplog.text
        second_writer.close()
        await stream.stop()

    asyncio.run(run())


def test_a_client_that_fell_behind_is_dropped():
    class StalledClient:
        """A client that stopped reading: 17 bytes unsent, more than the stream allows."""

        transport = SimpleNamespace(get_write_buffer_size=lambda: 17)

        def __init__(self):
            self.closed = False

        def is_closing(self):
            return False

        def write(self, data):
            pass

        def get_extra_info(self, name):
            return "slow-client"

        def close(self):
            self.closed = True

    async def run():
        stream = tcp.RawStream(max_pending=16)
        await stream.start(0)
        # A real local client cannot be made to fall behind: the OS buffers whatever
        # it is sent. So the stalled client goes straight into the set.
        slow = StalledClient()
        stream._writers.add(slow)

        stream.broadcast(PAYLOAD)

        assert slow.closed is True
        assert stream.client_count == 0
        await stream.stop()

    asyncio.run(run())

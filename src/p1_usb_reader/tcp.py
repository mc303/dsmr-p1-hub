"""TCP socket that streams every raw telegram to all connected clients."""

from __future__ import annotations

import asyncio
import logging

logger = logging.getLogger(__name__)

MAX_PENDING = 64 * 1024  # unsent bytes after which a client is dropped


class RawStream:
    def __init__(self, max_pending: int = MAX_PENDING):
        self._max_pending = max_pending
        self._writers: set[asyncio.StreamWriter] = set()
        self._server: asyncio.AbstractServer | None = None
        self._connections = 0

    async def start(self, port: int) -> None:
        self._server = await asyncio.start_server(self._on_client, "0.0.0.0", port)

    @property
    def port(self) -> int:
        """The bound port; with port 0 passed to start() this is the one the OS picked."""
        return self._server.sockets[0].getsockname()[1]

    async def stop(self) -> None:
        if self._server:
            self._server.close()
            await self._server.wait_closed()
        for writer in list(self._writers):
            writer.close()

    @property
    def client_count(self) -> int:
        return len(self._writers)

    @property
    def connections(self) -> int:
        """Every client accepted since start."""
        return self._connections

    async def _on_client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        peer = writer.get_extra_info("peername")
        self._writers.add(writer)
        self._connections += 1
        # Debug level: DSMR Reader reconnects for every reading.
        logger.debug("TCP client %s connected (%d total)", peer, len(self._writers))
        try:
            await reader.read()  # returns when the client disconnects
        except (ConnectionError, OSError):
            pass
        finally:
            self._writers.discard(writer)
            writer.close()
            logger.debug("TCP client %s disconnected (%d total)", peer, len(self._writers))

    def broadcast(self, data: bytes) -> None:
        """Send to every client without waiting; drop a client that fell behind."""
        for writer in list(self._writers):
            if writer.is_closing() or writer.transport.get_write_buffer_size() > self._max_pending:
                logger.warning("Dropping TCP client %s: more than %d KB unsent",
                               writer.get_extra_info("peername"), self._max_pending // 1024)
                self._writers.discard(writer)
                writer.close()
            else:
                writer.write(data)

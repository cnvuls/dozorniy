from __future__ import annotations

import asyncio
import logging
from typing import Optional

import websockets

from features.screen.logic import is_interactive_session_active
from connection import discovery
from connection.abstracts import ConnectionBase
from core.events import (
    ConnectedEvent,
    DisconnectedEvent,
    EventBus,
    ReceiveMessage,
    SendMessage,
)


class WebsocketConnection(ConnectionBase):
    def __init__(
        self,
        bus: EventBus,
        port: int,
        ip: str,
        name: str,
        reconnect_delay: float = 3.0,
        room: str = "default",
    ) -> None:
        super().__init__(bus, port, ip, name)
        self.bus = bus
        self.port = port
        self.ip = ip
        self.name = name
        self.reconnect_delay = reconnect_delay
        self.logger = logging.getLogger("client.connection")
        self.socket: Optional[websockets.ClientConnection] = None
        self.room = room
        self.bus.subscribe(SendMessage, self.send_message)

    async def send_message(self, event: SendMessage) -> None:
        if self.socket is None:
            self.logger.warning("Попытка отправить сообщение при отсутствующем сокете.")
            return
        await self.socket.send(event.text)

    async def receive_message(self, data: str) -> None:
        await self.bus.publish(ReceiveMessage(text=data))

    async def _watch_session(self, sock):
        while True:
            await asyncio.sleep(1.5)
            if not is_interactive_session_active():
                await sock.close()
                break

    async def main_loop(self) -> None:
        while True:
            if not is_interactive_session_active():
                await asyncio.sleep(1.5)
                continue
            try:
                if self.ip.strip().lower() in ("", "none", "auto"):
                    data = await asyncio.to_thread(
                        discovery.ClientDiscovery(room=self.room).main
                    )
                    if data is None:
                        await asyncio.sleep(self.reconnect_delay)
                        continue
                    else:
                        ip, port = data
                else:
                    ip, port = (self.ip, self.port)
                async with websockets.connect(f"ws://{ip}:{port}") as sock:
                    watch_task = asyncio.create_task(self._watch_session(sock))
                    self.socket = sock

                    await sock.send(f"{self.name}")
                    self.logger.info("Соединение установлено с %s:%s", ip, port)
                    await self.bus.publish(ConnectedEvent())
                    try:
                        async for raw in sock:
                            await self.receive_message(str(raw))
                    finally:
                        watch_task.cancel()
                        self.socket = None
                        await self.bus.publish(DisconnectedEvent())
            except Exception as exc:
                self.logger.warning("Проблемы с соединением: %s", exc)
                await asyncio.sleep(self.reconnect_delay)

    def _is_socket_ready(self) -> bool:
        if not self.socket:
            return False
        try:
            closed_attr = getattr(self.socket, "closed")
        except AttributeError:
            return True
        if callable(closed_attr):
            try:
                closed_value = closed_attr()
            except TypeError:
                closed_value = False
        else:
            closed_value = closed_attr
        return not bool(closed_value)

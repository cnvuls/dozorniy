from dataclasses import dataclass
import json
import socket


@dataclass
class ConfigDiscovery:
    room: str = "default"


class Discovery:
    def __init__(self, port: int = 8888, room: str = "default"):
        self.config = ConfigDiscovery(room=room)
        self.room = room
        self.port: int = port
        self._running = False

    def stop(self):
        self._running = False

    def senddataclient(self):
        data = {
            "app": "dozorniy",
            "cmd": "discovery",
            "room": self.room,
            "ws_port": self.port,
            "version": "1.0.0",
        }
        return json.dumps(data)

    def main(self):
        self._running = True
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as serversocket:
            serversocket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            serversocket.settimeout(1.0)
            serversocket.bind(("0.0.0.0", 8889))

            while self._running:
                try:
                    message, address = serversocket.recvfrom(1024)
                    data = json.loads(message)
                    if not isinstance(data, dict):
                        continue
                    if (
                        data.get("app") == "dozorniy"
                        and data.get("cmd") == "discovery"
                        and data.get("room") == self.room
                    ):
                        datacl = self.senddataclient().encode("utf-8")
                        serversocket.sendto(datacl, address)
                except (TimeoutError, UnicodeDecodeError, json.JSONDecodeError):
                    continue

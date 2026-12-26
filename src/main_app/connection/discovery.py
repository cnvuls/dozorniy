from dataclasses import dataclass
import json
import socket


@dataclass
class ConfigDiscovery:
    room: str = "default"


class Discovery:
    def __init__(self, port: int = 8888):
        self.config = ConfigDiscovery()
        self.room = self.config.room
        self.port: int = port

    def senddataclient(self):
        data = {
            "app": "dozorniy",
            "cmd": "discovery",
            "room": self.config.room,
            "ws_port": self.port,
        }
        return json.dumps(data)

    def main(self):
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as serversocket:
            serversocket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            serversocket.bind(("0.0.0.0", 8889))
            while True:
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
                except (UnicodeDecodeError, json.JSONDecodeError):
                    continue


if __name__ == "__main__":
    Discovery().main()

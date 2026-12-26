from dataclasses import dataclass
import json
import socket


@dataclass
class DiscoveryConfig:
    room: str = "default"


class ClientDiscovery:
    def __init__(self, port: int = 8888):
        self.config = DiscoveryConfig()
        self.port = port
        self.room = self.config.room

    def sendtoserver(self):
        data = {"app": "dozorniy", "room": self.room, "cmd": "discovery"}
        return json.dumps(data).encode("utf-8")

    def main(self):
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as clientSocket:
            addr = ("255.255.255.255", 8889)
            clientSocket.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            clientSocket.settimeout(1)

            clientSocket.sendto(self.sendtoserver(), addr)
            try:
                data, server = clientSocket.recvfrom(1024)
                data = data.decode()
                data = json.loads(data)
                if (
                    data.get("app") == "dozorniy"
                    and data.get("cmd") == "discovery"
                    and data.get("room") == self.room
                ):
                    print(data["room"], server)
            except (TimeoutError, UnicodeDecodeError, json.JSONDecodeError) as e:
                print(f"Error: {e}")


if __name__ == "__main__":
    ClientDiscovery().main()

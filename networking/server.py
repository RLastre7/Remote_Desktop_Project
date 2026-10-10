import socket
import json
import threading
import networking.packets as packets

HOST = '127.0.0.1' 
TCP_PORT = 7012
UDP_PORT = 7013

class UDPSocket:

    def __init__(self, address:tuple,max_buffer_size:int = 4096):
        self.socket = socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
        self.buffer_size = max_buffer_size
        self.address = address
        self.socket.bind(address)

    def recieve(self) -> tuple[bytes,tuple]:
        return self.socket.recvfrom(self.buffer_size)

    def send(self,data:bytes,dest:tuple):
        self.socket.sendto(data,dest)



class TCPSocket:
        def __init__(self, address:tuple):
            self.socket = socket.socket(socket.AF_INET,socket.SOCK_STREAM)
            self.address = address
            self.socket.bind(address)
            self.socket.listen()
            while True:
                client, addr = self.socket.accept()
                thread = threading.Thread(target=self.handle_client, args=(client, addr))
                thread.start()

        def handle_client(self,client,addr):
            print(client,addr)
            while True:
                try:
                    data:bytes = packets.recieve_packet(client)

                    if not data:
                        break  
                    
                    print(f"[tcp] Received from {addr}: {data.decode()}")
                except (ConnectionResetError, ConnectionError, OSError) as e:
                    print(f"Client {addr} disconnected: {e}")
                    break
            client.close()
            print(f"Connection with {addr} closed.")


def main():
    tcp_address = (HOST, TCP_PORT)
    udp_address = (HOST, UDP_PORT)


    tcp_thread = threading.Thread(target=TCPSocket, args=(tcp_address,), daemon=True)
    tcp_thread.start()
    print(f"[tcp] listening on {tcp_address}")

    udp = UDPSocket(udp_address)
    print(f"[udp] listening on {udp_address}")
    while True:
        data, src = udp.recieve()
        print(f"[udp] Received from {src}: {len(data)}B")
        udp.send(data, src)


if __name__ == "__main__":
    main()

        


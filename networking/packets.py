import json
import struct
import socket


#decode bytes in the format of 4 bytes for size and 
def decode_size(data:bytes):
    return struct.unpack("!I",data)[0]

def recv_all(sock: socket.socket, msg_size:int) -> bytes:
    data = bytearray()
    while len(data) < msg_size:
        packet = sock.recv(msg_size - len(data))
        if not packet:
            raise ConnectionError("Socket connection broken")
        data.extend(packet)
    return bytes(data)

#given a socket recieve a full packet in bytes
def recieve_packet(sock:socket.socket) -> bytes:
    header = recv_all(sock,4)
    size = decode_size(header)
    return recv_all(sock,size)


#packs a json object into bytes prefixed with a 4 bytes size header 
def encode_json(data) -> bytes:
    bytes = data.encode('utf-8')
    size = struct.pack("!I",len(bytes)) 
    return size + bytes
from socket import *
from threading import *

TCP_PORT = 6000
UDP_PORT = 6001
SERVER_HOST = '127.0.0.1'

tcp_socket = socket(AF_INET, SOCK_STREAM)
tcp_socket.connect((SERVER_HOST, TCP_PORT))

udp_socket = socket(AF_INET, SOCK_DGRAM)
game_over_event = Event()

def listen_tcp_messages(tcp_socket):
    while True:
        try:
            msg = tcp_socket.recv(1024).decode()
            if not msg:
                break
            print(f"\n{msg}")
            if "do you want to continue?" in msg.lower():
                decision = input("> ")
                tcp_socket.send(decision.strip().lower().encode())
                continue
            if "GAME RESULTS" in msg or "Winner" in msg or "GAME ENDED EARLY" in msg:
                game_over_event.set()
                break
        except Exception as e:
            print(f"Error in TCP listener: {e}")
            break

def close_all():
    try:
        tcp_socket.close()
        udp_socket.close()
    except Exception as e:
        print(f"Error closing sockets: {e}")

print(tcp_socket.recv(1024).decode())

while True:
    print(tcp_socket.recv(1024).decode())
    username = input("> ")
    tcp_socket.send(username.encode())
    response = tcp_socket.recv(1024).decode()
    print(response)
    if "use another player name" not in response.lower():
        break

handshake_msg = f"{username}:hello"
try:
    udp_socket.sendto(handshake_msg.encode(), (SERVER_HOST, UDP_PORT))

    while True:
        msg = tcp_socket.recv(1024).decode()
        print(msg)
        if 'Game started' in msg:
            break

    tcp_listener = Thread(target=listen_tcp_messages, args=(tcp_socket,), daemon=True)
    tcp_listener.start()

    while not game_over_event.is_set():
        try:
            msg, _ = udp_socket.recvfrom(1024)
            msg_decoded = msg.decode()
            if game_over_event.is_set():
                break
            if "Enter your guess" in msg_decoded:
                print(msg_decoded)
                guess = input("> ")
                udp_socket.sendto(guess.encode(), (SERVER_HOST, UDP_PORT))
                feedback, _ = udp_socket.recvfrom(1024)
                print(f"Feedback: {feedback.decode()}")
        except KeyboardInterrupt:
            break


finally:
    close_all()

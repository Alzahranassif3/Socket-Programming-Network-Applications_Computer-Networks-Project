# ======================== SERVER ========================
import socket
from socket import *
from threading import *
import time
import random

player_names = []
clients_list = []
TCP_PORT = 6000
UDP_PORT = 6001
min_players = 2
max_players = 4
game_start_time = None

to_enter_your_guess = 10  # seconds per guess
game_duration = 60  # total game duration
HOST = '127.0.0.1'

# Events
game_running = Event()
game_running.set()
game_started_event = Event()

# Create TCP socket
tcp_socket = socket(AF_INET, SOCK_STREAM)
tcp_socket.bind((HOST, TCP_PORT))
tcp_socket.listen(2)

# Create UDP socket
udp_socket = socket(AF_INET, SOCK_DGRAM)
udp_socket.bind((HOST, UDP_PORT))

print(f"The game server started and listening on <{HOST}> :TCP {TCP_PORT},UDP {UDP_PORT}")

def handle_udp_handshakes():
    while not game_started_event.is_set():
        try:
            data, clientAddress = udp_socket.recvfrom(1024)
            decoded = data.decode().strip()
            if ":" not in decoded:
                continue
            name_part, content_part = decoded.split(":", 1)
            player_name = name_part.strip()
            content = content_part.strip()
            if content.lower() == "hello":
                for client in clients_list:
                    if client['name'] == player_name and client['udp_addr'] is None:
                        client['udp_addr'] = clientAddress
                        #print(f"[UDP] Handshake from {player_name} at {clientAddress}")
        except:
            continue

def handle_tcp_client(client_socket, addr):
    client_socket.send("Welcome to the guessing game!".encode())
    while True:
        client_socket.send("Enter your player name:".encode())
        player_name = client_socket.recv(1024).decode().strip()

        if player_name in player_names:
            client_socket.send("Use another player name!".encode())
        else:
            player_names.append(player_name)
            clients_list.append({
                'name': player_name,
                'socket': client_socket,
                'addr': addr,
                'udp_addr': None
            })
            print(f"New connection from {addr} as {player_name}")
            client_socket.send(f"Hello {player_name}, waiting for more players...".encode())
            break

    if len(player_names) >= min_players and not game_started_event.is_set():
        print(f"Starting game with {len(player_names)} players...")
        start_game()

def start_game():
    global secret_number, game_start_time
    secret_number = random.randint(1, 100)
    game_start_time = time.time()
    player_list_str = ", ".join(player_names)
    message = (
        f"Game started with players: {player_list_str}!\n"
        f"You have {game_duration} seconds to guess the number (1–100)!\n"
    )
    send_to_all_clients_tcp(message)
    game_started_event.set()
    Thread(target=handle_udp_guesses, daemon=True).start()
    Thread(target=prompt_all_players_periodically, daemon=True).start()

def handle_udp_guesses():
    global secret_number, game_start_time
    while game_started_event.is_set() and time.time() - game_start_time <= game_duration:
        try:
            data, clientAddress = udp_socket.recvfrom(1024)
            decoded = data.decode().strip()
            try:
                guess = int(decoded)
            except ValueError:
                udp_socket.sendto("Invalid input. Send a number.".encode(), clientAddress)
                continue

            player_name = get_player_name(clientAddress)

            if guess < 1 or guess > 100:
                print(f"Send Warning to {player_name}")
                udp_socket.sendto("Warning: out of range, miss your chance.".encode(), clientAddress)
                continue

            if guess < secret_number:
                feedback = "Higher"
            elif guess > secret_number:
                feedback = "Lower"
            else:
                feedback = "Correct"

            udp_socket.sendto(feedback.encode(), clientAddress)

            if feedback == "Correct":
                winner_message = f"===GAME RESULTS===\nTarget number was: {secret_number}\nWinner: {player_name} \n"
                send_to_all_clients_tcp(winner_message)
                print(f"Game completed. Winner {player_name}.")
                game_running.clear()
                # Delay to let clients process the message
                time.sleep(1.5)
                try:
                    tcp_socket.close()

                except:
                    pass
                exit(0)

                break

        except:
            continue
    if game_running.is_set():
        timeout_msg = f"===GAME OVER===\nNo one guessed the number ({secret_number}) in time.\n"
        send_to_all_clients_tcp(timeout_msg)
        game_running.clear()
        tcp_socket.close()
        exit(0)


def prompt_all_players_periodically():
    while game_started_event.is_set() and time.time() - game_start_time <= game_duration:
        send_to_all_clients_udp("Enter your guess (1-100):")
        time.sleep(to_enter_your_guess)

def get_player_name(addr):
    for client in clients_list:
        if client['udp_addr'] == addr:
            return client['name']
    return "Unknown"

def send_to_all_clients_tcp(message):
    for client in clients_list:
        try:
            client['socket'].send(message.encode())
        except:
            print(f"[TCP] Failed to send message to {client['name']}")

def send_to_all_clients_udp(message):
    for client in clients_list:
        if client['udp_addr'] is None:
            continue
        try:
            udp_socket.sendto(message.encode(), client['udp_addr'])
        except:
            print(f"[UDP] Failed to send to {client['name']} at {client['udp_addr']}")


def monitor_disconnections():
    while game_started_event.is_set():
        for client in clients_list[:]:
            try:
                client['socket'].send(b'')  # sends an empty byte message
            except:
                name = client['name']
                clients_list.remove(client)
                player_names.remove(name)
                print(f"{name} disconnected.")

                if len(clients_list) == 1:
                    game_started_event.clear()
                    last = clients_list[0]
                    last['socket'].send(f"**{name} decided to leave you alone. Continue? Yes/No**\n".encode())
                    try:
                        decision = last['socket'].recv(1024).decode().strip().lower()
                        if decision == "yes":
                            game_started_event.set()
                            Thread(target=handle_udp_guesses, daemon=True).start()
                            Thread(target=prompt_all_players_periodically, daemon=True).start()
                        else:
                            send_to_all_clients_tcp(f"===GAME ENDED EARLY===\n{name} disconnected.\n")
                            try:
                                tcp_socket.close()
                                game_running.clear()
                            except:
                                pass
                    except:
                        pass
def main():
    udp_shake_thread = Thread(target=handle_udp_handshakes, daemon=True)
    udp_shake_thread.start()

    try:
        while game_running.is_set():
            client_socket, client_addr = tcp_socket.accept()
            Thread(target=handle_tcp_client, args=(client_socket, client_addr)).start()
    except Exception as e:
        pass

if __name__ == "__main__":
    main()

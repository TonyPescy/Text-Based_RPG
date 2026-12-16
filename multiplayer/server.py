"""
Author: Tony Pescatore
Major:  Computer Science
Creation Date: December 10, 2026
Filename: server.py
Purpose: Houses all server classes and methods to allow players to create a server and manage client connections.
"""

# Imports
import socket
import threading
from multiplayer import (
    send_message,
    receive_message,
    ProtocolError,
)
from .connected_client import ConnectedClient
from .lobby import Lobby


# Server
# Hosts and manages multiplayer connections
class Server:

    def __init__(self, host="0.0.0.0", port=5000, verbose=True):
        self.__host = host
        self.__port = port
        self.__server_socket = None
        self.__running = False
        # Determines if server diagnostics are shown
        self.__verbose = verbose
        # Signals when the server startup has been completed
        self.__startup_complete = threading.Event()

        # Connected clients and their assigned IDs
        self.__clients = {}
        self.__next_client_id = 1

        # Protect shared client data
        self.__lock = threading.Lock()
        # Prevent concurrent message transmissions
        self.__send_lock = threading.Lock()

        # Lobby
        # Manages lobby players
        self.__lobby = Lobby()
        # Syncs lobby changes
        self.__lobby_lock = threading.RLock()

    # Constants
    MAX_NAME_LEN = 12
    MIN_NAME_LEN = 1

    # Start
    # Starts the TCP server and listens for incoming client connections.
    # Params: None
    # Returns: None
    def start(self):
        # Protect socket initialization from concurrent shutdown
        with self.__lock:
            # Server can only run once
            if self.__running:
                raise ValueError("Server is already running!")

            # Reset startup completion status
            self.__startup_complete.clear()

            try:
                # Create socket
                self.__server_socket = socket.socket(
                    socket.AF_INET,
                    socket.SOCK_STREAM,
                )

                # Reuse local address and port
                self.__server_socket.setsockopt(
                    socket.SOL_SOCKET,
                    socket.SO_REUSEADDR,
                    1,
                )
                # Bind socket to celected address and port
                self.__server_socket.bind((self.__host, self.__port))
                # Listen for client connections
                self.__server_socket.listen()
                # Timeout to check for server running status
                self.__server_socket.settimeout(1.0)
                # Set running status
                self.__running = True
                # Get actual address and port of socket
                address = self.__server_socket.getsockname()

            except BaseException:
                # Close and clear socket if startup fails
                if self.__server_socket is not None:
                    self.__server_socket.close()
                    self.__server_socket = None
                self.__running = False
                self.__startup_complete.set()
                raise

        try:
            # Notify the host session that the socket is ready for connections
            self.__startup_complete.set()
            self.__log(f"Server listening on {address}")
            # Begin accepting clients
            self.__accept_clients()

        finally:
            # Ensure sockets are closed during failures or loop ending
            self.stop()
            self.__startup_complete.set()

    # Wait For Startup
    # Waits for the server's startup attempt to finish.
    # Params: timeout - float - Maximum wait in seconds
    # Returns: bool - Whether the startup attempt finished
    def wait_for_startup(self, timeout):
        return self.__startup_complete.wait(timeout)

    # Get Bound Address
    # Gets the actual listening address, including an automatically assigned port.
    # Params: None
    # Returns: tuple or None - Listening address and port
    def get_bound_address(self):
        with self.__lock:
            if not self.__running or self.__server_socket is None:
                return None
            return self.__server_socket.getsockname()

    # Log
    # Displays server diagnostics when logging is enabled.
    # Params: message - str - Diagnostic message
    # Returns: None
    def __log(self, message):
        if self.__verbose:
            print(message)

    # Accept Clients
    # Accepts incoming connections while the server is running.
    # Params: None
    # Returns: None
    def __accept_clients(self):
        # Keep a local reference so shutdown cannot replace it during accept.
        with self.__lock:
            server_socket = self.__server_socket

        while self.__running and server_socket is not None:
            try:
                # Wait for client connection
                client_socket, address = server_socket.accept()

            except socket.timeout:
                # No connection found - Restart loop
                continue

            except OSError:
                # Raise unexpected error
                if self.__running:
                    raise
                # Exit loop if socket is not running
                break

            # Register the connected client
            with self.__lock:
                # Refuse conneciton if server is not running
                if not self.__running:
                    client_socket.close()
                    break

                # Assign current client ID and update ID number
                client_id = self.__next_client_id
                self.__next_client_id += 1

                # Create ConnectedClient Instance
                client = ConnectedClient(client_id, client_socket)

                # Register client socket with matching ID
                self.__clients[client_id] = client

            self.__log(f"Client {client_id} connected from {address}!")

            # Create an independent thread for the client - So server is not stuck just waiting on a single client later
            client_thread = threading.Thread(
                target=self.__handle_client,
                args=(client,),
                daemon=True,
            )
            # Start client thread - Server continues waiting for more connetions
            client_thread.start()

    # Register Client
    # Receives and validates client's nickname before allowing client to continue with mulitplayer.
    # Params:   client - ConnectedClient - Client being registered
    # Returns: None
    def __register_client(self, client):
        # Get Client socket
        client_socket = client.get_client_socket()

        # Receive client's initial registration message
        message = receive_message(client_socket)

        # Ensure client sent a registration message
        if message is None or message.get("type") != "register":
            raise ProtocolError("Client registration required!")

        # Retrieve the client's chosen name
        client_name = message.get("client_name")

        # Ensure the client name is a string
        if not isinstance(client_name, str):
            raise ProtocolError("Invalid client name!")

        # Remove whitespace
        client_name = client_name.strip()

        # Ensure the client name is within nickname bounds
        if not self.MIN_NAME_LEN <= len(client_name) <= self.MAX_NAME_LEN:
            raise ProtocolError(
                f"Client name must contain {self.MIN_NAME_LEN}-{self.MAX_NAME_LEN} characters!"
            )

        # Prevent invalid characters in client nicknames
        if not client_name.isprintable():
            raise ProtocolError("Invalid client name!")

        # Sync lobby and registration
        with self.__lobby_lock:
            # Confirm connection before any messages are sent to client
            with self.__send_lock:
                # Set validated client name after checking that it is unique
                with self.__lock:
                    # Ensure client is still connected
                    if (
                        not self.__running
                        or client.get_client_id() not in self.__clients
                    ):
                        raise ProtocolError("Client is no longer connected!")

                    # Ensure nickname is unique
                    for other_client in self.__clients.values():
                        # Ensure other clients are valid
                        if other_client.is_registered():
                            # Checks casefold of nickname to have users with more unique names - Better readability on UI
                            if (
                                other_client.get_client_name().casefold()
                                == client_name.casefold()
                            ):
                                # Raise
                                raise ProtocolError("Client name is already in use!")

                    # Add player to multiplayer lobby
                    try:
                        self.__lobby.add_player(
                            client.get_client_id(),
                            client_name,
                        )

                    except ValueError as error:
                        raise ProtocolError(str(error)) from error

                    # Set valid nickname
                    client.set_client_name(client_name)

                # Confirm registration and provide client/player ID
                send_message(
                    client_socket,
                    {
                        "type": "connected",
                        "client_id": client.get_client_id(),
                        "client_name": client.get_client_name(),
                    },
                )

            # Notify lobby
            self.__broadcast_lobby_update()

    # Handle Client
    # Receives and processes messages from a connected client.
    # Params:   client - ConnectedClient - client to be handled
    # Returns: None
    def __handle_client(self, client):
        # Get client ID
        client_id = client.get_client_id()

        try:
            # Register client
            self.__register_client(client)

            # While server is running
            while self.__running:
                # Get clients message
                message = receive_message(client.get_client_socket())

                # Client disconnected - Exit loop
                if message is None:
                    break

                # Process received message
                self.__handle_message(client, message)

        except (ProtocolError, OSError) as error:
            self.__log(f"Client {client_id} error: {error}!")

        finally:
            # Disconnect and clean client info when they disconnect or an error occurs
            self.__disconnect_client(client_id)

    # Handle Message
    # Determines how an incoming client message should proceed.
    # Params:   client - ConnectedClient - client sending message
    #           message - dict
    # Returns: None
    def __handle_message(self, client, message):
        # Get message type
        message_type = message.get("type")

        # Chat message
        if message_type == "chat":
            content = message.get("message")

            # Validate message
            if not isinstance(content, str):
                raise ProtocolError("Invalid chat message!")

            # Send message to all other clients
            self.broadcast(
                {
                    "type": "chat",
                    "sender": client.get_client_id(),
                    "sender_name": client.get_client_name(),
                    "message": content,
                },
            )

        # Lobby messages
        elif message_type in (
            "select_class",
            "set_ready",
            "get_lobby",
            "start_game",
        ):
            self.__handle_lobby_message(
                client,
                message,
            )

        # Unknown message type
        else:
            raise ProtocolError("Unknown message type!")

    # Broadcast
    # Sends a message to all connected registered clients except an excluded client.
    # Params:   message - dict
    #           excluded_client_id - int or None
    # Returns: None
    def broadcast(self, message, excluded_client_id=None):
        # Copy registered clients before attempting to send
        with self.__lock:
            clients = [
                client for client in self.__clients.values() if client.is_registered()
            ]

        # Iterate through clients
        for client in clients:
            # Skip excluded client id
            if client.get_client_id() == excluded_client_id:
                continue

            try:
                # Block other messages during send
                with self.__send_lock:
                    send_message(client.get_client_socket(), message)

            except OSError:
                # Disconnect and clean client info when they disconnect or an error occurs
                self.__disconnect_client(client.get_client_id())

    # Disconnect Client
    # Removes a client and closes their connection.
    # Params: client - ConnectedClient - client sending message
    # Returns: None
    def __disconnect_client(self, client_id):
        with self.__lobby_lock:
            # Get client connection to close and clean
            with self.__lock:
                # Remove and get client from client dictionary
                client = self.__clients.pop(client_id, None)

            # If client is found
            if client is not None:

                # Remove player from lobby
                self.__lobby.remove_player(client_id)

                # Get socket
                client_socket = client.get_client_socket()

                try:
                    # Shutdown client socket operations
                    client_socket.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass

                # Close the client socket
                client_socket.close()

                # Disconnect Message
                message = f"{client.get_display_name()} disconnected!"
                # Display disconnection on server
                self.__log(message)

                # Inform other clients of a clients disconnection
                if client.is_registered() and self.__running:
                    self.broadcast(
                        {
                            "type": "disconnected",
                            "client_id": client.get_client_id(),
                            "client_name": client.get_client_name(),
                            "message": message,
                        }
                    )
                    # Broadcast update
                    self.__broadcast_lobby_update()
            else:
                return

    # Send To Client
    # Sends a message to an individual client.
    # Params:   client - ConnectedClient - Receiving client
    #           message - dict - Message being sent
    # Returns: None
    def __send_to_client(self, client, message):
        try:
            with self.__send_lock:
                send_message(
                    client.get_client_socket(),
                    message,
                )

        except OSError:
            self.__disconnect_client(client.get_client_id())

    # Broadcast Lobby Update
    # Sends the current lobby information to all clients.
    # Params: None
    # Returns: None
    def __broadcast_lobby_update(self):
        with self.__lobby_lock:
            self.broadcast(
                {
                    "type": "lobby_update",
                    "lobby": self.__lobby.get_info(),
                }
            )

    # Handle Lobby Message
    # Processes incoming multiplayer lobby requests.
    # Params:   client - ConnectedClient - Requesting client
    #           message - dict - Received message
    # Returns: None
    def __handle_lobby_message(self, client, message):
        client_id = client.get_client_id()
        message_type = message.get("type")

        with self.__lobby_lock:
            try:
                # Select character class
                if message_type == "select_class":
                    player_class = message.get("player_class")

                    self.__lobby.set_player_class(
                        client_id,
                        player_class,
                    )

                # Update ready status
                elif message_type == "set_ready":
                    ready = message.get("ready")

                    self.__lobby.set_player_ready(
                        client_id,
                        ready,
                    )

                # Get lobby information
                elif message_type == "get_lobby":
                    self.__send_to_client(
                        client,
                        {
                            "type": "lobby_update",
                            "lobby": self.__lobby.get_info(),
                        },
                    )

                    return

                # Start game
                elif message_type == "start_game":
                    self.__lobby.start_game(client_id)

                    self.__broadcast_lobby_update()

                    self.broadcast(
                        {
                            "type": "game_started",
                            "lobby": self.__lobby.get_info(),
                        }
                    )

                    return

                # Unknown lobby message
                else:
                    raise ProtocolError("Unknown lobby message type!")

            except ValueError as error:
                # Report invalid lobby action without disconnecting
                self.__send_to_client(
                    client,
                    {
                        "type": "error",
                        "message": str(error),
                    },
                )

                return

            # Broadcast update
            self.__broadcast_lobby_update()

    # Get Lobby Info
    # Gets a snapshot of the multiplayer lobby.
    # Params: None
    # Returns: dict - Multiplayer lobby information
    def get_lobby_info(self):
        return self.__lobby.get_info()

    # Get Connected Clients
    # Returns the IDs of all connected clients.
    # Params: None
    # Returns: tuple - Connected client IDs
    def get_connected_clients(self):
        with self.__lock:
            return tuple(self.__clients.keys())

    # Is Running
    # Determines whether the server is currently running.
    # Params: None
    # Returns: bool
    def is_running(self):
        return self.__running

    # Stop
    # Stops the server and disconnects all connected clients.
    # Params: None
    # Returns: None
    def stop(self):
        # Lock server info
        with self.__lock:
            # Mark server as not running
            self.__running = False
            # Get socket before clearing it
            server_socket = self.__server_socket
            self.__server_socket = None
            # Get all connected client ids
            client_ids = tuple(self.__clients.keys())

        # Close the listening socket before disconnecting players.
        if server_socket is not None:
            server_socket.close()

        # Disconnect all remaining clients - Lock handled within __disconnect_client()
        for client_id in client_ids:
            self.__disconnect_client(client_id)


# Server entry point for testing
if __name__ == "__main__":
    server = Server()

    try:
        server.start()

    except KeyboardInterrupt:
        print("\nShutting down server...")

    finally:
        server.stop()

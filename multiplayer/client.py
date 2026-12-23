"""
Author: Tony Pescatore
Major:  Computer Science
Creation Date: December 10, 2026
Filename: client.py
Purpose: Houses all client classes and methods to allow players to join a server.
"""

# Imports
import socket
import threading
from queue import Queue, Empty
from multiplayer import send_message, receive_message, ProtocolError


# Client
# Creates and manages a connection to a server
class Client:

    def __init__(self):
        # Connection information
        self.__client_socket = None
        self.__connected = False

        # Client information
        self.__client_id = None
        self.__client_name = None

        # Background receiving thread
        self.__receive_thread = None

        # Stores received messages for later processing
        self.__received_messages = Queue()

        # Protects client information
        self.__lock = threading.Lock()
        # Prevents concurrent message transmissions
        self.__send_lock = threading.Lock()

    # Constants
    CONNECTION_TIMEOUT = 5.0

    # Connect
    # Establishes a connection to a multiplayer server and registers the client
    # Params:   host - str - Server IP address
    #           port - int - Server port
    #           client_name - str - Selected nickname
    # Returns: None
    def connect(self, host, port, client_name):
        # Prevent multiple connections from the same client
        if self.is_connected():
            raise ValueError("Client is already connected!")

        # Create client socket
        client_socket = socket.socket(
            socket.AF_INET,
            socket.SOCK_STREAM,
        )

        try:
            # Set timeout for connection and client registration
            client_socket.settimeout(self.CONNECTION_TIMEOUT)

            # Connect to server
            client_socket.connect((host, port))

            # Send registration request
            send_message(
                client_socket,
                {
                    "type": "register",
                    "client_name": client_name,
                },
            )

            # Receive registration confirmation
            message = receive_message(client_socket)

            # Server rejected registration or closed connection
            if message is None:
                raise ProtocolError("Server rejected client registration!")

            # Handle error response from server
            if message.get("type") == "error":
                raise ProtocolError(message.get("message", "Registration failed!"))

            # Ensure registration was successful
            if message.get("type") != "connected":
                raise ProtocolError("Invalid registration response!")

            # Get assigned client information
            client_id = message.get("client_id")
            registered_name = message.get("client_name")

            # Validate client ID
            if type(client_id) is not int or client_id < 1:
                raise ProtocolError("Invalid client ID!")

            # Validate nickname
            if not isinstance(registered_name, str):
                raise ProtocolError("Invalid client name!")

            # Remove timeout after successful registration
            client_socket.settimeout(None)

            # Update client information
            with self.__lock:
                self.__client_socket = client_socket
                self.__client_id = client_id
                self.__client_name = registered_name
                self.__connected = True

            # Start background message receiving thread
            self.__receive_thread = threading.Thread(
                target=self.__receive_messages,
                args=(client_socket,),
                daemon=True,
            )

            self.__receive_thread.start()

        except BaseException:
            # Clean unsuccessful or interrupted connection
            self.disconnect()
            client_socket.close()
            raise

    # Receive Messages
    # Continuously receives messages from the server and stores them in the received message queue.
    # Params: client_socket - socket - Active connection
    # Returns: None
    def __receive_messages(self, client_socket):
        try:
            while self.is_connected():
                # Receive next message
                message = receive_message(client_socket)

                # Server closed the connection
                if message is None:
                    break

                # Store message for later processing
                self.__received_messages.put(message)

        except (ProtocolError, OSError) as error:
            # Store unexpected connection error
            if self.is_connected():
                self.__received_messages.put(
                    {
                        "type": "error",
                        "message": str(error),
                    }
                )

        finally:
            # Clean up connection
            self.disconnect()

    # Send
    # Sends a dictionary containing message data to the server.
    # Params: message - dict - Message being sent
    # Returns: None
    def send(self, message):
        # Prevent concurrent message transmissions
        with self.__send_lock:
            # Get active client socket
            with self.__lock:
                if not self.__connected:
                    raise ValueError("Client is not connected!")

                client_socket = self.__client_socket

            # Send message
            send_message(client_socket, message)

    # Send Chat Message
    # Sends a chat message to the multiplayer server.
    # Params: message - str - Chat message
    # Returns: None
    def send_chat_message(self, message):
        # Validate chat message
        if not isinstance(message, str):
            raise ValueError("Invalid chat message!")

        # Send chat message
        self.send(
            {
                "type": "chat",
                "message": message,
            }
        )

    # Get Received Messages
    # Gets and removes all currently queued messages.
    # Params: None
    # Returns: tuple - Received messages
    def get_received_messages(self):
        messages = []

        # Get all available messages
        while True:
            try:
                messages.append(self.__received_messages.get_nowait())

            except Empty:
                break

        return tuple(messages)

    # Get Client ID
    # Gets the ID assigned by the server.
    # Params: None
    # Returns: int or None - Client/player ID
    def get_client_id(self):
        with self.__lock:
            return self.__client_id

    # Get Client Name
    # Gets the client nickname
    # Params: None
    # Returns: str or None - Client nickname
    def get_client_name(self):
        with self.__lock:
            return self.__client_name

    # Get Display Name
    # Create and return the client's formatted nickname and ID
    # Params: None
    # Returns: str or None - Formatted client name
    def get_display_name(self):
        with self.__lock:
            if self.__client_name is None:
                return None

            return f"{self.__client_name} ({self.__client_id})"

    # Select Class
    # Requests a character class for the current player.
    # Params: player_class - str - Selected character class
    # Returns: None
    def select_class(self, player_class):
        self.send(
            {
                "type": "select_class",
                "player_class": player_class,
            }
        )

    # Set Ready
    # Requests an update to the player's ready status.
    # Params: ready - bool - New ready status
    # Returns: None
    def set_ready(self, ready):
        self.send(
            {
                "type": "set_ready",
                "ready": ready,
            }
        )

    # Request Lobby Info
    # Requests the current lobby information.
    # Params: None
    # Returns: None
    def request_lobby_info(self):
        self.send(
            {
                "type": "get_lobby",
            }
        )

    # Start Game
    # Requests that the host start the game, optionally specifying dimensions
    # Params: width/height - int or None
    # Returns: None
    def start_game(self, width=None, height=None):
        message = {"type": "start_game"}
        if width is not None or height is not None:
            message.update({"width": width, "height": height})
        self.send(message)

    # Request Game State
    # Requests the current shared dungeon snapshot from the server
    # Params: None
    # Returns: None
    def request_game_state(self):
        self.send({"type": "get_game_state"})

    # Send Game Command
    # Sends an action with the run and turn the player was viewing.
    # Params:   command - str - Gameplay command
    #           turn_number - int or None - Turn shown to player
    #           run_id - int or None - Run shown to player
    #           fields - dict - Additional command data
    # Returns: None
    def __send_game_command(self, command, turn_number, run_id, **fields):
        message = {
            "type": "game_command",
            "command": command,
            "turn_number": turn_number,
            **fields,
        }
        # Include the run ID when supplied by the session
        if run_id is not None:
            message["run_id"] = run_id
        self.send(message)

    # Return To Lobby
    # Requests that the host return the defeated party to the lobby.
    # Params: run_id - int - Active run ID
    # Returns: None
    def return_to_lobby(self, run_id):
        self.send({"type": "return_to_lobby", "run_id": run_id})

    # Move Player
    # Requests movement to the given grid coordinates for the current turn
    # Params:   x/y - ints - Target grid position
    #           turn_number - int or None - Turn shown to player
    #           run_id - int or None - Run shown to player
    # Returns: None
    def move_player(self, x, y, turn_number=None, run_id=None):
        self.__send_game_command("move", turn_number, run_id, x=x, y=y)

    # Attack Entity
    # Requests a physical attack against the target entity
    # Params:   target_id - int
    #           turn_number - int or None - Turn shown to player
    #           run_id - int or None - Run shown to player
    # Returns: None
    def attack_entity(self, target_id, turn_number=None, run_id=None):
        self.__send_game_command("attack", turn_number, run_id, target_id=target_id)

    # Cast Spell
    # Requests to cast the specified spell against a target.
    # Params:   target_id - int
    #           spell_name - str
    #           turn_number - int or None - Turn shown to player
    #           run_id - int or None - Run shown to player
    # Returns: None
    def cast_spell(self, target_id, spell_name, turn_number=None, run_id=None):
        self.__send_game_command(
            "cast", turn_number, run_id, target_id=target_id, spell_name=spell_name
        )

    # Pickup Item
    # Requests to pick up an item on the player's tile
    # Params:   item_id - int
    #           turn_number - int or None - Turn shown to player
    #           run_id - int or None - Run shown to player
    # Returns: None
    def pickup_item(self, item_id, turn_number=None, run_id=None):
        self.__send_game_command("pickup", turn_number, run_id, item_id=item_id)

    # Drop Item
    # Requests to drop an item from the player's backpack
    # Params:   item_id - int
    #           turn_number - int or None - Turn shown to player
    #           run_id - int or None - Run shown to player
    # Returns: None
    def drop_item(self, item_id, turn_number=None, run_id=None):
        self.__send_game_command("drop", turn_number, run_id, item_id=item_id)

    # Swap Item
    # Requests to equip a backpack item in the specified slot
    # Params:   slot - str; item_id - int
    #           turn_number - int or None - Turn shown to player
    #           run_id - int or None - Run shown to player
    # Returns: None
    def swap_item(self, slot, item_id, turn_number=None, run_id=None):
        self.__send_game_command(
            "swap", turn_number, run_id, slot=slot, item_id=item_id
        )

    # Use Item
    # Requests to consume an item from the player's backpack
    # Params:   item_id - int
    #           turn_number - int or None - Turn shown to player
    #           run_id - int or None - Run shown to player
    # Returns: None
    def use_item(self, item_id, turn_number=None, run_id=None):
        self.__send_game_command("use", turn_number, run_id, item_id=item_id)

    # Descend Floor
    # Requests to descend with the party during the current turn
    # Params:   turn_number - int or None - Turn shown to player
    #           run_id - int or None - Run shown to player
    # Returns: None
    def descend_floor(self, turn_number=None, run_id=None):
        self.__send_game_command("descend", turn_number, run_id)

    # Wait Turn
    # Requests to skip the player's action for the current turn
    # Params:   turn_number - int or None - Turn shown to player
    #           run_id - int or None - Run shown to player
    # Returns: None
    def wait_turn(self, turn_number=None, run_id=None):
        self.__send_game_command("wait", turn_number, run_id)

    # Is Connected
    # Determines whether the client is connected to a server.
    # Params: None
    # Returns: bool - Connection status
    def is_connected(self):
        with self.__lock:
            return self.__connected

    # Disconnect
    # Closes the connection to the multiplayer server and clears the client's information.
    # Params: None
    # Returns: None
    def disconnect(self):
        # Get connection and reset client information
        with self.__lock:
            client_socket = self.__client_socket
            # Clear
            self.__connected = False
            self.__client_socket = None
            self.__client_id = None
            self.__client_name = None

        # Close active connection
        if client_socket is not None:
            try:
                client_socket.shutdown(socket.SHUT_RDWR)

            except OSError:
                pass
            # Fully close connection
            client_socket.close()

        # Wait for receiving thread to finish
        receive_thread = self.__receive_thread

        if (
            receive_thread is not None
            and receive_thread.ident is not None
            and receive_thread is not threading.current_thread()
        ):
            receive_thread.join(timeout=2.0)

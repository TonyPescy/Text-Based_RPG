"""
Author: Tony Pescatore
Major: Computer Science
Creation Date: December 16, 2026
Filename: session.py
Purpose: Houses information and functions needed for multiplayer lifecycle.
"""

# Imports
from collections import deque
from copy import deepcopy
import threading
import time
from multiplayer import Client, Server, ProtocolError


# Session
# Manages local client, hosting (if client is host), and lobby
class Session:

    # Constants
    DEFAULT_PORT = 5000
    STARTUP_TIMEOUT = 5.0
    MAX_LOG_ENTRIES = 8
    MAX_LOG_LENGTH = 240
    # MAX_PORT = 65535

    def __init__(self):
        self.__client = None
        self.__server = None
        self.__server_thread = None
        self.__server_error = None
        self.__address = None
        self.__lobby_info = None
        self.__game_snapshot = None
        self.__closed_run_id = 0
        self.__messages = deque(maxlen=self.MAX_LOG_ENTRIES)

    # Validate Port
    # Ensures the port is valid. Port 0 allows an OS-assigned host port.
    # Params:   port - int
    #           allow_zero - bool
    # Returns: None
    @staticmethod
    def __validate_port(port, allow_zero=False):
        # Assign minimum port number
        if allow_zero:
            minimum = 0
        else:
            minimum = 1
        # Validate port number
        if type(port) is not int or not minimum <= port <= 65535:
            raise ValueError(f"Port must be between {minimum} and 65535!")

    # Validate Name
    # Validates a nickname locally before opening a connection. Server still performs final checks.
    # Params: client_name - str
    # Returns: str - Validated name
    @staticmethod
    def __validate_name(client_name):
        if not isinstance(client_name, str):
            raise ValueError("Invalid client name!")
        # Remove white space
        client_name = client_name.strip()

        if not (
            Server.MIN_NAME_LEN <= len(client_name) <= Server.MAX_NAME_LEN
            and client_name.isprintable()
        ):
            raise ValueError(
                f"Name must contain {Server.MIN_NAME_LEN}-{Server.MAX_NAME_LEN} printable characters!"
            )
        # Return valid name
        return client_name

    # Host Game
    # Starts a server thread and joins it using a local client.
    # Params:   client_name - str
    #           port - int  - server port
    #           host - str - server address
    # Returns: None
    def host_game(self, client_name, port=DEFAULT_PORT, host="0.0.0.0"):
        # Ensure there is only one connection/hosted server
        self.__ensure_idle()
        # Validate
        self.__validate_port(port, allow_zero=True)
        client_name = self.__validate_name(client_name)

        # Create server
        self.__server = Server(host=host, port=port, verbose=False)
        self.__server_thread = threading.Thread(
            target=self.__run_server,
            args=(self.__server,),
            daemon=True,
        )

        try:
            # Start server
            self.__server_thread.start()

            # Don't join until the server has socket
            if not self.__server.wait_for_startup(self.STARTUP_TIMEOUT):
                raise TimeoutError("Server startup timed out!")

            # Gets server address
            address = self.__server.get_bound_address()

            # Failed to start server
            if address is None:
                self.__server_thread.join(timeout=self.STARTUP_TIMEOUT)

                # Specific raise
                if self.__server_error is not None:
                    raise OSError(f"Unable to host: {self.__server_error}")
                # Raise
                raise OSError("Server failed to start!")

            # Assign correct address - wildcard goes to localhost address
            if address[0] == "0.0.0.0":
                local_host = "127.0.0.1"
            else:
                local_host = address[0]

            # Store address and port
            self.__address = address
            # Connect host to their server
            self.__connect(local_host, address[1], client_name)

        except BaseException:
            # Clean up on exception
            self.leave()
            raise

    # Run Server
    # Runs the blocking server accept loop on the background thread.
    # Params: server - Server instance
    # Returns: None
    def __run_server(self, server):
        try:
            server.start()
        except (OSError, ValueError) as error:
            self.__server_error = error

    # Join Game
    # Connects to an existing server
    # Params:   host - str
    #           port - int
    #           client_name - str
    # Returns: None
    def join_game(self, host, port, client_name):
        # Ensure there is only one connection/hosted server
        self.__ensure_idle()
        # Validate inputs
        self.__validate_port(port)
        if not isinstance(host, str) or not host.strip():
            raise ValueError("A server IP address is required!")
        client_name = self.__validate_name(client_name)

        # Store address and port
        self.__address = (host.strip(), port)

        # Connect to desired server
        try:
            self.__connect(*self.__address, client_name)
        except BaseException:
            # Clean up on exception
            self.leave()
            raise

    # Ensure Idle
    # Prevents a second connection or hosted server in the same session.
    # Params: None
    # Returns: None
    def __ensure_idle(self):
        if self.__client is not None or self.__server is not None:
            raise ValueError("Leave the current multiplayer session first!")

    # Connect
    # Registers the client and waits for the lobby
    # Params:   host - str
    #           port - int
    #           client_name - str
    # Returns: None
    def __connect(self, host, port, client_name):
        # Create client and connect to server
        self.__client = Client()
        self.__client.connect(host, port, client_name)

        # Get max time to get lobby info
        deadline = time.monotonic() + self.STARTUP_TIMEOUT

        # Wait until lobby info is recevied
        while self.__lobby_info is None:
            # Ensure client is connected to server
            if not self.is_connected():
                raise ProtocolError("Disconnected while joining the lobby!")

            # Calcualte remaing max wait time
            remaining = deadline - time.monotonic()

            # Deadline reached - timeout
            if remaining <= 0:
                raise TimeoutError("Timed out waiting for lobby information!")
            # Check for messages with 0.1s wait time
            self.poll_messages(timeout=min(remaining, 0.1))

    # Poll Messages
    # Processes queued server messages
    # Params: timeout - float - Maximum wait for incoming messages
    # Returns: int - Number of processed messages
    def poll_messages(self, timeout=0.0):
        # Client exists
        if self.__client is None:
            return 0

        # Calculate max wait time
        deadline = time.monotonic() + timeout

        # Wait for incoming messages
        while True:
            # Get messages
            messages = self.__client.get_received_messages()
            # Exit loop when messages are recevied
            if messages:
                break
            # Calculate remaining max wait time
            remaining = deadline - time.monotonic()
            # Deadline reached or client disconnects - stops waiting
            if remaining <= 0 or not self.is_connected():
                return 0

            # Pause to reduce while true usage
            time.sleep(min(0.01, remaining))

        # Iterate over messages
        for message in messages:
            # Get type
            message_type = message.get("type")

            # Handle lobby updates from server
            if message_type == "lobby_update":
                # Get updated info
                lobby = message.get("lobby")
                # Validate and update
                if isinstance(lobby, dict):
                    self.__lobby_info = lobby

            # Handle game start messages from server
            elif message_type == "game_started":
                # Notify player of game start only if the snapshot is valid
                if self.__update_game_snapshot(message.get("game")):
                    lobby = message.get("lobby")
                    if isinstance(lobby, dict):
                        self.__lobby_info = lobby
                    self.__append_message("The host started the game!")

            elif message_type == "lobby_returned":
                self.__return_to_lobby(message)

            # Handle game state updates
            elif message_type == "game_state":
                self.__update_game_snapshot(message.get("game"))

            # Handle chat messages
            elif message_type == "chat":
                # Format chat messages
                self.__append_message(
                    f"{message.get('sender_name')} ({message.get('sender')}): "
                    f"{message.get('message')}"
                )

            # Handle error messages and disconnections
            elif message_type in ("disconnected", "error"):
                # Format message for better error message
                if message_type == "error":
                    prefix = "Error: "
                else:
                    prefix = ""
                self.__append_message(prefix + str(message.get("message", "")))

        # Return number of messages processed
        return len(messages)

    # Return To Lobby
    # Clears the completed dungeon while retaining the existing client connection
    # Params: message - dict - Lobby return notification
    # Returns: None
    def __return_to_lobby(self, message):
        run_id = message.get("run_id")
        lobby = message.get("lobby")
        if (
            type(run_id) is not int
            or run_id <= self.__closed_run_id
            or not isinstance(lobby, dict)
        ):
            return

        # Ignore a delayed completion notice for an older run.
        current_run = self.__get_current_run_id()
        if current_run is not None and run_id < current_run:
            return

        self.__closed_run_id = run_id
        self.__game_snapshot = None
        self.__lobby_info = lobby
        self.__append_message("Returned to lobby. Ready up for a new dungeon!")

    # Update Game Snapshot
    # Updates local game information with the latest server snapshot
    # Params: snapshot - dict
    # Returns: bool - Whether the snapshot was accepted
    def __update_game_snapshot(self, snapshot):
        # Validate snapshot and revision number
        if not isinstance(snapshot, dict) or type(snapshot.get("revision")) is not int:
            return False

        # Reject snapshots from completed runs
        run_id = snapshot.get("run_id", 1)
        if type(run_id) is not int or run_id <= self.__closed_run_id:
            return False

        # Revisions restart at 1 for each run, so compare run IDs first.
        if self.__game_snapshot is not None:
            current_run = self.__get_current_run_id()
            if run_id < current_run or (
                run_id == current_run
                and snapshot["revision"] < self.__game_snapshot["revision"]
            ):
                return False

        self.__game_snapshot = snapshot
        return True

    # Append Message
    # Stores a printable chat/status entry for the terminal
    # Params: message - str
    # Returns: None
    def __append_message(self, message):
        # Don't allow control chars
        message = "".join(char if char.isprintable() else " " for char in message)
        # Enforces max message length
        self.__messages.append(message[: self.MAX_LOG_LENGTH])

    # Get Lobby Info
    # Returns a copy of lobby data for UI
    # Params: None
    # Returns: dict or None
    def get_lobby_info(self):
        return deepcopy(self.__lobby_info)

    # Get Game Snapshot
    # Returns a copy of the current dungeon information for the UI.
    # Params: None
    # Returns: dict or None
    def get_game_snapshot(self):
        return deepcopy(self.__game_snapshot)

    # Get Messages
    # Gets the recent chat and connection events.
    # Params: None
    # Returns: tuple - Recent log entries
    def get_messages(self):
        return tuple(self.__messages)

    # Get Client ID
    # Gets the player's server-assigned ID.
    # Params: None
    # Returns: int or None
    def get_client_id(self):
        return self.__client.get_client_id() if self.__client is not None else None

    # Get Display Name
    # Gets the local player's formatted name and ID.
    # Params: None
    # Returns: str or None
    def get_display_name(self):
        return self.__client.get_display_name() if self.__client is not None else None

    # Get Address
    # Gets the server address and port for the current session.
    # Params: None
    # Returns: tuple or None
    def get_address(self):
        return self.__address

    # Is Hosting
    # Determines whether this process owns the server, not lobby host status.
    # Params: None
    # Returns: bool
    def is_hosting(self):
        return self.__server is not None

    # Is Connected
    # Determines whether the local client is still connected.
    # Params: None
    # Returns: bool
    def is_connected(self):
        return self.__client is not None and self.__client.is_connected()

    # Get Active Client
    # Requires an active connection before sending a request.
    # Params: None
    # Returns: Client
    def __get_active_client(self):
        # Ensure client is connected
        if not self.is_connected():
            raise ValueError("Client is not connected!")
        return self.__client

    # Select Class
    # Sends the selected character class to the server
    # Params: player_class - str
    # Returns: None
    def select_class(self, player_class):
        self.__get_active_client().select_class(player_class)

    # Set Ready
    # Sends the player's ready status to the server.
    # Params: ready - bool
    # Returns: None
    def set_ready(self, ready):
        self.__get_active_client().set_ready(ready)

    # Send Chat Message
    # Sends a chat message under the player's name and ID.
    # Params: message - str
    # Returns: None
    def send_chat_message(self, message):
        # Validate
        if not isinstance(message, str) or not message.strip():
            raise ValueError("Chat message cannot be empty!")
        self.__get_active_client().send_chat_message(message)

    # Request Lobby Info
    # Requests an updated lobby snapshot.
    # Params: None
    # Returns: None
    def request_lobby_info(self):
        self.__get_active_client().request_lobby_info()

    # Start Game
    # Requests the game-start transition - the server checks host and readiness
    # Params:   width - int or None
    #           height - int or None
    # Returns: None
    def start_game(self, width=None, height=None):
        self.__get_active_client().start_game(width, height)

    # Request Game State
    # Requests updated dungeon information from the server
    # Params: None
    # Returns: None
    def request_game_state(self):
        self.__get_active_client().request_game_state()

    # Return To Lobby
    # Requests to return the defeated party to the lobby without disconnecting
    # Params: None
    # Returns: None
    def return_to_lobby(self):
        self.__get_active_client().return_to_lobby(self.__get_current_run_id())

    # Move Player
    # Sends the player's movement request to the server
    # Params: x/y - ints - Target grid position
    # Returns: None
    def move_player(self, x, y):
        # Use the turn from the last received snapshot
        turn_number = self.__get_current_turn_number()
        self.__get_active_client().move_player(
            x, y, turn_number, self.__get_current_run_id()
        )

    # Attack Entity
    # Sends the player's attack request for the current turn.
    # Params: target_id - int
    # Returns: None
    def attack_entity(self, target_id):
        turn_number = self.__get_current_turn_number()
        self.__get_active_client().attack_entity(
            target_id, turn_number, self.__get_current_run_id()
        )

    # Cast Spell
    # Sends the player's spell request for the current turn.
    # Params:   target_id - int
    #           spell_name - str
    # Returns: None
    def cast_spell(self, target_id, spell_name):
        turn_number = self.__get_current_turn_number()
        self.__get_active_client().cast_spell(
            target_id, spell_name, turn_number, self.__get_current_run_id()
        )

    # Pickup Item
    # Sends the player's request to pick up an item on the player's tile
    # Params: item_id - int
    # Returns: None
    def pickup_item(self, item_id):
        turn_number = self.__get_current_turn_number()
        self.__get_active_client().pickup_item(
            item_id, turn_number, self.__get_current_run_id()
        )

    # Drop Item
    # Sends the player's request to drop an item from the player's backpack
    # Params: item_id - int
    # Returns: None
    def drop_item(self, item_id):
        turn_number = self.__get_current_turn_number()
        self.__get_active_client().drop_item(
            item_id, turn_number, self.__get_current_run_id()
        )

    # Swap Item
    # Sends the player's request to equip a backpack item in the specified slot
    # Params: slot - str; item_id - int
    # Returns: None
    def swap_item(self, slot, item_id):
        turn_number = self.__get_current_turn_number()
        self.__get_active_client().swap_item(
            slot, item_id, turn_number, self.__get_current_run_id()
        )

    # Use Item
    # Sends the player's request to consume an item from the player's backpack
    # Params: item_id - int
    # Returns: None
    def use_item(self, item_id):
        turn_number = self.__get_current_turn_number()
        self.__get_active_client().use_item(
            item_id, turn_number, self.__get_current_run_id()
        )

    # Descend Floor
    # Sends the player's cooperative descent request to the server
    # Params: None
    # Returns: None
    def descend_floor(self):
        turn_number = self.__get_current_turn_number()
        self.__get_active_client().descend_floor(
            turn_number, self.__get_current_run_id()
        )

    # Wait Turn
    # Requests to skip the player's action for the current turn.
    # Params: None
    # Returns: None
    def wait_turn(self):
        turn_number = self.__get_current_turn_number()
        self.__get_active_client().wait_turn(turn_number, self.__get_current_run_id())

    # Get Current Run ID
    # Returns the dungeon run currently shown to the player.
    # Params: None
    # Returns: int or None
    def __get_current_run_id(self):
        if self.__game_snapshot is None:
            return None
        return self.__game_snapshot.get("run_id", 1)

    # Get Current Turn Number
    # Returns the turn the player is viewing, if a game has started.
    # Params: None
    # Returns: int or None
    def __get_current_turn_number(self):
        if self.__game_snapshot is None:
            return None
        return self.__game_snapshot["turn_number"]

    # Leave
    # Disconnects the client and stops the server only when locally hosted.
    # Params: None
    # Returns: None
    def leave(self):
        try:
            # Disconnect local client
            if self.__client is not None:
                self.__client.disconnect()
        finally:
            # If server is hosted by local client
            if self.__server is not None:

                # Ensure server thread exists and is started - if not wait for start
                if (
                    self.__server_thread is not None
                    and self.__server_thread.ident is not None
                ):
                    self.__server.wait_for_startup(self.STARTUP_TIMEOUT)

                # Stop server and disconnect clients
                self.__server.stop()

            # Ensure server thread exists and is started - if not wait for execution to finish
            if (
                self.__server_thread is not None
                and self.__server_thread.ident is not None
            ):
                self.__server_thread.join(timeout=self.STARTUP_TIMEOUT)

            # Clear all connections and lobby information
            self.__client = None
            self.__server = None
            self.__server_thread = None
            self.__server_error = None
            self.__address = None
            self.__lobby_info = None
            self.__game_snapshot = None
            self.__closed_run_id = 0
            self.__messages.clear()

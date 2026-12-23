"""
Author: Tony Pescatore
Major: Computer Science
Creation Date: December 16, 2026
Filename: lobby.py
Purpose: Manages multiplayer lobby, players, and game setup for multiplayer
"""

# Imports
import threading
from multiplayer import LobbyPlayer


# Lobby
# Manages players waiting to begin a multiplayer game
class Lobby:

    # Constants
    MIN_PLAYERS = 2
    MAX_PLAYERS = 4

    def __init__(self):
        # Lobby players indexed by player ID
        self.__players = {}

        # ID of the current lobby host
        self.__host_id = None

        # Determines whether the game has started
        self.__game_started = False

        # Protects lobby information
        self.__lock = threading.Lock()

    # Add Player
    # Adds a registered player to the multiplayer lobby.
    # Params:   player_id - int - Assigned client/player ID
    #           player_name - str - nickname
    # Returns: None
    def add_player(self, player_id, player_name):
        with self.__lock:
            # Prevent players from joining active games
            if self.__game_started:
                raise ValueError("Game has already started!")

            # Prevent duplicate player IDs
            if player_id in self.__players:
                raise ValueError("Player is already in the lobby!")

            # Prevent lobby from exceeding player capacity
            if len(self.__players) >= self.MAX_PLAYERS:
                raise ValueError("Multiplayer lobby is full!")

            # Create valid lobby player
            player = LobbyPlayer(player_id, player_name)

            # Add player to lobby
            self.__players[player_id] = player

            # Assign first player as host
            if self.__host_id is None:
                self.__host_id = player_id

    # Remove Player
    # Removes a player from the lobby and reassigns the host if needed
    # Params: player_id - int - ID of player being removed
    # Returns: None
    def remove_player(self, player_id):
        with self.__lock:
            # Remove player if present
            player = self.__players.pop(player_id, None)

            if player is None:
                return

            # Reassign host if needed
            if player_id == self.__host_id:
                self.__host_id = next(
                    iter(self.__players),
                    None,
                )

            # An empty lobby cannot keep a completed or abandoned game locked.
            if not self.__players:
                self.__game_started = False

    # Set Player Class
    # Updates a player's selected character class.
    # Params:   player_id - int - ID of player
    #           player_class - str - Selected character class
    # Returns: None
    def set_player_class(self, player_id, player_class):
        with self.__lock:
            # Block class changes after game starts
            if self.__game_started:
                raise ValueError("Game has already started!")

            # Retrieve player
            player = self.__get_player(player_id)

            # Update selected class
            player.set_player_class(player_class)

    # Set Player Ready
    # Updates a player's ready status.
    # Params:   player_id - int - ID of player
    #           ready - bool - New ready status
    # Returns: None
    def set_player_ready(self, player_id, ready):
        with self.__lock:
            # Block ready changes after game starts
            if self.__game_started:
                raise ValueError("Game has already started!")

            # Retrieve player
            player = self.__get_player(player_id)

            # Update ready status
            player.set_ready(ready)

    # Get Player
    # Gets a lobby player by their assigned ID.
    # Caller must hold the lobby lock.
    # Params: player_id - int - ID of player
    # Returns: LobbyPlayer - Requested player
    def __get_player(self, player_id):
        player = self.__players.get(player_id)

        if player is None:
            raise ValueError("Player is not in the lobby!")

        return player

    # Get Player Info
    # Gets information about an individual lobby player.
    # Params: player_id - int - ID of player
    # Returns: dict - Player information
    def get_player_info(self, player_id):
        with self.__lock:
            player = self.__get_player(player_id)

            return player.get_info()

    # Get Host ID
    # Gets the ID of the current lobby host.
    # Params: None
    # Returns: int or None - Host player ID
    def get_host_id(self):
        with self.__lock:
            return self.__host_id

    # Is Host
    # Determines whether the player is the host.
    # Params: player_id - int - ID of player
    # Returns: bool - Host status
    def is_host(self, player_id):
        with self.__lock:
            if self.__host_id is not None and player_id == self.__host_id:
                return self.__host_id

    # Get Player Count
    # Get the number of players in the lobby.
    # Params: None
    # Returns: int - Number of lobby players
    def get_player_count(self):
        with self.__lock:
            return len(self.__players)

    # Is Full
    # Determines whether the lobby has reached capacity.
    # Params: None
    # Returns: bool - Lobby capacity status
    def is_full(self):
        with self.__lock:
            return len(self.__players) >= self.MAX_PLAYERS

    # Has Game Started
    # Determines whether the multiplayer game has started.
    # Params: None
    # Returns: bool - Game started status
    def has_game_started(self):
        with self.__lock:
            return self.__game_started

    # Can Start Game
    # Determines whether all game start requirements are met. Caller method will lock lobby - avoid deadlock.
    # Params: None
    # Returns: bool - Game start eligibility
    def __can_start_game(self):
        # Prevent starting an active game
        if self.__game_started:
            return False

        # Ensure there is a valid number of players
        if (
            self.MAX_PLAYERS < len(self.__players)
            or len(self.__players) < self.MIN_PLAYERS
        ):
            return False

        # Ensure all players have selected classes and are ready
        return all(
            player.get_player_class() is not None and player.is_ready()
            for player in self.__players.values()
        )

    # Can Start Game
    # Gets the lobby's game start eligibility.
    # Params: None
    # Returns: bool - Game start eligibility
    def can_start_game(self):
        with self.__lock:
            return self.__can_start_game()

    # Validate Start Game
    # Checks that a requesting player is allowed to begin the game - Caller MUST hold lobby lock
    # Params: player_id - int
    # Returns: None
    def __validate_start_game(self, player_id):
        if self.__game_started:
            raise ValueError("Game has already started!")

        self.__get_player(player_id)

        if player_id != self.__host_id:
            raise ValueError("Only the host can start the game!")

        if not self.__can_start_game():
            raise ValueError("Lobby is not ready to start!")

    # Validate Start Game
    # Checks eligibility without marking the lobby as started.
    # Params: player_id - int
    # Returns: None
    def validate_start_game(self, player_id):
        with self.__lock:
            self.__validate_start_game(player_id)

    # Start Game
    # Marks the lobby as started and prevents further modifications.
    # Params: player_id - int - ID of requesting player
    # Returns: None
    def start_game(self, player_id):
        with self.__lock:
            self.__validate_start_game(player_id)
            self.__game_started = True

    # Return To Lobby
    # Reopens the lobby and resets readiness while keeping player identities/classes - run should be verifiably over before call
    # Params: player_id - int - Requesting host ID
    # Returns: None
    def return_to_lobby(self, player_id):
        with self.__lock:
            self.__get_player(player_id)
            if player_id != self.__host_id:
                raise ValueError("Only the host can return the party to the lobby!")

            if not self.__game_started:
                raise ValueError("Game has not started!")

            for player in self.__players.values():
                player.set_ready(False)

            self.__game_started = False

    # Get Info
    # Gets a snapshot of the current lobby state.
    # Params: None
    # Returns: dict - Multiplayer lobby information
    def get_info(self):
        with self.__lock:
            return {
                "host_id": self.__host_id,
                "player_count": len(self.__players),
                "min_players": self.MIN_PLAYERS,
                "max_players": self.MAX_PLAYERS,
                "game_started": self.__game_started,
                "can_start_game": self.__can_start_game(),
                "players": [player.get_info() for player in self.__players.values()],
            }

"""
Author: Tony Pescatore
Major: Computer Science
Creation Date: December 16, 2026
Filename: lobby_player.py
Purpose: Houses information about a player within a multiplayer lobby.
"""


# Lobby Player
# Represents a single player within a multiplayer lobby.
class LobbyPlayer:

    VALID_PLAYER_CLASSES = ("Warrior", "Mage")

    def __init__(self, player_id, player_name):
        self.__player_id = player_id
        self.__player_name = player_name
        self.__player_class = None
        self.__ready = False

    # Get Player ID
    # Gets the player's  ID.
    # Params: None
    # Returns: int - Player ID
    def get_player_id(self):
        return self.__player_id

    # Get Player Name
    # Gets the player's nickname.
    # Params: None
    # Returns: str - Player nickname
    def get_player_name(self):
        return self.__player_name

    # Get Display Name
    # Gets the player's formatted nickname and ID.
    # Params: None
    # Returns: str - Formatted player name
    def get_display_name(self):
        return f"{self.__player_name} ({self.__player_id})"

    # Get Player Class
    # Gets the player's selected character class.
    # Params: None
    # Returns: str or None - Selected character class
    def get_player_class(self):
        return self.__player_class

    # Set Player Class
    # Sets the player's character class and resets their ready status if class is changed
    # Params: player_class - str - Selected character class
    # Returns: None
    def set_player_class(self, player_class):
        # Validate player class
        if player_class not in self.VALID_PLAYER_CLASSES:
            raise ValueError("Invalid player class!")

        # Reset ready status if class changes
        if self.__player_class != player_class:
            self.__player_class = player_class
            self.__ready = False

    # Is Ready
    # Determines whether the player is ready to start.
    # Params: None
    # Returns: bool - Player ready status
    def is_ready(self):
        return self.__ready

    # Set Ready
    # Updates the player's ready status.
    # Params: ready - bool - New ready status
    # Returns: None
    def set_ready(self, ready):
        # Validate ready status
        if not isinstance(ready, bool):
            raise ValueError("Invalid ready status!")

        # Require class selection before becoming ready
        if ready and self.__player_class is None:
            raise ValueError("Player must select a class before becoming ready!")

        self.__ready = ready

    # Get Info
    # Gets a snapshot of the player's lobby information.
    # Params: None
    # Returns: dict - Player information
    def get_info(self):
        return {
            "player_id": self.__player_id,
            "player_name": self.__player_name,
            "player_class": self.__player_class,
            "ready": self.__ready,
        }

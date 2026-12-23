"""
Author: Tony Pescatore
Major:  Computer Science
Creation Date: December 15, 2026
Filename: connected_client.py
Purpose: Houses information about a multiplayer client for use with the server.
"""

# Imports
import socket


# Connected Client
# Represents an individual client connected to the multiplayer server.
class ConnectedClient:

    def __init__(self, client_id, client_socket):
        self.__client_id = client_id
        self.__client_socket = client_socket
        self.__client_name = None
        self.__player_class = None

    # Get Client ID
    # Retrieves the unique ID assigned to the connected client and player entity.
    # Params: None
    # Returns: int - Client ID
    def get_client_id(self):
        return self.__client_id

    # Get Client Socket
    # Retrieves the socket associated with the client's connection.
    # Params: None
    # Returns: socket - Client socket
    def get_client_socket(self):
        return self.__client_socket

    # Get Client Name
    # Retrieves the name selected by the connected client.
    # Params: None
    # Returns: str or None - Client name
    def get_client_name(self):
        return self.__client_name

    # Set Client Name
    # Updates the name associated with the connected client.
    # Params: client_name - str - Name selected by the client
    # Returns: None
    def set_client_name(self, client_name):
        self.__client_name = client_name

    # Get Player Class
    # Retrieves the character class selected by the connected client.
    # Params: None
    # Returns: str or None - Selected character class
    def get_player_class(self):
        return self.__player_class

    # Set Player Class
    # Updates the character class selected by the connected client.
    # Params: player_class - str - Selected character class
    # Returns: None
    def set_player_class(self, player_class):
        self.__player_class = player_class

    # Get Display Name
    # Returns the client's formatted name and assigned ID for use in UI and chat.
    # Params: None
    # Returns: str - Formatted client name and ID
    def get_display_name(self):
        if self.__client_name is None:
            return f"Unregistered Client ({self.__client_id})"

        return f"{self.__client_name} ({self.__client_id})"

    # Is Registered
    # Determines whether the client has registered a name.
    # Params: None
    # Returns: bool - True if the client has registered
    def is_registered(self):
        return self.__client_name is not None

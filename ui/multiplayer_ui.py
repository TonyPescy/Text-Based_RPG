"""
Author: Tony Pescatore
Major: Computer Science
Creation Date: December 16, 2026
Filename: multiplayer_ui.py
Purpose: Houses functions needed for specific multiplayer ui elements.
"""

# Imports
from multiplayer import Session, ProtocolError
from .dungeon_ui import DungeonUI, clear_interactive_screen, is_interactive_terminal


# Multiplayer UI
# Displays multiplayer menus and translates lobby input into session requests.
class MultiplayerUI:

    def __init__(self):
        self.__session = Session()
        self.__dungeon_ui = DungeonUI()

    # Render Menu
    # Generates the main multiplayer menu.
    # Params: None
    # Returns: str
    @staticmethod
    def render_menu():
        return "\n".join(
            [
                "MULTIPLAYER",
                DungeonUI.SUB_SEPARATOR,
                "create [port] - Host a multiplayer lobby",
                "join <server IP> [port] - Join a multiplayer lobby",
                f"Default port: {Session.DEFAULT_PORT}",
                "return - Return to main menu",
                "quit - Exit game",
            ]
        )

    # Render Lobby
    # Shows the server's latest lobby snapshot and the recent chat log.
    # Params: session - Session - Active session
    # Returns: str
    def render_lobby(self, session):
        lobby = session.get_lobby_info()
        lines = [
            self.__dungeon_ui.render_header(),
            "MULTIPLAYER LOBBY",
            f"You: {session.get_display_name()}",
        ]

        if session.get_address() is not None:
            host, port = session.get_address()
            if session.is_hosting():
                lines.append(f"Hosting on port {port}")
                lines.append("LAN guests: join using the host's IPv4 address.")
            else:
                lines.append(f"Server: {host}:{port}")

        lines.append(DungeonUI.SUB_SEPARATOR)
        if lobby is None:
            lines.append("Waiting for lobby information...")
        else:
            lines.append(
                f"Players: {lobby['player_count']}/{lobby['max_players']} "
                f"(minimum {lobby['min_players']})"
            )

            # Display all player IDs, classes, and ready statuses.
            for player in lobby["players"]:
                player_id = player["player_id"]
                player_class = player["player_class"] or "Not selected"
                ready = "READY" if player["ready"] else "NOT READY"
                tags = []
                if player_id == lobby["host_id"]:
                    tags.append("HOST")
                if player_id == session.get_client_id():
                    tags.append("YOU")
                tag = f" [{' / '.join(tags)}]" if tags else ""
                lines.append(
                    f"{player['player_name']} ({player_id}){tag}"
                    f" | {player_class} | {ready}"
                )

            if lobby["game_started"]:
                lines.append("GAME STARTED - Lobby locked.")
                lines.append("Shared dungeon gameplay is not connected yet.")
            elif lobby["can_start_game"]:
                lines.append("Everyone is ready! Waiting for the host to start.")
            else:
                lines.append(
                    "Waiting for at least two players to select classes and ready up."
                )

        lines.extend([DungeonUI.SUB_SEPARATOR, "CHAT / LOBBY LOG"])
        lines.extend(session.get_messages() or ("No messages yet.",))
        lines.extend([DungeonUI.SUB_SEPARATOR, "COMMANDS"])

        if lobby is None or not lobby["game_started"]:
            lines.extend(
                [
                    "class <warrior|mage> - Select class",
                    "ready / unready - Set ready status",
                ]
            )
            if lobby is not None and lobby["host_id"] == session.get_client_id():
                lines.append("start - Start the game (when everyone is ready)")

        lines.extend(
            [
                "chat <message> - Send a message",
                "refresh or Enter - Refresh lobby and chat",
                "leave - Return to multiplayer menu",
                "quit - Exit game",
            ]
        )
        return "\n".join(lines)

    # Read Input
    # Reads a command without a prompt when using redirected input.
    # Params: prompt - str
    # Returns: str
    @staticmethod
    def __read_input(prompt):
        return input(prompt) if is_interactive_terminal() else input()

    # Parse Port
    # Validates an optional user-entered TCP port.
    # Params: port - str
    # Returns: int
    @staticmethod
    def __parse_port(port):
        try:
            port = int(port)
        except ValueError:
            raise ValueError("Port must be an integer from 1 to 65535!") from None
        if not 1 <= port <= 65535:
            raise ValueError("Port must be between 1 and 65535!")
        return port

    # Run
    # Handles the multiplayer menu until the player returns or quits.
    # Params: None
    # Returns: bool - True if the application should exit
    def run(self):
        notice = ""
        try:
            while True:
                clear_interactive_screen()
                print(self.__dungeon_ui.render_header())
                print(self.render_menu())
                if notice:
                    print(notice)
                    notice = ""

                parts = self.__read_input("multiplayer> ").strip().split()
                if not parts:
                    continue

                command = parts[0].lower()
                if command == "return" and len(parts) == 1:
                    return False
                if command == "quit" and len(parts) == 1:
                    return True

                try:
                    if command == "create" and len(parts) in (1, 2):
                        port = (
                            self.__parse_port(parts[1])
                            if len(parts) == 2
                            else Session.DEFAULT_PORT
                        )
                        name = self.__read_input("Nickname: ")
                        self.__session.host_game(name, port)

                    elif command == "join" and len(parts) in (2, 3):
                        port = (
                            self.__parse_port(parts[2])
                            if len(parts) == 3
                            else Session.DEFAULT_PORT
                        )
                        name = self.__read_input("Nickname: ")
                        self.__session.join_game(parts[1], port, name)

                    else:
                        raise ValueError("Invalid multiplayer command!")

                    # Remain in the lobby until the player leaves or quits.
                    quit_game, notice = self.__run_lobby()
                    if quit_game:
                        return True

                except (ValueError, OSError, ProtocolError) as error:
                    notice = f"Error: {error}"

                finally:
                    self.__session.leave()

        finally:
            # Includes EOF and keyboard interrupts.
            self.__session.leave()

    # Run Lobby
    # Renders lobby changes between user inputs and processes lobby commands.
    # Params: None
    # Returns: tuple - Quit status and message for the multiplayer menu
    def __run_lobby(self):
        notice = ""
        while True:
            self.__session.poll_messages()
            if not self.__session.is_connected():
                return False, "Disconnected from server!"

            clear_interactive_screen()
            print(self.render_lobby(self.__session))
            if notice:
                print(notice)
                notice = ""

            # Split only once so chat messages retain capitalization and spacing.
            parts = self.__read_input("lobby> ").strip().split(maxsplit=1)
            command = parts[0].lower() if parts else "refresh"
            argument = parts[1] if len(parts) == 2 else ""

            if command == "leave" and not argument:
                return False, "Left multiplayer lobby."
            if command == "quit" and not argument:
                return True, ""

            if not self.__session.is_connected():
                return False, "Disconnected from server!"

            try:
                if command == "class" and argument.lower() in ("warrior", "mage"):
                    self.__session.select_class(argument.capitalize())

                elif command == "ready" and not argument:
                    self.__session.set_ready(True)

                elif command == "unready" and not argument:
                    self.__session.set_ready(False)

                elif command == "chat" and argument:
                    self.__session.send_chat_message(argument)

                elif command == "start" and not argument:
                    self.__session.start_game()

                elif command == "refresh" and not argument:
                    self.__session.request_lobby_info()

                else:
                    raise ValueError("Invalid lobby command!")

                # The server may answer asynchronously. Give it a short
                # opportunity to reply before redrawing; Enter refreshes again.
                self.__session.poll_messages(timeout=0.3)

            except (ValueError, OSError, ProtocolError) as error:
                notice = f"Error: {error}"

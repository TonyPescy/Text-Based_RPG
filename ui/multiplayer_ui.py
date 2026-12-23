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
from .dungeon_map_renderer import DungeonMapRenderer
from .live_terminal_input import LiveTerminalInput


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
                lines.append("Waiting for shared dungeon information...")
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
                lines.append("start - Start the game (15x15;  when everyone is ready)")
                lines.append("start <width> <height> - Set dungeon dimensions")

        lines.extend(
            [
                "chat <message> - Send a message",
                "refresh or Enter - Manually refresh lobby and chat (automatic updates enabled)",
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

    # Get Screen Context
    # Identifies the current screen and dungeon floor
    # Params: snapshot - dict or None - Current dungeon snapshot
    # Returns: tuple - Screen identifier
    @staticmethod
    def __get_screen_context(snapshot):
        if snapshot is None:
            return ("lobby",)

        return (
            "game over" if snapshot["game_over"] else "dungeon",
            snapshot.get("run_id", 1),
            snapshot["floor_number"],
        )

    # Draw Session Screen
    # Refreshes the connected multiplayer dashboard and any local error message
    # Params:   render - callable - Renders the current lobby or dungeon
    #           notice - str - Local command error
    # Returns: None
    @staticmethod
    def __draw_session_screen(render, notice):
        clear_interactive_screen()
        print(render())
        if notice:
            print(notice)

    # Read Session Input
    # Reads multiplayer commands while also refreshing the UI for incoming messages
    # Params:   prompt - str
    #           render - callable - Renders the current lobby or dungeon
    #           context - tuple - Screen identifier when input began
    #           notice - str - Local command error
    # Returns: str or None - Completed command, or None if the screen changed
    def __read_session_input(self, prompt, render, context, notice):
        # Preserve regular input for redirected files and existing CLI tests
        if not is_interactive_terminal():
            return self.__read_input(prompt)

        # Keep the current command intact while redrawing the dashboard
        command = ""
        with LiveTerminalInput() as keyboard:
            print(prompt, end="", flush=True)

            while True:
                # Process messages already received by the client's receiving thread
                messages = self.__session.poll_messages()

                # Return to the menu immediately if the connection is lost
                if not self.__session.is_connected():
                    print()
                    return None

                if messages:
                    snapshot = self.__session.get_game_snapshot()

                    # Discard unfinished commands when switching screens or floors
                    if self.__get_screen_context(snapshot) != context:
                        print()
                        return None

                    # Redraw shared information without losing the typed command
                    self.__draw_session_screen(render, notice)
                    print(prompt + command, end="", flush=True)

                # Wait briefly for a keystroke, then check for more updates
                key = keyboard.read_key()
                if key is None:
                    continue

                # Enter submits the completed command
                if key in ("\r", "\n"):
                    print()
                    return command

                # Ensure keyboard interrupts and EOF still exit cleanly
                if key == "\x03":
                    raise KeyboardInterrupt
                if key in ("\x04", "\x1a") and not command:
                    raise EOFError

                # Backspace removes the previous character; Ctrl+U clears the line
                if key in ("\x08", "\x7f", "\x15"):
                    if command:
                        command = "" if key == "\x15" else command[:-1]
                        self.__draw_session_screen(render, notice)
                        print(prompt + command, end="", flush=True)

                elif key.isprintable():
                    command += key
                    print(key, end="", flush=True)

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

            # Transition to dungeon UI when game information is received
            if self.__session.get_game_snapshot() is not None:
                result = self.__run_dungeon()
                # A completed run may return the whole party to this same lobby.
                if result is None:
                    continue
                return result

            # Render the lobby and read commands while listening for server updates
            render = lambda: self.render_lobby(self.__session)
            self.__draw_session_screen(render, notice)
            line = self.__read_session_input("lobby> ", render, ("lobby",), notice)
            if line is None:
                continue
            notice = ""

            # Split only once so chat messages retain capitalization and spacing.
            parts = line.strip().split(maxsplit=1)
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

                elif command == "start":
                    # Retrieve dungeon dimensions
                    dimensions = argument.split()

                    # Start with default dimensions
                    if not dimensions:
                        self.__session.start_game()

                    # Start with custom dimensions
                    elif len(dimensions) == 2:
                        try:
                            width = int(dimensions[0])
                            height = int(dimensions[1])
                        except ValueError:
                            raise ValueError(
                                "Dungeon dimensions must be integers!"
                            ) from None

                        self.__session.start_game(width, height)

                    # Invalid number of arguments
                    else:
                        raise ValueError("Use start or start <width> <height>!")

                elif command == "refresh" and not argument:
                    self.__session.request_lobby_info()

                else:
                    raise ValueError("Invalid lobby command!")

                # Redirected input still waits briefly for the server's response
                if not is_interactive_terminal():
                    self.__session.poll_messages(timeout=0.3)

            except (ValueError, OSError, ProtocolError) as error:
                notice = f"Error: {error}"

    # Render Dungeon Map
    # Draws the server's dungeon snapshot, centered on the local player.
    # Params:   snapshot - dict
    #           player_id - int
    #           full_map - bool
    # Returns: str
    @staticmethod
    def render_dungeon_map(snapshot, player_id, full_map=False):
        width, height = snapshot["width"], snapshot["height"]
        players = set(snapshot["player_ids"])
        entities = {
            tuple(entity["position"]): entity for entity in snapshot["entities"]
        }
        loot = {tuple(entry["position"]) for entry in snapshot["loot"]}
        entrance, exit_position = tuple(snapshot["entrance"]), tuple(snapshot["exit"])
        renderer = DungeonMapRenderer
        local_player = next(
            (entity for entity in snapshot["entities"] if entity["id"] == player_id),
            None,
        )

        # A defeated player can follow the surviving party after floor transitions.
        if local_player is None or not local_player["alive"]:
            local_player = next(
                (
                    entity
                    for entity in snapshot["entities"]
                    if entity["id"] in players and entity["alive"]
                ),
                local_player,
            )

        # Restrict the viewport to 11x11 tiles when the full map is not requested.
        if not full_map and local_player is not None:
            x, y = local_player["position"]
            left = max(0, min(x - 5, width - 11))
            top = max(0, min(y - 5, height - 11))
            right, bottom = min(width, left + 11), min(height, top + 11)
        else:
            left, top, right, bottom = 0, 0, width, height

        # Allow multi-digit player IDs without misaligning the map.
        cell_width = max(2, *(len(str(pid)) for pid in players))
        spacing = renderer.TILE_SPACING
        lines = ["   " + spacing.join(f"{x:>{cell_width}}" for x in range(left, right))]
        for y in range(top, bottom):
            cells = []
            for x in range(left, right):
                position = (x, y)
                entity = entities.get(position)
                if entity is not None:
                    if not entity["alive"]:
                        symbol = renderer.DEAD_SYMBOL
                    elif entity["id"] in players:
                        symbol = str(entity["id"])
                    else:
                        symbol = renderer.ENTITY_SYMBOLS.get(
                            entity["type"].lower(), renderer.UNKNOWN_SYMBOL
                        )
                elif position == entrance:
                    symbol = renderer.ENTRANCE_SYMBOL
                elif position == exit_position:
                    symbol = renderer.EXIT_SYMBOL
                elif position in loot:
                    symbol = renderer.LOOT_SYMBOL
                else:
                    symbol = renderer.TERRAIN_SYMBOLS.get(
                        snapshot["terrain"][y][x].lower(), renderer.UNKNOWN_SYMBOL
                    )
                cells.append(f"{symbol:>{cell_width}}")
            lines.append(f"{y:>2} " + spacing.join(cells))
        return "\n".join(lines)

    # Format Item
    # Displays an item's ID, rarity, slot, and actual effects.
    # Params: item - dict
    # Returns: str
    @staticmethod
    def __format_item(item):
        name = f"[{item['item_id']}] {item['name']} ({item['rarity']})"
        if item.get("slot"):
            effects = ", ".join(
                f"{stat} {value}" for stat, value in item.get("effects", {}).items()
            )
            return f"{item['slot']}: {name}" + (f" | {effects}" if effects else "")

        effects = []
        for label, key in (
            ("Instant", "instant_effects"),
            ("Buff", "over_time_effects"),
        ):
            values = [
                f"{stat} {int(value):+d}{'%' if group == 'Percent_modifiers' else ''}"
                for group, modifiers in item.get(key, {}).items()
                for stat, value in modifiers.items()
            ]
            if values:
                duration = (
                    f" ({item['duration']} turns)" if key == "over_time_effects" else ""
                )
                effects.append(f"{label}: {', '.join(values)}{duration}")

        return name + " | Consumable" + (" | " + " | ".join(effects) if effects else "")

    # Render Game Over
    # Summarizes the ended run and presents the available next steps.
    # Params:   session - Session
    #           snapshot - dict - Completed run information
    # Returns: str
    def render_game_over(self, session, snapshot):
        lobby = session.get_lobby_info()
        is_host = (
            isinstance(lobby, dict) and lobby["host_id"] == session.get_client_id()
        )
        lines = [
            self.__dungeon_ui.render_header(),
            "GAME OVER - PARTY DEFEATED",
            "All remaining adventurers have fallen.",
            DungeonUI.SUB_SEPARATOR,
            f"Run: {snapshot.get('run_id', 1)}",
            f"Floor reached: {snapshot['floor_number']}",
            f"Turns completed: {max(0, snapshot['turn_number'] - 1)}",
            f"Enemies defeated: {snapshot.get('enemies_defeated', 0)}",
            f"Original party size: {len(snapshot['players'])}",
            DungeonUI.SUB_SEPARATOR,
            "PARTY",
        ]

        for player in snapshot["players"]:
            status = "Defeated" if player["connected"] else "Disconnected"
            lines.append(f"{player['player_name']} ({player['player_id']}) | {status}")

        lines.extend([DungeonUI.SUB_SEPARATOR, "ACTION LOG"])
        lines.extend(
            [f"Turn {turn}: {message}" for turn, message in snapshot["action_log"]]
            or ["No actions yet."]
        )
        lines.extend([DungeonUI.SUB_SEPARATOR, "CHAT"])
        lines.extend(session.get_messages() or ("No messages yet.",))
        lines.extend([DungeonUI.SUB_SEPARATOR, "COMMANDS"])

        if is_host:
            lines.append(
                "restart (or lobby) - Return everyone to the lobby and ready up again"
            )
        else:
            lines.append("Waiting for the host to return the party to the lobby.")

        lines.extend(
            [
                "chat <message> - Send a message",
                "refresh or Enter - Manually refresh party status (automatic updates enabled)",
                "leave - Disconnect | quit - Exit game",
            ]
        )
        return "\n".join(lines)

    # Render Dungeon
    # Displays the shared map, local character HUD, party and action log.
    # Params:   session - Session
    #           full_map - bool
    # Returns: str
    def render_dungeon(self, session, full_map=False):
        snapshot = session.get_game_snapshot()
        if snapshot is None:
            return "Waiting for shared dungeon information..."

        if snapshot["game_over"]:
            return self.render_game_over(session, snapshot)

        player_id = session.get_client_id()
        entities = {entity["id"]: entity for entity in snapshot["entities"]}
        player = entities.get(player_id)
        pending_players = snapshot["pending_player_ids"]
        acted_players = snapshot["acted_player_ids"]
        exit_ready_players = snapshot.get("exit_ready_player_ids", [])
        descending_players = snapshot.get("descending_player_ids", [])
        active_players = set(pending_players) | set(acted_players)
        lines = [
            self.__dungeon_ui.render_header(),
            "MULTIPLAYER DUNGEON",
            f"Floor: {snapshot['floor_number']} | Turn: {snapshot['turn_number']}",
            f"You: {session.get_display_name()}",
            DungeonUI.SUB_SEPARATOR,
            self.render_dungeon_map(snapshot, player_id, full_map),
            "Numbers = player IDs | G = Goblin | S = Skeleton | O = Ogre",
            "# = Wall | . = Floor | ~ = Water | T = Forest | $ = Loot",
            "< = Entrance | > = Exit | X = Dead",
            DungeonUI.SUB_SEPARATOR,
        ]

        # Display whether the local player can still act
        if player is None or not player["alive"]:
            lines.append("You are defeated - Spectating the remaining party.")
        elif player_id in descending_players:
            lines.append("Ready to descend - Waiting for party members.")
        elif player_id in pending_players:
            lines.append("YOUR TURN - Choose an action.")
        elif player_id in acted_players:
            lines.append("Action complete - Waiting for party members.")
        else:
            lines.append("You cannot act this turn.")

        # Show the exit area and the party's progress towards unanimous descent.
        if active_players:
            lines.append(
                f"Exit: {tuple(snapshot['exit'])} | "
                f"Nearby: {len(exit_ready_players)}/{len(active_players)} | "
                f"Ready to descend: {len(descending_players)}/{len(active_players)}"
            )
            lines.append(
                f"Gather within {snapshot.get('exit_range', 3)} walkable tiles of the exit."
            )
            if active_players.issubset(exit_ready_players):
                if set(acted_players) - set(descending_players):
                    lines.append("Descend together next turn.")
                else:
                    lines.append("Everyone is near the exit! All players: descend.")

        if player is not None:
            health, max_health = player["health"], player["max_health"]
            lines.append(
                f"{player['name']} ({player_id}) - {player['type'].capitalize()}"
            )
            lines.append(
                f"HP: {health}/{max_health} "
                + self.__dungeon_ui.generate_stat_bar(health, max_health)
            )
            if "mana" in player:
                mana, max_mana = player["mana"], player["max_mana"]
                lines.append(
                    f"MP: {mana}/{max_mana} "
                    + self.__dungeon_ui.generate_stat_bar(mana, max_mana)
                )
            lines.append(
                f"Attack: {player['attack']} | Defence: {player['defence']} "
                f"| Speed: {player['speed']}"
            )
            for item in player["inventory"]:
                if item["item_id"] > 0:
                    lines.append(self.__format_item(item))
                else:
                    lines.append(f"{item['slot']}: {item['name']} ({item['rarity']})")

            lines.append(f"Backpack: ({len(player['backpack'])} items)")
            lines.extend(
                [self.__format_item(item) for item in player["backpack"]] or ["Empty"]
            )

            # Only items on the local player's tile are available for pickup.
            lines.append("Loot on your tile: ")
            items = [
                item
                for tile in snapshot["loot"]
                if tile["position"] == player["position"]
                for item in tile["items"]
            ]
            lines.extend([self.__format_item(item) for item in items] or ["None"])
            modifiers = [
                f"{stat}: {value:+g}{'%' if group == 'Percent_modifiers' else ''}"
                for group, values in player["active_modifiers"].items()
                for stat, value in values.items()
            ]
            lines.append("Modifiers: " + (", ".join(modifiers) or "None"))
            lines.append("Buffs: " + (", ".join(player["buffs"]) or "None"))

            # Display the movement options calculated by the server
            lines.append("Available movement positions:")
            positions = player.get("available_moves", [])
            if not positions:
                lines.append("None")
            else:
                for index in range(0, len(positions), DungeonUI.POSITIONS_PER_LINE):
                    row = positions[index : index + DungeonUI.POSITIONS_PER_LINE]
                    lines.append(" ".join(str(tuple(position)) for position in row))

            # Display valid combat targets with IDs, positions, and current health
            if player_id in pending_players:
                lines.append("Available attack targets:")
                targets = player["available_attacks"]
                if not targets:
                    lines.append("None")
                for target_id in targets:
                    target = entities[target_id]
                    lines.append(
                        f"{target['name']} ({target_id}) | "
                        f"Position: {tuple(target['position'])} | "
                        f"HP: {target['health']:g}/{target['max_health']:g} | "
                        f"State: {target['state']}"
                    )

                # Display the Mage's spells with their mana costs and valid targets
                if player["available_spells"]:
                    lines.append("Available spell targets:")
                    for spell_name, spell in player["available_spells"].items():
                        lines.append(f"{spell_name} ({spell['mana_cost']} MP):")
                        if player["mana"] < spell["mana_cost"]:
                            lines.append("  Not enough mana")
                        elif not spell["targets"]:
                            lines.append("  None")
                        for target_id in spell["targets"]:
                            target = entities[target_id]
                            lines.append(
                                f"  {target['name']} ({target_id}) | "
                                f"Position: {tuple(target['position'])} | "
                                f"HP: {target['health']:g}/{target['max_health']:g}"
                                + (
                                    f" | State: {target['state']}"
                                    if "state" in target
                                    else ""
                                )
                            )

        lines.extend([DungeonUI.SUB_SEPARATOR, "PARTY"])
        for member in snapshot["players"]:
            member_id = member["player_id"]
            entity = entities.get(member_id)
            name = f"{member['player_name']} ({member_id})"
            if member_id == player_id:
                name += " [YOU]"
            if not member["connected"]:
                lines.append(f"{name} | Disconnected")
            elif entity is not None:
                if member_id in descending_players:
                    turn_status = "Ready to descend"
                elif member_id in pending_players:
                    turn_status = "Pending"
                elif member_id in acted_players:
                    turn_status = "Acted"
                else:
                    turn_status = "Unable to act"

                lines.append(
                    f"{name} | {entity['type'].capitalize()} | "
                    f"HP: {entity['health']}/{entity['max_health']} "
                    f"| Position: {tuple(entity['position'])} | {turn_status}"
                    + (" | Near exit" if member_id in exit_ready_players else "")
                )
            else:
                # Defeated players are not transferred to later floors.
                lines.append(f"{name} | Defeated - Spectating")

        lines.extend([DungeonUI.SUB_SEPARATOR, "ACTION LOG"])
        lines.extend(
            [f"Turn {turn}: {message}" for turn, message in snapshot["action_log"]]
            or ["No actions yet."]
        )
        lines.extend([DungeonUI.SUB_SEPARATOR, "CHAT"])
        lines.extend(session.get_messages() or ("No messages yet.",))
        lines.extend(
            [
                DungeonUI.SUB_SEPARATOR,
                "move <x> <y> - Move your character",
                "attack <target_id> - Attack an enemy",
            ]
        )
        if player is not None and player["type"].lower() == "mage":
            lines.append("cast <target_id> <spell> - Cast a spell")

        lines.extend(
            [
                "pickup <item_id> - Pick up loot on your tile",
                "drop <item_id> - Drop an item from your backpack",
                "swap <slot> <item_id> - Equip a backpack item",
                "use <item_id> - Use a consumable",
                "inventory - View your equipment, backpack, and local loot",
                "descend (or next floor) - Descend together when everyone is near the exit",
                "wait - Skip your action this turn",
                "map - Toggle full map / local viewport",
                "refresh or Enter - Manually refresh dungeon and chat (auto-updates are active)",
                "chat <message> - Send a message",
                "leave - Return to multiplayer menu | quit - Exit game",
                "Enemies act after all living players finish their actions.",
            ]
        )
        return "\n".join(lines)

    # Run Dungeon
    # Renders the latest server snapshot between multiplayer commands.
    # Params: None
    # Returns: tuple - Quit status and message, or None to return to this lobby
    def __run_dungeon(self):
        full_map = False
        notice = ""
        entered_dungeon = self.__session.get_game_snapshot() is not None
        while True:
            self.__session.poll_messages()
            if not self.__session.is_connected():
                return False, "Disconnected from server!"

            snapshot = self.__session.get_game_snapshot()
            if snapshot is None and entered_dungeon:
                return None
            if snapshot is not None:
                entered_dungeon = True

            # Render the dungeon and read commands while listening for server updates
            render = lambda: self.render_dungeon(self.__session, full_map)
            self.__draw_session_screen(render, notice)
            game_over = snapshot is not None and snapshot["game_over"]
            prompt = "game over> " if game_over else "dungeon> "
            line = self.__read_session_input(
                prompt, render, self.__get_screen_context(snapshot), notice
            )
            if line is None:
                continue
            notice = ""

            parts = line.strip().split(maxsplit=1)
            command = parts[0].lower() if parts else "refresh"
            argument = parts[1] if len(parts) == 2 else ""

            if command == "leave" and not argument:
                return False, "Left multiplayer dungeon."
            if command == "quit" and not argument:
                return True, ""

            if not self.__session.is_connected():
                return False, "Disconnected from server!"

            try:
                if command in ("restart", "lobby") and not argument:
                    if not game_over:
                        raise ValueError(
                            "Cannot restart while the party is still alive!"
                        )
                    self.__session.return_to_lobby()

                elif game_over:
                    if command == "chat" and argument:
                        self.__session.send_chat_message(argument)
                    elif command == "refresh" and not argument:
                        self.__session.request_game_state()
                    else:
                        raise ValueError(
                            "Game over! Wait for the host to restart or leave."
                        )

                elif command == "map" and not argument:
                    full_map = not full_map
                    continue
                elif command == "chat" and argument:
                    self.__session.send_chat_message(argument)
                elif command == "move":
                    # Get and validate the destination coordinates
                    coordinates = argument.split()
                    if len(coordinates) != 2:
                        raise ValueError("Use move <x> <y>!")

                    try:
                        x = int(coordinates[0])
                        y = int(coordinates[1])
                    except ValueError:
                        raise ValueError(
                            "Dungeon coordinates must be integers!"
                        ) from None

                    self.__session.move_player(x, y)

                elif command == "attack":
                    arguments = argument.split()
                    if len(arguments) != 1:
                        raise ValueError("Use attack <target_id>!")
                    try:
                        target_id = int(arguments[0])
                    except ValueError:
                        raise ValueError("Target ID must be an integer!") from None

                    self.__session.attack_entity(target_id)

                elif command == "cast":
                    arguments = argument.split()
                    if len(arguments) != 2:
                        raise ValueError("Use cast <target_id> <spell>!")
                    try:
                        target_id = int(arguments[0])
                    except ValueError:
                        raise ValueError("Target ID must be an integer!") from None

                    self.__session.cast_spell(target_id, arguments[1])

                elif command in ("pickup", "drop", "use", "swap"):
                    arguments = argument.split()
                    expected = 2 if command == "swap" else 1
                    if len(arguments) != expected:
                        usage = "<slot> <item_id>" if command == "swap" else "<item_id>"
                        raise ValueError(f"Use {command} {usage}!")

                    try:
                        item_id = int(arguments[-1])
                    except ValueError:
                        raise ValueError("Item ID must be an integer!") from None

                    if command == "pickup":
                        self.__session.pickup_item(item_id)
                    elif command == "drop":
                        self.__session.drop_item(item_id)
                    elif command == "swap":
                        self.__session.swap_item(arguments[0], item_id)
                    else:
                        self.__session.use_item(item_id)

                elif command == "inventory" and not argument:
                    # Inventory is already included in the dashboard.
                    continue

                elif (command == "descend" and not argument) or (
                    command == "next" and argument.lower() == "floor"
                ):
                    self.__session.descend_floor()

                elif command == "wait" and not argument:
                    self.__session.wait_turn()

                elif command == "refresh" and not argument:
                    self.__session.request_game_state()
                else:
                    raise ValueError("Invalid dungeon command!")

                if not is_interactive_terminal():
                    self.__session.poll_messages(timeout=0.3)
            except (ValueError, OSError, ProtocolError) as error:
                notice = f"Error: {error}"

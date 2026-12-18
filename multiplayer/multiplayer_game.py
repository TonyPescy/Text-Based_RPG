"""
Author: Tony Pescatore
Major: Computer Science
Creation Date: December 17, 2026
Filename: multiplayer_game.py
Purpose: Manages the server multiplayer dungeon
"""


# Multiplayer Game
# Owns the shared GameState. The server syncs access using its lobby lock.
class MultiplayerGame:

    # Constants
    DEFAULT_WIDTH = 15
    DEFAULT_HEIGHT = 15

    def __init__(self, width, height, lobby_players):
        # Import lazily to avoid the game/UI/multiplayer package import cycle. - Fix later
        from game.game_state import GameState
        from commands import CommandManager

        self.__game_state = GameState()
        self.__command_manager = CommandManager()
        self.__player_names = {
            player["player_id"]: player["player_name"] for player in lobby_players
        }
        self.__connected_players = set(self.__player_names)
        self.__revision = 1
        self.__players_acted = set()

        # Match each player's entity ID to client ID.
        player_classes = {
            player["player_id"]: player["player_class"] for player in lobby_players
        }
        self.__game_state.create_multiplayer_game(width, height, player_classes)

    # Execute Game Command
    # Validates the requested game action and executes it for the connected player.
    # Params:   player_id - int - ID assigned by the server
    #           message - dict - Received game command
    # Returns: None
    def execute_game_command(self, player_id, message):
        # Ensure the requesting player is connected and alive
        if type(player_id) is not int or player_id not in self.__connected_players:
            raise ValueError("Player is not connected!")

        if player_id not in self.__game_state.get_living_player_ids():
            raise ValueError("Player is not alive!")

        # Only allow supported gameplay commands and their expected fields
        if message.get("command") == "move":
            if set(message) != {"type", "command", "x", "y", "turn_number"}:
                raise ValueError("Invalid move command!")

        elif message.get("command") == "wait":
            if set(message) != {"type", "command", "turn_number"}:
                raise ValueError("Invalid wait command!")

        else:
            raise ValueError("Unknown game command!")

        # Reject requests submitted for a different turn
        current_turn = self.__game_state.get_game_state_info()[0]
        if (
            type(message["turn_number"]) is not int
            or message["turn_number"] != current_turn
        ):
            raise ValueError("Turn has changed! Refresh before acting.")

        # Each living player can perform only one successful action per turn
        if player_id in self.__players_acted:
            raise ValueError("You have already acted this turn!")

        # Execute the action
        if message["command"] == "move":
            self.__move_player(player_id, message["x"], message["y"])
        else:
            # Waiting consumes the action without moving the player
            self.__game_state.record_action(
                f"{self.__player_names[player_id]} ({player_id}) waited."
            )

        # Invalid commands never reach this point
        self.__players_acted.add(player_id)
        self.__complete_turn_if_ready()

        # Update revision once for the entire successful action
        self.__revision += 1

    # Get Active Player IDs
    # Gets connected, living players eligible to participate in a turn.
    # Params: None
    # Returns: set - Active player IDs
    def __get_active_player_ids(self):
        return self.__connected_players.intersection(
            self.__game_state.get_living_player_ids()
        )

    # Complete Turn If Ready
    # Advances the shared turn when all remaining living players have acted - Caller must have the lock
    # Params: None
    # Returns: None
    def __complete_turn_if_ready(self):
        active_players = self.__get_active_player_ids()

        # Do not advance an empty party or a turn with players still waiting to act
        if not active_players or not active_players.issubset(self.__players_acted):
            return

        # Process entity timers once per completed turn, not once per player
        # Enemy AI will be integrated in a separate update.
        entities_to_remove = self.__game_state.process_tick_for_all_entities()
        for entity_id in entities_to_remove:
            self.__game_state.remove_defeated_entity(entity_id)

        self.__game_state.advance_turn()

        # Begin the next turn with a fresh action for every living player
        self.__players_acted.clear()

    # Move Player
    # Validates movement using the same rules as the single-player CLI.
    # Params:   player_id - int
    #           x/y - ints - Target grid position
    # Returns: None
    def __move_player(self, player_id, x, y):
        # Validate destination coordinates before accessing the grid
        if type(x) is not int or type(y) is not int:
            raise ValueError("Dungeon coordinates must be integers!")

        if not self.__game_state.is_valid_grid_position(x, y):
            raise ValueError("Target exceeds current grid bounds!")

        elif self.__game_state.is_grid_tile_occupied(x, y):
            raise ValueError(f"Entity is already present at ({x}, {y})!")

        elif not self.__game_state.is_tile_passable(x, y):
            raise ValueError(f"Target tile ({x}, {y}) is impassable!")

        # Check movement range using the player's current speed and pathfinding
        player_info = self.__game_state.get_player_info(player_id)

        if not self.__game_state.is_within_range(
            player_info.position[0],
            player_info.position[1],
            x,
            y,
            player_info.speed,
        ):
            raise ValueError(f"Target ({x}, {y}) is out of player's range!")

        # Execute the existing MoveCommand through CommandManager
        from commands import MoveCommand

        command = MoveCommand(self.__game_state, player_id, x, y)
        self.__command_manager.execute_command(command)

        # Multiplayer undo/redo is not supported; do not retain an unbounded history
        self.__command_manager.clear_history()

    # Remove Player
    # Removes a disconnected player's entity while retaining their reserved ID.
    # Params: player_id - int - Disconnected player ID
    # Returns: bool - Whether the player was removed
    def remove_player(self, player_id):
        if player_id not in self.__connected_players:
            return False

        self.__connected_players.remove(player_id)
        self.__game_state.remove_entity_from_game(player_id)
        self.__game_state.mark_as_unsaved()

        # A disconnected player must not block everyone else's next turn
        self.__players_acted.discard(player_id)
        self.__complete_turn_if_ready()

        self.__revision += 1
        return True

    # Get Item Info
    # Converts an item information object into a new JSON-compatible dictionary.
    # Params: item - EquipmentInfo or ConsumableInfo
    # Returns: dict
    @staticmethod
    def __get_item_info(item):
        return {
            "item_id": item.item_id,
            "name": item.name,
            "rarity": item.rarity,
            "slot": getattr(item, "slot", None),
        }

    # Get Snapshot
    # Creates a detached, JSON-compatible view of the current dungeon.
    # Params: None
    # Returns: dict - Game snapshot, not the real GameState object
    def get_snapshot(self):
        game_state = self.__game_state
        floor = game_state.get_current_floor_info()
        player_ids = game_state.get_player_ids()
        living_ids = game_state.get_living_player_ids()
        active_players = self.__get_active_player_ids()
        pending_players = active_players - self.__players_acted

        # Preserve the original terrain independently of occupants and loot.
        terrain = []
        loot = []
        for y in range(floor.height):
            row = []
            for x in range(floor.width):
                tile = game_state.get_game_tile_info(x, y)
                row.append(tile.tile_type)
                if tile.item_list:
                    loot.append(
                        {
                            "position": [x, y],
                            "items": [
                                self.__get_item_info(item) for item in tile.item_list
                            ],
                        }
                    )
            terrain.append(row)

        # Include the stats needed by each player's dashboard.
        entities = []
        for info in game_state.get_all_entities_info():
            buffs = [dict(buff) for buff in info.temp_buffs]
            entry = {
                "id": info.id,
                "type": info.e_type,
                "name": self.__player_names.get(info.id, info.e_type.capitalize()),
                "position": list(info.position),
                "health": info.health,
                "max_health": info.max_health,
                "attack": info.attack,
                "defence": info.defence,
                "speed": info.speed,
                "alive": info.health > 0
                and not any(buff.get("Name") == "Dead" for buff in buffs),
                "inventory": [self.__get_item_info(item) for item in info.inventory],
                "backpack": [self.__get_item_info(item) for item in info.backpack],
                "active_modifiers": {
                    group: dict(modifiers) for group, modifiers in info.active_modifiers
                },
                "buffs": [buff["Name"] for buff in buffs],
            }
            if hasattr(info, "mana"):
                entry["mana"] = info.mana
                entry["max_mana"] = info.max_mana
                entry["spell_power"] = info.spell_power

            # Provide the existing movement hints for player entities only
            if info.id in player_ids:
                if info.id in pending_players:
                    entry["available_moves"] = [
                        list(position)
                        for position in game_state.get_available_movement_positions(
                            info.id
                        )
                    ]
                else:
                    entry["available_moves"] = []

            entities.append(entry)

        # Retain disconnected party members in the roster, not on the grid.
        players = [
            {
                "player_id": player_id,
                "player_name": self.__player_names[player_id],
                "connected": player_id in self.__connected_players,
            }
            for player_id in player_ids
        ]

        return {
            "revision": self.__revision,
            "floor_number": floor.floor_number,
            "turn_number": game_state.get_game_state_info()[0],
            "acted_player_ids": sorted(active_players & self.__players_acted),
            "pending_player_ids": sorted(pending_players),
            "width": floor.width,
            "height": floor.height,
            "entrance": list(floor.entrance),
            "exit": list(floor.exit),
            "terrain": terrain,
            "loot": loot,
            "entities": entities,
            "players": players,
            "player_ids": list(player_ids),
            "living_player_ids": list(living_ids),
            "game_over": game_state.is_game_over(),
            "action_log": [list(entry) for entry in game_state.get_action_log()],
        }

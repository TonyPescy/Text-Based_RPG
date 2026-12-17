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

        self.__game_state = GameState()
        self.__player_names = {
            player["player_id"]: player["player_name"] for player in lobby_players
        }
        self.__connected_players = set(self.__player_names)
        self.__revision = 1

        # Match each player's entity ID to client ID.
        player_classes = {
            player["player_id"]: player["player_class"] for player in lobby_players
        }
        self.__game_state.create_multiplayer_game(width, height, player_classes)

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

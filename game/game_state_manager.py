"""
Author: Tony Pescatore
Major:  Computer Science
Creation Date: October 12, 2026
Due Date: Multiple Due Dates
Course: CPSC 520
Professor: Dr. Schwesinger
Assignment: Text Based RPG
Filename: game_state_manager.py
Purpose: Handles momento/save handling and validation.
"""

# Imports
import copy
import json
import os
import tempfile
from .game_state import GameState
from grids import Tile, Grid
from entities import Entity, Mage
from domain_library import AttackTypes
from equipment import equipment
from enum import Enum
from commands.command import Command
from commands.command_manager import CommandManager
from dungeons import DungeonFloor
from ui import ActionLog


# Game State Manager Class
class GameStateManager:

    # Initialize the GameStateManager
    def __init__(self):
        self.__save_directory = "save_files"
        os.makedirs(self.__save_directory, exist_ok=True)

    # Create Filepath
    # Creates and returns filepath based on filename given
    # Params: filename - string - name of file in path
    # Returns: filepath - string - path to given file
    def create_filepath(self, filename):
        # Add json extension if needed
        if not filename.endswith(".json"):
            # Add it
            filename += ".json"
        # Create and return full file path
        return os.path.join(self.__save_directory, filename)

    # Save Game
    # Saves the current game state to a file
    # Params: game_state - GameState - Current game state
    #         filename - str - Name of save file
    #         command_manager - CommandManager - Command manager
    # Returns: None
    def save_game(self, game_state, filename, command_manager):

        # Create a snapshot including command history
        memento = game_state.create_memento(
            command_manager,
            include_command_history=True,
        )

        # Convert the memento into JSON-compatible data
        save_data = self.memento_to_data(memento)

        # Mark the serialized game state as saved
        save_data["game_state"]["is_saved"] = True

        # Validate the data before saving
        self.validate_save_data(save_data)

        # Create file path
        file_path = self.create_filepath(filename)

        # Write the save data to the file
        self.write_save_file(save_data, file_path)

        # Mark game as saved after successful write
        game_state.mark_as_saved()

    # Load Game
    # Loads a saved game state from a file and restores it
    # Params: game_state - GameState - Current game state
    #         filename - str - Name of save file
    #         command_manager - CommandManager - Command manager
    # Returns: None
    def load_game(self, game_state, filename, command_manager):

        # Get file path
        file_path = self.create_filepath(filename)

        # Read the save file
        save_data = self.read_save_file(file_path)

        # Validate the saved data
        self.validate_save_data(save_data)

        # Reconstruct the GameState Memento
        memento = self.data_to_memento(save_data)

        # Restore game state and command history
        game_state.restore(
            memento,
            command_manager,
            self,
            restore_command_history=True,
        )

        # Mark game as saved
        game_state.mark_as_saved()

    # Validate Save Data
    # Validates the structure of saved game data
    # Params: save_data - dict - Saved game data
    # Returns: None
    def validate_save_data(self, save_data):

        # Validate save data type
        if not isinstance(save_data, dict):
            raise ValueError("Save data must be a dictionary!")

        # Required top-level fields
        required_fields = (
            "game_state",
            "command_manager",
            "dungeon_floor",
            "grid",
            "entities",
        )

        # Verify required fields exist
        for field in required_fields:
            if field not in save_data:
                raise ValueError(f"Missing save data field: {field}")

        # Get general game state data
        game_data = save_data["game_state"]

        if not isinstance(game_data, dict):
            raise ValueError("Invalid game state data!")

        # Required game state fields
        required_game_fields = (
            "turn_number",
            "entity_ids_issued",
            "item_ids_issued",
            "map_created",
            "is_saved",
        )

        for field in required_game_fields:
            if field not in game_data:
                raise ValueError(f"Missing game state field: {field}")

        # Validate numeric game state fields
        for field in (
            "turn_number",
            "entity_ids_issued",
            "item_ids_issued",
        ):
            if type(game_data[field]) is not int:
                raise ValueError(f"Invalid value for {field}!")

        if game_data["turn_number"] < 1:
            raise ValueError("Invalid turn number!")

        if game_data["entity_ids_issued"] < 1:
            raise ValueError("Invalid entity ID counter!")

        if game_data["item_ids_issued"] < 0:
            raise ValueError("Invalid item ID counter!")

        # Validate boolean fields
        for field in ("map_created", "is_saved"):
            if not isinstance(game_data[field], bool):
                raise ValueError(f"Invalid value for {field}!")

        # Validate entity data
        if not isinstance(save_data["entities"], list):
            raise ValueError("Invalid entity data!")

        # Older saves do not contain a party roster and remain single-player.
        player_ids = game_data.get("player_ids", [1])
        if (
            not isinstance(player_ids, list)
            or not 1 <= len(player_ids) <= GameState.MAX_PARTY_SIZE
            or any(
                type(player_id) is not int or player_id < 1 for player_id in player_ids
            )
            or len(set(player_ids)) != len(player_ids)
            or (len(player_ids) == 1 and player_ids != [1])
            or (len(player_ids) > 1 and save_data["dungeon_floor"] is None)
        ):
            raise ValueError("Invalid player IDs!")

        # Validate optional initiative data (older saves start with zero points).
        points = game_data.get("enemy_action_points", [])
        if not isinstance(points, list):
            raise ValueError("Invalid enemy action points!")
        seen = set()
        entity_ids = {
            entry.get("id")
            for entry in save_data["entities"]
            if isinstance(entry, dict)
        }
        for pair in points:
            if (
                not isinstance(pair, list)
                or len(pair) != 2
                or type(pair[0]) is not int
                or type(pair[1]) is not int
                or pair[0] < 1
                or pair[0] in player_ids
                or pair[0] not in entity_ids
                or pair[0] in seen
                or pair[1] < 0
            ):
                raise ValueError("Invalid enemy action points!")
            seen.add(pair[0])

        defeated = game_data.get("enemies_defeated", 0)
        if type(defeated) is not int or defeated < 0:
            raise ValueError("Invalid enemies defeated!")
        entries = game_data.get("action_log", [])
        if not isinstance(entries, list) or any(
            not isinstance(entry, list) for entry in entries
        ):
            raise ValueError("Invalid action log!")
        ActionLog().restore(ActionLog.Memento(tuple(tuple(entry) for entry in entries)))

        # Validate grid data
        grid_data = save_data["grid"]

        if grid_data is not None:
            if not isinstance(grid_data, dict):
                raise ValueError("Invalid grid data!")

        # Validate dungeon floor data
        floor_data = save_data["dungeon_floor"]

        if floor_data is not None:

            if not isinstance(floor_data, dict):
                raise ValueError("Invalid dungeon floor data!")

            if grid_data is None:
                raise ValueError("Dungeon floor is missing its grid!")

            for field in ("floor_number", "entrance", "exit"):
                if field not in floor_data:
                    raise ValueError(f"Missing dungeon floor field: {field}")

            if (
                type(floor_data["floor_number"]) is not int
                or floor_data["floor_number"] < 1
            ):
                raise ValueError("Invalid dungeon floor number!")

        # Validate command manager data
        command_data = save_data["command_manager"]

        if command_data is not None:

            if not isinstance(command_data, dict):
                raise ValueError("Invalid command manager data!")

            for field in ("undo_history", "redo_history"):
                if not isinstance(command_data.get(field), list):
                    raise ValueError(f"Invalid command history: {field}")

        # Validate equipment identity
        self.validate_item_ids(save_data)

    # Write Save File
    # Writes save data to a JSON file
    # Params:   save_data - dict - Saved game data
    #           file_path - string - file path to save file to
    # Returns: None
    def write_save_file(self, save_data, file_path):
        # Create the destination directory if needed
        directory = os.path.dirname(os.path.abspath(file_path))
        os.makedirs(directory, exist_ok=True)

        temp_path = None

        try:
            # Write to a temporary file first
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=directory,
                delete=False,
            ) as save_file:
                temp_path = save_file.name

                json.dump(
                    save_data,
                    save_file,
                    indent=4,
                )

            # Replace the destination after writing succeeds
            os.replace(temp_path, file_path)

        finally:
            # Clean up a temporary file if writing failed
            if temp_path is not None and os.path.exists(temp_path):
                os.remove(temp_path)

    # Read Save File
    # Read save data from a JSON file
    # Params: file_path - string - file path to get save data from
    # Returns: None
    def read_save_file(self, file_path):
        try:
            with open(file_path, "r", encoding="utf-8") as save_file:
                return json.load(save_file)

        except FileNotFoundError:
            raise FileNotFoundError(f"Save file not found: {file_path}") from None

        except json.JSONDecodeError:
            raise ValueError("Save file contains invalid JSON.") from None

    # Momento to Data
    # Convert a Memento into JSON-compatible data
    # Params: memento - Momento - Memento to write into JSON data
    # Returns: None
    def memento_to_data(self, memento):
        grid_memento = memento.grid_memento
        grid_data = None

        # Convert grid Memento
        if grid_memento is not None:
            tiles_data = []

            # Grid stores columns first, then rows
            for column in grid_memento.tiles:
                column_data = []

                for tile_memento in column:
                    tile_data = {
                        "tile_type": tile_memento.t_type,
                        "passable": tile_memento.passable,
                        "occupants": list(tile_memento.occupants),
                        "modifiers": copy.deepcopy(tile_memento.modifiers),
                        "items": [],
                    }

                    # Convert tile item mementos
                    for item_memento in tile_memento.item_list:
                        tile_data["items"].append(
                            self.equipment_memento_to_data(item_memento)
                        )

                    column_data.append(tile_data)

                tiles_data.append(column_data)

            grid_data = {
                "width": grid_memento.width,
                "height": grid_memento.height,
                "tiles": tiles_data,
            }

        # Convert entity Mementos
        entities_data = []

        for entity_memento in memento.entity_mementos:
            # Mage's Memento wraps its Entity Memento
            base_memento = entity_memento

            if hasattr(entity_memento, "entity_memento"):
                base_memento = entity_memento.entity_memento

            entity_data = {
                "id": base_memento.entity_id,
                "type": base_memento.e_type,
                "position": list(base_memento.position.data),
                "health": base_memento.health,
                "max_health": base_memento.max_health,
                "attack": base_memento.attack,
                "defence": base_memento.defence,
                "speed": base_memento.speed,
                "inventory": {},
                "active_modifiers": copy.deepcopy(base_memento.active_modifiers.data),
                "backpack": [],
                "attack_type": (
                    base_memento.attack_type.value
                    if isinstance(base_memento.attack_type, AttackTypes)
                    else base_memento.attack_type
                ),
                "temp_buffs": copy.deepcopy(base_memento.temp_buffs.data),
                "state_manager": {
                    "state_name": base_memento.state_manager.state_name,
                    "can_retreat": base_memento.state_manager.can_retreat,
                },
            }

            # Convert equipped inventory mementos
            slots = ["Weapon", "Armor", "Accessory"]

            for slot, item_memento in zip(slots, base_memento.inventory.data):
                entity_data["inventory"][slot] = self.equipment_memento_to_data(
                    item_memento
                )

            # Convert backpack item mementos
            for item_memento in base_memento.backpack.items:
                entity_data["backpack"].append(
                    self.equipment_memento_to_data(item_memento)
                )

            # Save Mage-specific fields
            if hasattr(entity_memento, "mana"):
                entity_data["mana"] = entity_memento.mana
                entity_data["max_mana"] = entity_memento.max_mana
                entity_data["spell_power"] = entity_memento.spell_power

            entities_data.append(entity_data)

        # Construct complete save data
        save_data = {
            "game_state": {
                "turn_number": memento.turn_number,
                "entity_ids_issued": memento.entity_ids_issued,
                "item_ids_issued": memento.item_ids_issued,
                "map_created": memento.map_created,
                "is_saved": memento.is_saved,
                "enemy_action_points": [
                    list(pair) for pair in memento.enemy_action_points
                ],
                "action_log": [
                    list(entry) for entry in memento.action_log_memento.entries
                ],
                "enemies_defeated": memento.enemies_defeated,
                "player_ids": list(memento.player_ids),
            },
            "command_manager": self.command_manager_memento_to_data(
                memento.command_manager_memento
            ),
            "dungeon_floor": self.floor_memento_to_data(memento.floor_memento),
            "grid": grid_data,
            "entities": entities_data,
        }

        return save_data

    # Data to Memento
    # Create a Memento from saved JSON data
    # Params: save_data - dict - Contains all data to save to a file
    # Returns: None
    def data_to_memento(self, save_data):
        game_data = save_data["game_state"]
        grid_data = save_data["grid"]
        command_manager_data = save_data.get("command_manager")
        grid_memento = None

        if grid_data is not None:
            tile_columns = []

            for column_data in grid_data["tiles"]:
                tile_column = []

                for tile_data in column_data:
                    # Reconstruct tile item mementos
                    tile_items = []

                    for item_data in tile_data["items"]:
                        tile_items.append(self.data_to_equipment_memento(item_data))

                    # Reconstruct Tile Memento
                    tile_memento = Tile.Memento(
                        t_type=tile_data["tile_type"],
                        passable=tile_data["passable"],
                        occupants=tuple(tile_data["occupants"]),
                        modifiers=copy.deepcopy(tile_data["modifiers"]),
                        item_list=tuple(tile_items),
                    )

                    # Add tile memento to column
                    tile_column.append(tile_memento)

                # Add completed column
                tile_columns.append(tuple(tile_column))

            # Reconstruct Grid Memento
            grid_memento = Grid.Memento(
                width=grid_data["width"],
                height=grid_data["height"],
                tiles=tuple(tile_columns),
            )

        entity_mementos = []

        for entity_data in save_data["entities"]:
            entity_type = entity_data["type"].lower()

            # Reconstruct equipped inventory mementos
            inventory_items = []

            for slot in ["Weapon", "Armor", "Accessory"]:
                item_data = entity_data["inventory"][slot]

                # Reconstruct item memento
                item_memento = self.data_to_equipment_memento(item_data)

                inventory_items.append(item_memento)

            # Reconstruct backpack item mementos
            backpack_items = []

            for item_data in entity_data["backpack"]:
                item_memento = self.data_to_equipment_memento(item_data)

                backpack_items.append(item_memento)

            state_manager_data = entity_data.get("state_manager") or {}

            # Reconstruct the base Entity Memento.
            entity_memento = Entity.Memento(
                entity_id=entity_data["id"],
                e_type=entity_data["type"],
                position=Entity.PositionMemento(data=tuple(entity_data["position"])),
                health=entity_data["health"],
                max_health=entity_data["max_health"],
                attack=entity_data["attack"],
                defence=entity_data["defence"],
                speed=entity_data["speed"],
                inventory=Entity.InventoryMemento(data=tuple(inventory_items)),
                active_modifiers=Entity.ActiveModifiersMemento(
                    data=copy.deepcopy(entity_data["active_modifiers"])
                ),
                backpack=Entity.BackpackMemento(items=tuple(backpack_items)),
                attack_type=AttackTypes(entity_data["attack_type"]),
                temp_buffs=Entity.TempBuffsMemento(
                    data=copy.deepcopy(entity_data["temp_buffs"])
                ),
                state_manager=Entity.StateManagerMemento(
                    state_name=state_manager_data.get(
                        "state_name",
                        (
                            "Defending"
                            if entity_type in ("goblin", "skeleton", "ogre")
                            else None
                        ),
                    ),
                    can_retreat=state_manager_data.get("can_retreat", True),
                ),
            )

            # Mage's Memento contains its base Entity Memento.
            if entity_type == "mage":
                entity_memento = Mage.Memento(
                    entity_memento=entity_memento,
                    mana=entity_data["mana"],
                    max_mana=entity_data["max_mana"],
                    spell_power=entity_data["spell_power"],
                )

            entity_mementos.append(entity_memento)

        # Reconstruct command manager memento
        command_manager_memento = self.data_to_command_manager_memento(
            command_manager_data
        )

        # Reconstruct dungeon floor memento
        floor_memento = self.data_to_floor_memento(
            save_data.get("dungeon_floor"),
            grid_memento,
        )

        # Reconstruct complete GameState Memento
        return GameState.Memento(
            grid_memento=grid_memento,
            entity_mementos=tuple(entity_mementos),
            entity_ids_issued=game_data["entity_ids_issued"],
            item_ids_issued=game_data["item_ids_issued"],
            map_created=game_data["map_created"],
            turn_number=game_data["turn_number"],
            is_saved=game_data.get("is_saved", True),
            command_manager_memento=command_manager_memento,
            floor_memento=floor_memento,
            enemy_action_points=tuple(
                tuple(pair) for pair in game_data.get("enemy_action_points", [])
            ),
            action_log_memento=ActionLog.Memento(
                tuple(tuple(entry) for entry in game_data.get("action_log", []))
            ),
            enemies_defeated=game_data.get("enemies_defeated", 0),
            player_ids=tuple(game_data.get("player_ids", [1])),
        )

    # Delete Save
    # Deletes file with the given name
    # Params:   filename - string - file name associated with current save
    # Returns:  None
    def delete_save(self, filename):
        # Create file path
        filepath = self.create_filepath(filename)
        # Delete save file
        os.remove(filepath)

    # Command Manager Memento to Data
    # Converts a CommandManager Memento into JSON-compatible data
    # Params: memento - CommandManager.Memento
    # Returns: dict
    def command_manager_memento_to_data(self, memento):
        if memento is None:
            return None

        undo_history = []
        redo_history = []

        # Convert undo history
        for command_memento in memento.undo_history:
            undo_history.append(self.command_memento_to_data(command_memento))

        # Convert redo history
        for command_memento in memento.redo_history:
            redo_history.append(self.command_memento_to_data(command_memento))

        return {
            "undo_history": undo_history,
            "redo_history": redo_history,
        }

    # Command Memento to Data
    # Converts a Command Memento into JSON-compatible data
    # Params: memento - Command.Memento
    # Returns: dict
    def command_memento_to_data(self, memento):
        return {
            "command_type": memento.command_type,
            "data": self.command_data_to_data(memento.data),
        }

    # Command Data to Data
    # Recursively converts command data into JSON-compatible data
    # Params: data - object to convert
    # Returns: JSON-compatible object
    def command_data_to_data(self, data):

        # Convert nested GameState Mementos
        if isinstance(data, GameState.Memento):
            return self.memento_to_data(data)

        # Convert nested CommandManager Mementos
        elif hasattr(data, "undo_history") and hasattr(data, "redo_history"):
            return self.command_manager_memento_to_data(data)

        # Convert nested Command Mementos
        elif hasattr(data, "command_type") and hasattr(data, "data"):
            return self.command_memento_to_data(data)

        # Convert nested Equipment/Consumable mementos
        elif isinstance(
            data,
            (equipment.EquipmentMemento, equipment.ConsumableMemento),
        ):
            return self.equipment_memento_to_data(data)

        # Convert dictionaries
        elif isinstance(data, dict):
            converted_data = {}

            for key, value in data.items():
                converted_data[key] = self.command_data_to_data(value)

            return converted_data

        # Convert tuples and lists
        elif isinstance(data, (tuple, list)):
            converted_data = []

            for value in data:
                converted_data.append(self.command_data_to_data(value))

            return converted_data

        # Convert enums
        elif isinstance(data, Enum):
            return data.value

        # JSON-compatible primitive values
        elif data is None or isinstance(data, (str, int, float, bool)):
            return data

        else:
            raise TypeError(
                f"Cannot convert {type(data).__name__} into JSON-compatible data!"
            )

    # Data to Command Manager Memento
    # Converts JSON-compatible data into a CommandManager Memento
    # Params: command_manager_data - dict
    # Returns: CommandManager.Memento
    def data_to_command_manager_memento(self, command_manager_data):

        if command_manager_data is None:
            return None

        undo_history = []
        redo_history = []

        # Reconstruct undo history
        for command_data in command_manager_data["undo_history"]:
            undo_history.append(self.data_to_command_memento(command_data))

        # Reconstruct redo history
        for command_data in command_manager_data["redo_history"]:
            redo_history.append(self.data_to_command_memento(command_data))

        return CommandManager.Memento(
            undo_history=tuple(undo_history),
            redo_history=tuple(redo_history),
        )

    # Data To Command Memento
    # Reconstructs a Command Memento from saved JSON data
    # Params: command_data - dict - Saved command data
    # Returns: Command.Memento
    def data_to_command_memento(self, command_data):

        # Reconstruct command memento
        return Command.Memento(
            command_type=command_data["command_type"],
            data=copy.deepcopy(command_data["data"]),
        )

    # Create Command Memento
    # Creates a basic Command Memento for testing.
    # Params: None
    # Returns: Command.Memento
    def create_command_memento(self):
        return Command.Memento(
            command_type="TestCommand",
            data={
                "entity_id": 1,
                "x": 5,
                "y": 10,
            },
        )

    # Equipment Memento To Data
    # Converts equipment and consumable mementos into JSON-compatible data
    # Params: item_memento - EquipmentMemento or ConsumableMemento
    # Returns: dict - Equipment memento data
    def equipment_memento_to_data(self, item_memento):

        # Handle consumable mementos
        if isinstance(item_memento, equipment.ConsumableMemento):

            # Get inherited equipment memento
            base_memento = item_memento.equipment_memento

            return {
                "item_type": "Consumable",
                "item_id": base_memento.item_id,
                "name": base_memento.name,
                "slot": base_memento.slot,
                "rarity": base_memento.rarity,
                "rolled_effects": base_memento.rolled_effects,
                "instant_effects": item_memento.instant_effects,
                "over_time_effects": item_memento.over_time_effects,
                "duration": item_memento.duration,
            }

        # Handle equipment mementos
        elif isinstance(item_memento, equipment.EquipmentMemento):

            return {
                "item_type": "Equipment",
                "item_id": item_memento.item_id,
                "name": item_memento.name,
                "slot": item_memento.slot,
                "rarity": item_memento.rarity,
                "rolled_effects": item_memento.rolled_effects,
            }

        # Invalid memento
        raise TypeError("Invalid Equipment Memento!")

    # Data To Equipment Memento
    # Converts JSON equipment data into an equipment or consumable memento
    # Params: item_data - dict - Equipment data from save file
    # Returns: EquipmentMemento or ConsumableMemento
    def data_to_equipment_memento(self, item_data):

        # Validate item type
        item_type = item_data["item_type"]

        if item_type not in ("Equipment", "Consumable"):
            raise ValueError("Invalid Equipment Type!")

        # Reconstruct base equipment memento
        base_memento = equipment.EquipmentMemento(
            item_id=item_data["item_id"],
            name=item_data["name"],
            slot=item_data["slot"],
            rarity=item_data["rarity"],
            rolled_effects=tuple(
                (stat, value) for stat, value in item_data["rolled_effects"]
            ),
        )

        # Return regular equipment memento
        if item_type == "Equipment":
            return base_memento

        # Reconstruct consumable memento
        return equipment.ConsumableMemento(
            equipment_memento=base_memento,
            instant_effects=tuple(
                (
                    effect_type,
                    tuple((stat, value) for stat, value in effects),
                )
                for effect_type, effects in item_data["instant_effects"]
            ),
            over_time_effects=tuple(
                (
                    effect_type,
                    tuple((stat, value) for stat, value in effects),
                )
                for effect_type, effects in item_data["over_time_effects"]
            ),
            duration=item_data["duration"],
        )

    # Floor Memento To Data
    # Converts a DungeonFloor Memento into JSON-compatible data
    # Params: floor_memento - DungeonFloor.Memento - Saved floor
    # Returns: dict or None - Dungeon floor data
    def floor_memento_to_data(self, floor_memento):

        # Handle game states without a dungeon floor
        if floor_memento is None:
            return None

        # Validate floor memento
        if not isinstance(floor_memento, DungeonFloor.Memento):
            raise TypeError("Invalid DungeonFloor Memento!")

        # Convert dungeon floor metadata
        return {
            "floor_number": floor_memento.floor_number,
            "entrance": (
                list(floor_memento.entrance)
                if floor_memento.entrance is not None
                else None
            ),
            "exit": (
                list(floor_memento.exit) if floor_memento.exit is not None else None
            ),
        }

    # Data To Floor Memento
    # Reconstructs a DungeonFloor Memento from saved data
    # Params: floor_data - dict - Saved dungeon floor metadata
    #         grid_memento - Grid.Memento - Saved dungeon grid
    # Returns: DungeonFloor.Memento or None
    def data_to_floor_memento(self, floor_data, grid_memento):

        # Handle game states without a dungeon floor
        if floor_data is None:
            return None

        # Validate grid memento
        if not isinstance(grid_memento, Grid.Memento):
            raise TypeError("Invalid DungeonFloor Grid Memento!")

        # Get saved entrance and exit
        entrance = floor_data["entrance"]
        exit_position = floor_data["exit"]

        # Reconstruct dungeon floor memento
        return DungeonFloor.Memento(
            floor_number=floor_data["floor_number"],
            grid_memento=grid_memento,
            entrance=(tuple(entrance) if entrance is not None else None),
            exit=(tuple(exit_position) if exit_position is not None else None),
        )

    # Validate Item IDs
    # Ensures all actual items in saved game data possess unique IDs
    # Params: save_data - dict - Saved game data
    # Returns: None
    def validate_item_ids(self, save_data):

        # Store previously encountered item IDs
        issued_ids = set()

        # Store all actual equipment data
        items = []

        # Iterate through saved entities
        for entity_data in save_data["entities"]:

            # Retrieve equipped items
            for item_data in entity_data["inventory"].values():

                # Skip empty equipment placeholders
                if item_data["item_id"] == 0:
                    continue

                items.append(item_data)

            # Retrieve backpack items
            items.extend(entity_data["backpack"])

        # Get saved grid
        grid_data = save_data["grid"]

        # Retrieve all items on grid tiles
        if grid_data is not None:

            for column in grid_data["tiles"]:

                for tile_data in column:

                    items.extend(tile_data["items"])

        # Retrieve item ID counter
        item_ids_issued = save_data["game_state"]["item_ids_issued"]

        # Validate all actual equipment IDs
        for item_data in items:

            item_id = item_data["item_id"]

            # Ensure item ID is valid
            if type(item_id) is not int or item_id <= 0:
                raise ValueError("Invalid item ID!")

            # Ensure item ID has not already been encountered
            elif item_id in issued_ids:
                raise ValueError(f"Duplicate item ID: {item_id}!")

            # Ensure item ID does not exceed issued counter
            elif item_id > item_ids_issued:
                raise ValueError(f"Item ID exceeds issued counter: {item_id}!")

            # Store encountered item ID
            issued_ids.add(item_id)

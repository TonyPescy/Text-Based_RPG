"""
Author: Tony Pescatore
Major:  Computer Science
Creation Date: October 26, 2026
Due Date: Multiple Due Dates
Course: CPSC 520
Professor: Dr. Schwesinger
Assignment: Text Based RPG
Filename: command.py
Purpose: Houses all the logic needed for the commands.
"""

# Imports
from abc import ABC, abstractmethod
from dataclasses import dataclass
from domain_library import are_valid_ints
from entity import Entity
from copy import deepcopy
from types import SimpleNamespace
import equipment
from dungeon_map_renderer import DungeonMapRenderer
from dungeon_ui import DungeonUI, clear_interactive_screen


# Command
class Command(ABC):

    # Execute
    # Executes the requested game action
    # Params: None
    # Returns: None
    @abstractmethod
    def execute(self):
        pass

    # Undo
    # Reverses the requested game action
    # Params: None
    # Returns: None
    @abstractmethod
    def undo(self):
        pass

    # Redo
    # Re-executes the requested game action
    # Params: None
    # Returns: None
    @abstractmethod
    def redo(self):
        pass

    # Get Name
    # Gets name of command
    # Params: None
    # Returns: name - String - command name
    @abstractmethod
    def get_name(self):
        pass

    # Is Undoable
    # Determines whether the command should be added to undo history
    # Params: None
    # Returns: bool - True if command can be undone
    def is_undoable(self):
        return True

    # Create Memento
    # Creates a memento of the command
    # Params: None
    # Returns: Command Memento
    def create_memento(self):
        raise NotImplementedError

    # Restore
    # Restores the command based on its memento
    # Params: memento - Command Memento
    #         game_state - GameState
    # Returns: None
    def restore(
        self, memento, game_state, game_state_manager=None, command_manager=None
    ):
        raise NotImplementedError

    # Memento DataClass
    # Stores the information needed to restore a command
    @dataclass(frozen=True)
    class Memento:
        command_type: str
        data: dict


# Move Command extends from Command
class MoveCommand(Command):

    # Initialize Move Command
    def __init__(self, game_state, entity_id, x, y):
        self.__game_state = game_state
        self.__entity_id = int(entity_id)
        self.__x = int(x)
        self.__y = int(y)
        self.__name = "Move"

        # Store original position for undo
        entity_info = game_state.get_entity_info_from_list(entity_id)

        if entity_info is None:
            raise ValueError("Entity does not exist!")

        self.__old_x = entity_info.position[0]
        self.__old_y = entity_info.position[1]

    # Execute
    # Moves the entity to its destination
    # Params: None
    # Returns: None
    def execute(self):
        self.__game_state.move_entity(self.__entity_id, self.__x, self.__y)

    # Undo
    # Moves the entity back to its original position
    # Params: None
    # Returns: None
    def undo(self):
        self.__game_state.move_entity(self.__entity_id, self.__old_x, self.__old_y)

    # Redo
    # Spawns the entity again at its original position
    # Params: None
    # Returns: None
    def redo(self):
        self.execute()

    # Get Name
    # Gets name of command
    # Params: None
    # Returns: name - String - command name
    def get_name(self):
        return self.__name

    # Create Memento
    # Creates a memento of the command
    # Params: None
    # Returns: Command Memento
    def create_memento(self):
        return Command.Memento(
            command_type="MoveCommand",
            data={
                "entity_id": self.__entity_id,
                "x": self.__x,
                "y": self.__y,
                "old_x": self.__old_x,
                "old_y": self.__old_y,
            },
        )

    # Restore
    # Restores the command based on its memento
    # Params: memento - Command Memento
    #         game_state - GameState
    # Returns: None
    def restore(
        self, memento, game_state, game_state_manager=None, command_manager=None
    ):
        if not isinstance(memento, Command.Memento):
            raise TypeError("Invalid Move Command memento")

        if memento.command_type != "MoveCommand":
            raise TypeError("Incorrect Move Command memento")

        self.__game_state = game_state
        self.__entity_id = memento.data["entity_id"]
        self.__x = memento.data["x"]
        self.__y = memento.data["y"]
        self.__old_x = memento.data["old_x"]
        self.__old_y = memento.data["old_y"]
        self.__name = "Move"


# Spawn Command extends from Command
class SpawnCommand(Command):

    # Initialize Spawn Command
    def __init__(self, game_state, entity_type, x, y):
        self.__game_state = game_state
        self.__entity_type = entity_type
        self.__x = int(x)
        self.__y = int(y)
        self.__name = "Spawn"
        self.__entity_id = None

    # Execute
    # Spawns an entity at the specified position
    # Params: None
    # Returns: None
    def execute(self):
        self.__entity_id = self.__game_state.spawn_entity(
            self.__x,
            self.__y,
            self.__entity_type,
        )

    # Undo
    # Removes the spawned entity from the game
    # Params: None
    # Returns: None
    def undo(self):
        if self.__entity_id is None:
            raise ValueError("Entity has not been spawned!")

        self.__game_state.undo_spawn(self.__entity_id)

    # Redo
    # Spawns the entity again at its original position
    # Params: None
    # Returns: None
    def redo(self):
        self.execute()

    # Get Name
    # Gets name of command
    # Params: None
    # Returns: name - String - command name
    def get_name(self):
        return self.__name

    # Create Memento
    # Creates a memento of the command
    # Params: None
    # Returns: Command Memento
    def create_memento(self):
        return Command.Memento(
            command_type="SpawnCommand",
            data={
                "entity_type": self.__entity_type,
                "x": self.__x,
                "y": self.__y,
                "entity_id": self.__entity_id,
            },
        )

    # Restore
    # Restores the command based on its memento
    # Params: memento - Command Memento
    #         game_state - GameState
    # Returns: None
    def restore(
        self, memento, game_state, game_state_manager=None, command_manager=None
    ):
        if memento.command_type != "SpawnCommand":
            raise ValueError("Invalid SpawnCommand memento!")

        self.__game_state = game_state
        self.__entity_type = memento.data["entity_type"]
        self.__x = memento.data["x"]
        self.__y = memento.data["y"]
        self.__entity_id = memento.data["entity_id"]
        self.__name = "Spawn"


# Spawn Command extends from Command
class SpawnLootCommand(Command):

    # Initialize Spawn Loot Command
    def __init__(self, game_state, item_name, x, y, rarity="Common"):
        self.__game_state = game_state
        self.__item_name = item_name
        self.__rarity = rarity
        self.__x = int(x)
        self.__y = int(y)
        self.__name = "Spawn Loot"
        self.__item_memento = None
        self.__item_id = None
        self.__executed = False

    # Execute
    # Spawns an entity at the specified position
    # Params: None
    # Returns: None
    def execute(self):
        if self.__executed:
            raise ValueError("Item has already been spawned!")

        # Create equipment on first execution
        if self.__item_memento is None:
            item = self.__game_state.create_item(
                self.__item_name,
                self.__rarity,
            )

            self.__item_id = item.item_id
            self.__item_memento = item.create_memento()

        # Restore original equipment on redo
        else:
            item = equipment.restore_equipment_from_memento(self.__item_memento)

        # Add equipment to tile
        self.__game_state.add_item_to_tile(
            self.__x,
            self.__y,
            item,
        )

        self.__executed = True

    # Undo
    # Removes the spawned entity from the game
    # Params: None
    # Returns: None
    def undo(self):
        if not self.__executed:
            raise ValueError("Item has not been spawned!")

        # Remove equipment by ID
        item = self.__game_state.remove_item_from_tile(
            self.__x,
            self.__y,
            self.__item_id,
        )

        if item is None:
            raise ValueError("Spawned item could not be removed!")

        self.__executed = False

    # Redo
    # Spawns the entity again at its original position
    # Params: None
    # Returns: None
    def redo(self):
        self.execute()

    # Get Name
    # Gets name of command
    # Params: None
    # Returns: name - String - command name
    def get_name(self):
        return self.__name

    # Create Memento
    # Creates a memento of the command
    # Params: None
    # Returns: Command Memento
    def create_memento(self):
        return Command.Memento(
            command_type="SpawnLootCommand",
            data={
                "item_name": self.__item_name,
                "rarity": self.__rarity,
                "item_id": self.__item_id,
                "item_memento": deepcopy(self.__item_memento),
                "x": self.__x,
                "y": self.__y,
                "executed": self.__executed,
            },
        )

    # Restore
    # Restores the command based on its memento
    # Params: memento - Command Memento
    #         game_state - GameState
    # Returns: None
    def restore(
        self, memento, game_state, game_state_manager=None, command_manager=None
    ):

        if memento.command_type != "SpawnLootCommand":
            raise ValueError("Invalid SpawnLootCommand memento!")

        self.__game_state = game_state
        self.__item_name = memento.data["item_name"]
        self.__rarity = memento.data["rarity"]
        self.__item_id = memento.data["item_id"]
        self.__x = memento.data["x"]
        self.__y = memento.data["y"]
        self.__executed = memento.data["executed"]
        self.__name = "Spawn Loot"

        self.__item_memento = deepcopy(memento.data["item_memento"])

        # Convert serialized equipment data back into a memento
        if isinstance(self.__item_memento, dict):
            self.__item_memento = game_state_manager.data_to_equipment_memento(
                self.__item_memento
            )


# Attack Command extends from Command
class AttackCommand(Command):

    # Initialize Attack Command
    def __init__(self, game_state, attacker_id, target_id):
        self.__game_state = game_state
        self.__attacker_id = int(attacker_id)
        self.__target_id = int(target_id)
        self.__name = "Attack"
        self.__damage = None
        self.__old_health = None
        self.__old_temp_buffs = None

    # Execute
    # Attacks the target and stores the damage dealt
    # Params: None
    # Returns: None
    def execute(self):
        # Get target entity
        target = self.__game_state.get_entity_from_list(self.__target_id)

        # Preserve original health
        self.__old_health = target.get_info().health

        # Preserve original temporary buffs
        self.__old_temp_buffs = target.create_temp_buffs_memento()

        # Perform attack
        self.__damage = self.__game_state.attack_entity(
            self.__attacker_id,
            self.__target_id,
        )

    # Undo
    # Restores the damage dealt and temp buffs to the target
    # Params: None
    # Returns: None
    def undo(self):

        # Ensure attack was executed
        if self.__damage is None:
            raise ValueError("Attack has not been executed!")

        # Get target entity
        target = self.__game_state.get_entity_from_list(self.__target_id)

        # Restore original temporary buffs
        target.restore_temp_buffs(self.__old_temp_buffs)

        # Recalculate target statistics
        target.update_stats(self.__game_state)

        # Restore original health
        target.update_single_stat(
            "Health",
            self.__old_health,
        )

        # Mark game as unsaved
        self.__game_state.mark_as_unsaved()

    # Redo
    # Applies the previously recorded damage to the target
    # Params: None
    # Returns: None
    def redo(self):
        if self.__damage is None:
            raise ValueError("Attack has not been executed!")

        self.execute()

    # Get Name
    # Gets name of command
    # Params: None
    # Returns: name - String - command name
    def get_name(self):
        return self.__name

    # Get Damage
    # Gets damage of command
    # Params: None
    # Returns: damage - int - command name
    def get_damage(self):
        return self.__damage

    # Create Memento
    # Creates a memento of the command
    # Params: None
    # Returns: Command Memento
    def create_memento(self):
        return Command.Memento(
            command_type="AttackCommand",
            data={
                "attacker_id": self.__attacker_id,
                "target_id": self.__target_id,
                "damage": self.__damage,
                "old_health": self.__old_health,
                "old_temp_buffs": (
                    deepcopy(self.__old_temp_buffs.data)
                    if self.__old_temp_buffs is not None
                    else None
                ),
            },
        )

    # Restore
    # Restores the command based on its memento
    # Params: memento - Command Memento
    #         game_state - GameState
    # Returns: None
    def restore(
        self, memento, game_state, game_state_manager=None, command_manager=None
    ):
        if memento.command_type != "AttackCommand":
            raise ValueError("Invalid AttackCommand memento!")

        self.__game_state = game_state
        self.__attacker_id = memento.data["attacker_id"]
        self.__target_id = memento.data["target_id"]
        self.__damage = memento.data["damage"]
        self.__name = "Attack"
        # Restore original health
        self.__old_health = memento.data["old_health"]

        # Restore original temporary buffs
        old_temp_buffs = memento.data["old_temp_buffs"]

        self.__old_temp_buffs = (
            Entity.TempBuffsMemento(data=deepcopy(old_temp_buffs))
            if old_temp_buffs is not None
            else None
        )


# Cast Spell Command extends from Command
class CastSpellCommand(Command):

    # Initialize Cast Spell Command
    def __init__(self, game_state, caster_id, target_id, spell_name):
        self.__game_state = game_state
        self.__caster_id = int(caster_id)
        self.__target_id = int(target_id)
        self.__spell_name = spell_name
        self.__name = "Cast"
        self.__spell_result = None
        self.__old_health = None
        self.__old_mana = None
        self.__old_temp_buffs = None

    # Execute
    # Casts a spell at the specified target
    # Params: None
    # Returns: None
    def execute(self):
        # Cast the spell and store the result for undo
        # Store original stats before casting
        caster_info = self.__game_state.get_entity_from_list(
            self.__caster_id
        ).get_info()
        target_info = self.__game_state.get_entity_from_list(
            self.__target_id
        ).get_info()

        self.__old_mana = caster_info.mana
        self.__old_health = target_info.health

        # Preserve original target temporary buffs
        self.__old_temp_buffs = deepcopy(
            self.__game_state.get_entity_from_list(
                self.__target_id
            ).create_temp_buffs_memento()
        )

        # Cast the spell
        self.__spell_result = self.__game_state.cast_spell(
            self.__caster_id,
            self.__target_id,
            self.__spell_name,
        )

    # Undo
    # Reverses the effects of the cast spell
    # Params: None
    # Returns: None
    def undo(self):
        # Ensure spell has been cast
        if self.__spell_result is None:
            raise ValueError("Spell has not been cast!")

        # Get target entity
        target = self.__game_state.get_entity_from_list(self.__target_id)

        # Restore original temporary buffs
        target.restore_temp_buffs(self.__old_temp_buffs)

        # Recalculate target stats
        target.update_stats(self.__game_state)

        # Restore original mana and health
        self.__game_state.undo_cast(
            self.__caster_id,
            self.__target_id,
            self.__old_mana,
            self.__old_health,
        )

    # Redo
    # Casts the spell again
    # Params: None
    # Returns: None
    def redo(self):
        if self.__spell_result is None:
            raise ValueError("Spell has not been cast!")

        self.execute()

    # Get Name
    # Gets name of command
    # Params: None
    # Returns: name - String - command name
    def get_name(self):
        return self.__name

    # Get Spell Result
    # Gets the result of the cast spell
    # Params: None
    # Returns: spell_result - result of the spell
    def get_spell_result(self):
        return self.__spell_result

    # Create Memento
    # Creates a memento of the command
    # Params: None
    # Returns: Command Memento
    def create_memento(self):
        return Command.Memento(
            command_type="CastSpellCommand",
            data={
                "caster_id": self.__caster_id,
                "target_id": self.__target_id,
                "spell_name": self.__spell_name,
                "spell_result": deepcopy(self.__spell_result),
                "old_health": self.__old_health,
                "old_mana": self.__old_mana,
                "old_temp_buffs": (
                    deepcopy(self.__old_temp_buffs.data)
                    if self.__old_temp_buffs is not None
                    else None
                ),
            },
        )

    # Restore
    # Restores the command based on its memento
    # Params: memento - Command Memento
    #         game_state - GameState
    # Returns: None
    def restore(
        self, memento, game_state, game_state_manager=None, command_manager=None
    ):
        if memento.command_type != "CastSpellCommand":
            raise ValueError("Invalid CastSpellCommand memento!")

        self.__game_state = game_state
        self.__caster_id = memento.data["caster_id"]
        self.__target_id = memento.data["target_id"]
        self.__spell_name = memento.data["spell_name"]
        self.__spell_result = deepcopy(memento.data["spell_result"])
        self.__old_health = memento.data["old_health"]
        self.__old_mana = memento.data["old_mana"]
        self.__name = "Cast"
        # Restore original temporary buff memento
        old_temp_buffs = memento.data["old_temp_buffs"]

        self.__old_temp_buffs = (
            Entity.TempBuffsMemento(data=deepcopy(old_temp_buffs))
            if old_temp_buffs is not None
            else None
        )


# Set Tile Command extends from Command
class SetTileCommand(Command):

    # Initialize Set Tile Command
    def __init__(self, game_state, x, y, tile_type):
        self.__game_state = game_state
        self.__x = int(x)
        self.__y = int(y)
        self.__tile_type = tile_type
        self.__name = "Set"
        self.__old_tile = None
        self.__executed = False

    # Execute
    # Sets the tile at the specified position
    # Params: None
    # Returns: None
    def execute(self):
        # Get original tile type for undo
        if not self.__executed:
            self.__old_tile = self.__game_state.get_game_tile_info(self.__x, self.__y)

        # Set the new tile
        self.__game_state.set_game_grid_tile(self.__x, self.__y, self.__tile_type)

        # Update entity if tile is occupied
        if self.__game_state.is_grid_tile_occupied(self.__x, self.__y):
            # Update entity
            self.__game_state.update_entity(
                self.__game_state.get_entity_id_from_tile(self.__x, self.__y)
            )

        # Mark command as executed
        self.__executed = True

    # Undo
    # Restores the original tile at the specified position
    # Params: None
    # Returns: None
    def undo(self):
        if not self.__executed:
            raise ValueError("Tile has not been set!")

        # Restore original tile
        self.__game_state.set_game_grid_tile(
            self.__x, self.__y, self.__old_tile.tile_type
        )

        # Update entity if tile is occupied
        if self.__game_state.is_grid_tile_occupied(self.__x, self.__y):
            # Update entity
            self.__game_state.update_entity(
                self.__game_state.get_entity_id_from_tile(self.__x, self.__y)
            )

        # Mark command as no longer executed
        self.__executed = False

    # Redo
    # Sets the tile again
    # Params: None
    # Returns: None
    def redo(self):
        if self.__executed:
            raise ValueError("Tile has already been set!")

        # Execute command again
        self.execute()

    # Get Name
    # Gets name of command
    # Params: None
    # Returns: name - String - command name
    def get_name(self):
        return self.__name

    # Create Memento
    # Creates a memento of the command
    # Params: None
    # Returns: Command Memento
    def create_memento(self):
        old_tile_type = None

        if self.__old_tile is not None:
            old_tile_type = self.__old_tile.tile_type

        return Command.Memento(
            command_type="SetTileCommand",
            data={
                "x": self.__x,
                "y": self.__y,
                "tile_type": self.__tile_type,
                "old_tile_type": old_tile_type,
                "executed": self.__executed,
            },
        )

    # Restore
    # Restores the command based on its memento
    # Params: memento - Command Memento
    #         game_state - GameState
    # Returns: None
    def restore(
        self, memento, game_state, game_state_manager=None, command_manager=None
    ):
        if memento.command_type != "SetTileCommand":
            raise ValueError("Invalid SetTileCommand memento!")

        self.__game_state = game_state
        self.__x = memento.data["x"]
        self.__y = memento.data["y"]
        self.__tile_type = memento.data["tile_type"]
        self.__name = "Set"
        self.__executed = memento.data["executed"]
        self.__old_tile = None

        if memento.data["old_tile_type"] is not None:
            self.__old_tile = SimpleNamespace(tile_type=memento.data["old_tile_type"])


# Pickup Command extends from Command
class PickupCommand(Command):

    # Initialize Pickup Command
    def __init__(self, game_state, entity_id, item_id):
        self.__game_state = game_state
        self.__entity_id = int(entity_id)
        self.__item_id = int(item_id)
        self.__name = "Pickup"
        self.__old_position = None
        self.__executed = False

    # Execute
    # Picks up an item from the entity's current tile
    # Params: None
    # Returns: None
    def execute(self):

        if self.__executed:
            raise ValueError("Item has already been picked up!")

        # Get entity
        entity = self.__game_state.get_entity_from_list(self.__entity_id)

        if entity is None:
            raise ValueError("Entity does not exist!")

        entity_info = entity.get_info()

        # Validate backpack capacity
        if len(entity_info.backpack) >= entity.BACKPACK_SIZE:
            raise ValueError("Backpack is full!")

        # Store original item position
        self.__old_position = tuple(entity_info.position)

        x, y = self.__old_position

        # Remove actual equipment instance from tile
        item = self.__game_state.remove_item_from_tile(x, y, self.__item_id)

        if item is None:
            raise ValueError("Item not found on tile!")

        # Transfer equipment to backpack
        try:
            self.__game_state.add_item_to_backpack(
                self.__entity_id,
                item,
            )

        # Return item to tile if transfer fails
        except Exception:
            self.__game_state.add_item_to_tile(x, y, item)
            raise

        self.__game_state.record_action(
            f"Entity {self.__entity_id} picked up {item.name} [{item.item_id}]."
        )
        self.__executed = True

    # Undo
    # Returns the picked-up item to its original tile
    # Params: None
    # Returns: None
    def undo(self):
        if not self.__executed:
            raise ValueError("Item has not been picked up!")

        # Remove actual equipment instance from backpack
        item = self.__game_state.remove_item_from_backpack(
            self.__entity_id,
            self.__item_id,
        )

        if item is None:
            raise ValueError("Item not found in backpack!")

        # Return equipment to original tile
        try:
            self.__game_state.add_item_to_tile(
                self.__old_position[0],
                self.__old_position[1],
                item,
            )

        # Return item to backpack if transfer fails
        except Exception:
            self.__game_state.add_item_to_backpack(
                self.__entity_id,
                item,
            )
            raise

        self.__executed = False

    # Redo
    # Picks up the original equipment again
    # Params: None
    # Returns: None
    def redo(self):
        self.execute()

    # Get Name
    # Gets name of command
    # Params: None
    # Returns: str
    def get_name(self):
        return self.__name

    # Create Memento
    # Creates a memento of the command
    # Params: None
    # Returns: Command.Memento
    def create_memento(self):
        return Command.Memento(
            command_type="PickupCommand",
            data={
                "entity_id": self.__entity_id,
                "item_id": self.__item_id,
                "old_position": self.__old_position,
                "executed": self.__executed,
            },
        )

    # Restore
    # Restores the command based on its memento
    # Params: memento - Command.Memento
    #         game_state - GameState
    # Returns: None
    def restore(
        self, memento, game_state, game_state_manager=None, command_manager=None
    ):

        if memento.command_type != "PickupCommand":
            raise ValueError("Invalid PickupCommand memento!")

        self.__game_state = game_state
        self.__entity_id = memento.data["entity_id"]
        self.__item_id = memento.data["item_id"]
        self.__executed = memento.data["executed"]
        self.__name = "Pickup"

        old_position = memento.data["old_position"]

        self.__old_position = tuple(old_position) if old_position is not None else None


# Give Item Command extends from Command
class GiveItemCommand(Command):

    # Initialize Give Item Command
    def __init__(self, game_state, entity_id, item_name, rarity="Common"):
        self.__game_state = game_state
        self.__entity_id = int(entity_id)
        self.__item_name = item_name
        self.__rarity = rarity
        self.__item_id = None
        self.__item_memento = None
        self.__name = "Give"
        self.__executed = False

    # Execute
    # Creates and gives equipment to the specified entity
    # Params: None
    # Returns: None
    def execute(self):
        if self.__executed:
            raise ValueError("Item has already been given!")

        # Get entity
        entity = self.__game_state.get_entity_from_list(self.__entity_id)

        if entity is None:
            raise ValueError("Entity does not exist!")

        # Validate backpack capacity
        if len(entity.get_info().backpack) >= entity.BACKPACK_SIZE:
            raise ValueError("Backpack is full!")

        # Create equipment on first execution
        if self.__item_memento is None:
            item = self.__game_state.create_item(
                self.__item_name,
                self.__rarity,
            )

            self.__item_id = item.item_id
            self.__item_memento = item.create_memento()

        # Restore original equipment on redo
        else:
            item = equipment.restore_equipment_from_memento(self.__item_memento)

        # Add equipment to backpack
        self.__game_state.add_item_to_backpack(
            self.__entity_id,
            item,
        )

        self.__executed = True

    # Undo
    # Removes the given equipment from the entity's backpack
    # Params: None
    # Returns: None
    def undo(self):
        if not self.__executed:
            raise ValueError("Item has not been given!")

        # Remove equipment by ID
        item = self.__game_state.remove_item_from_backpack(
            self.__entity_id,
            self.__item_id,
        )

        if item is None:
            raise ValueError("Given item could not be removed!")

        self.__executed = False

    # Redo
    # Gives the original equipment again
    # Params: None
    # Returns: None
    def redo(self):
        self.execute()

    # Get Name
    # Gets name of command
    # Params: None
    # Returns: str
    def get_name(self):
        return self.__name

    # Create Memento
    # Creates a memento of the command
    # Params: None
    # Returns: Command.Memento
    def create_memento(self):
        return Command.Memento(
            command_type="GiveItemCommand",
            data={
                "entity_id": self.__entity_id,
                "item_name": self.__item_name,
                "rarity": self.__rarity,
                "item_id": self.__item_id,
                "item_memento": deepcopy(self.__item_memento),
                "executed": self.__executed,
            },
        )

    # Restore
    # Restores the command based on its memento
    # Params: memento - Command.Memento
    #         game_state - GameState
    # Returns: None
    def restore(
        self, memento, game_state, game_state_manager=None, command_manager=None
    ):

        if memento.command_type != "GiveItemCommand":
            raise ValueError("Invalid GiveItemCommand memento!")

        self.__game_state = game_state
        self.__entity_id = memento.data["entity_id"]
        self.__item_name = memento.data["item_name"]
        self.__rarity = memento.data["rarity"]
        self.__item_id = memento.data["item_id"]
        self.__executed = memento.data["executed"]
        self.__name = "Give"

        self.__item_memento = deepcopy(memento.data["item_memento"])

        # Convert serialized equipment data back into a memento
        if isinstance(self.__item_memento, dict):
            self.__item_memento = game_state_manager.data_to_equipment_memento(
                self.__item_memento
            )


# Drop Item Command extends from Command
class DropItemCommand(Command):

    # Initialize Drop Item Command
    def __init__(self, game_state, entity_id, item_id):
        self.__game_state = game_state
        self.__entity_id = int(entity_id)
        self.__item_id = int(item_id)
        self.__name = "Drop"
        self.__old_position = None
        self.__executed = False

    # Execute
    # Drops equipment from the backpack onto the entity's tile
    # Params: None
    # Returns: None
    def execute(self):
        if self.__executed:
            raise ValueError("Item has already been dropped!")

        # Get entity info
        entity_info = self.__game_state.get_entity_info_from_list(self.__entity_id)

        if entity_info is None:
            raise ValueError("Entity does not exist!")

        # Store original position
        self.__old_position = tuple(entity_info.position)

        # Remove actual equipment instance from backpack
        item = self.__game_state.remove_item_from_backpack(
            self.__entity_id,
            self.__item_id,
        )

        if item is None:
            raise ValueError("Item not found in backpack!")

        # Transfer equipment to tile
        try:
            self.__game_state.add_item_to_tile(
                self.__old_position[0],
                self.__old_position[1],
                item,
            )

        # Return item to backpack if transfer fails
        except Exception:
            self.__game_state.add_item_to_backpack(
                self.__entity_id,
                item,
            )
            raise

        self.__game_state.record_action(
            f"Entity {self.__entity_id} dropped {item.name} [{item.item_id}]."
        )
        self.__executed = True

    # Undo
    # Returns dropped equipment to the entity's backpack
    # Params: None
    # Returns: None
    def undo(self):
        if not self.__executed:
            raise ValueError("Item has not been dropped!")

        # Get entity
        entity = self.__game_state.get_entity_from_list(self.__entity_id)

        if entity is None:
            raise ValueError("Entity does not exist!")

        # Validate backpack capacity
        if len(entity.get_info().backpack) >= entity.BACKPACK_SIZE:
            raise ValueError("Backpack is full!")

        x, y = self.__old_position

        # Remove actual equipment instance from tile
        item = self.__game_state.remove_item_from_tile(x, y, self.__item_id)

        if item is None:
            raise ValueError("Dropped item not found on tile!")

        # Return equipment to backpack
        try:
            self.__game_state.add_item_to_backpack(
                self.__entity_id,
                item,
            )

        # Return item to tile if transfer fails
        except Exception:
            self.__game_state.add_item_to_tile(x, y, item)
            raise

        self.__executed = False

    # Redo
    # Drops the original equipment again
    # Params: None
    # Returns: None
    def redo(self):
        self.execute()

    # Get Name
    # Gets name of command
    # Params: None
    # Returns: str
    def get_name(self):
        return self.__name

    # Create Memento
    # Creates a memento of the command
    # Params: None
    # Returns: Command.Memento
    def create_memento(self):
        return Command.Memento(
            command_type="DropItemCommand",
            data={
                "entity_id": self.__entity_id,
                "item_id": self.__item_id,
                "old_position": self.__old_position,
                "executed": self.__executed,
            },
        )

    # Restore
    # Restores the command based on its memento
    # Params: memento - Command.Memento
    #         game_state - GameState
    # Returns: None
    def restore(
        self, memento, game_state, game_state_manager=None, command_manager=None
    ):

        if memento.command_type != "DropItemCommand":
            raise ValueError("Invalid DropItemCommand memento!")

        self.__game_state = game_state
        self.__entity_id = memento.data["entity_id"]
        self.__item_id = memento.data["item_id"]
        self.__executed = memento.data["executed"]
        self.__name = "Drop"

        old_position = memento.data["old_position"]

        self.__old_position = tuple(old_position) if old_position is not None else None


# Swap Item Command extends from Command
class SwapItemCommand(Command):

    # Initialize Swap Item Command
    def __init__(self, game_state, entity_id, item_slot, item_id):
        self.__game_state = game_state
        self.__entity_id = int(entity_id)
        self.__item_slot = item_slot
        self.__item_id = int(item_id)
        self.__old_item_id = None
        self.__old_health = None
        self.__old_mana = None
        self.__name = "Swap"
        self.__executed = False

    # Execute
    # Swaps equipped equipment with equipment in the backpack
    # Params: None
    # Returns: None
    def execute(self):
        if self.__executed:
            raise ValueError("Item has already been swapped!")

        # Get entity
        entity = self.__game_state.get_entity_from_list(self.__entity_id)

        if entity is None:
            raise ValueError("Entity does not exist!")

        # Get selected equipment
        item = self.__game_state.get_item_from_backpack(
            self.__entity_id,
            self.__item_id,
        )

        if item is None:
            raise ValueError("Item not found in backpack!")

        # Prevent consumables from being equipped
        if isinstance(item, equipment.Consumable):
            raise ValueError("Cannot equip a consumable!")

        # Validate equipment slot
        if item.slot.lower() != self.__item_slot.lower():
            raise ValueError("Equipment does not match slot!")

        # Get previously equipped item
        old_item = entity.get_equipped_item(self.__item_slot)

        self.__old_item_id = old_item.item_id

        # Preserve current health and mana
        entity_info = entity.get_info()

        self.__old_health = entity_info.health
        self.__old_mana = getattr(entity_info, "mana", None)

        # Remove selected equipment from backpack
        item = self.__game_state.remove_item_from_backpack(
            self.__entity_id,
            self.__item_id,
        )

        # Equip selected equipment
        try:
            old_item = self.__game_state.equip_item(
                self.__entity_id,
                item,
                self.__item_slot,
            )

        except Exception:
            self.__game_state.add_item_to_backpack(
                self.__entity_id,
                item,
            )
            raise

        # Return previously equipped item to backpack
        if old_item.item_id > 0:
            try:
                self.__game_state.add_item_to_backpack(
                    self.__entity_id,
                    old_item,
                )

            except Exception:
                self.__game_state.equip_item(
                    self.__entity_id,
                    old_item,
                    self.__item_slot,
                )

                self.__game_state.add_item_to_backpack(
                    self.__entity_id,
                    item,
                )
                raise

        # Recalculate entity stats
        self.__game_state.update_entity(self.__entity_id)

        self.__game_state.record_action(
            f"Entity {self.__entity_id} equipped {item.name} [{item.item_id}]."
        )
        self.__executed = True

    # Undo
    # Restores the previously equipped equipment
    # Params: None
    # Returns: None
    def undo(self):
        if not self.__executed:
            raise ValueError("Item has not been swapped!")

        # Get entity
        entity = self.__game_state.get_entity_from_list(self.__entity_id)

        if entity is None:
            raise ValueError("Entity does not exist!")

        # Verify currently equipped item
        current_item = entity.get_equipped_item(self.__item_slot)

        if current_item.item_id != self.__item_id:
            raise ValueError("Unexpected equipped item!")

        # Retrieve previously equipped equipment
        old_item = None

        if self.__old_item_id > 0:

            old_item = self.__game_state.remove_item_from_backpack(
                self.__entity_id,
                self.__old_item_id,
            )

            if old_item is None:
                raise ValueError("Previous item not found in backpack!")

        # Validate capacity when restoring an empty slot
        elif len(entity.get_info().backpack) >= entity.BACKPACK_SIZE:
            raise ValueError("Backpack is full!")

        # Restore previous equipment or empty slot
        try:
            removed_item = self.__game_state.equip_item(
                self.__entity_id,
                old_item,
                self.__item_slot,
            )

        except Exception:
            if old_item is not None:
                self.__game_state.add_item_to_backpack(
                    self.__entity_id,
                    old_item,
                )
            raise

        # Return swapped equipment to backpack
        try:
            self.__game_state.add_item_to_backpack(
                self.__entity_id,
                removed_item,
            )

        except Exception:
            self.__game_state.equip_item(
                self.__entity_id,
                removed_item,
                self.__item_slot,
            )

            if old_item is not None:
                self.__game_state.add_item_to_backpack(
                    self.__entity_id,
                    old_item,
                )
            raise

        # Recalculate entity stats
        self.__game_state.update_entity(self.__entity_id)

        # Restore original health
        entity.update_single_stat(
            "Health",
            self.__old_health,
        )

        # Restore original mana
        if self.__old_mana is not None:
            entity.update_single_stat(
                "Mana",
                self.__old_mana,
            )

        self.__game_state.mark_as_unsaved()
        self.__executed = False

    # Redo
    # Swaps the original equipment again
    # Params: None
    # Returns: None
    def redo(self):
        self.execute()

    # Get Name
    # Gets name of command
    # Params: None
    # Returns: str
    def get_name(self):
        return self.__name

    # Create Memento
    # Creates a memento of the command
    # Params: None
    # Returns: Command.Memento
    def create_memento(self):
        return Command.Memento(
            command_type="SwapItemCommand",
            data={
                "entity_id": self.__entity_id,
                "item_slot": self.__item_slot,
                "item_id": self.__item_id,
                "old_item_id": self.__old_item_id,
                "old_health": self.__old_health,
                "old_mana": self.__old_mana,
                "executed": self.__executed,
            },
        )

    # Restore
    # Restores the command based on its memento
    # Params: memento - Command.Memento
    #         game_state - GameState
    # Returns: None
    def restore(
        self, memento, game_state, game_state_manager=None, command_manager=None
    ):

        if memento.command_type != "SwapItemCommand":
            raise ValueError("Invalid SwapItemCommand memento!")

        self.__game_state = game_state
        self.__entity_id = memento.data["entity_id"]
        self.__item_slot = memento.data["item_slot"]
        self.__item_id = memento.data["item_id"]
        self.__old_item_id = memento.data["old_item_id"]
        self.__old_health = memento.data["old_health"]
        self.__old_mana = memento.data["old_mana"]
        self.__executed = memento.data["executed"]
        self.__name = "Swap"


# Use Item Command extends from Command
class UseItemCommand(Command):

    # Initialize Use Item Command
    def __init__(
        self, game_state, entity_id, item_id, command_manager, game_state_manager
    ):
        self.__game_state = game_state
        self.__entity_id = int(entity_id)
        self.__item_id = int(item_id)
        self.__name = "Use"
        self.__old_state = None
        self.__executed = False
        self.__command_manager = command_manager
        self.__game_state_manager = game_state_manager

    # Execute
    # Uses the specified consumable
    # Params: None
    # Returns: None
    def execute(self):
        if self.__executed:
            raise ValueError("Item has already been used!")

        # Retrieve actual consumable
        item = self.__game_state.get_item_from_backpack(
            self.__entity_id,
            self.__item_id,
        )

        if item is None:
            raise ValueError("Item not found in backpack!")

        if not isinstance(item, equipment.Consumable):
            raise ValueError("Item is not a consumable!")

        # Save original game state without command history
        self.__old_state = self.__game_state.create_memento(
            self.__command_manager,
            include_command_history=False,
        )

        # Use actual consumable
        try:
            self.__game_state.use_consumable(
                self.__entity_id,
                self.__item_id,
            )

        # Restore original state if consumption fails
        except Exception:
            self.__game_state.restore(
                self.__old_state,
                self.__command_manager,
                self.__game_state_manager,
                restore_command_history=False,
            )
            raise

        self.__executed = True

    # Undo
    # Restores the game state before consuming the item
    # Params: None
    # Returns: None
    def undo(self):
        if not self.__executed:
            raise ValueError("Item has not been used!")

        # Restore original state without replacing command history
        self.__game_state.restore(
            self.__old_state,
            self.__command_manager,
            self.__game_state_manager,
            restore_command_history=False,
        )

        self.__executed = False

    # Redo
    # Uses the original consumable again
    # Params: None
    # Returns: None
    def redo(self):
        self.execute()

    # Get Name
    # Gets name of command
    # Params: None
    # Returns: str
    def get_name(self):
        return self.__name

    # Create Memento
    # Creates a memento of the command
    # Params: None
    # Returns: Command.Memento
    def create_memento(self):
        return Command.Memento(
            command_type="UseItemCommand",
            data={
                "entity_id": self.__entity_id,
                "item_id": self.__item_id,
                "old_state": deepcopy(self.__old_state),
                "executed": self.__executed,
            },
        )

    # Restore
    # Restores the command based on its memento
    # Params: memento - Command.Memento
    #         game_state - GameState
    # Returns: None
    def restore(
        self, memento, game_state, game_state_manager=None, command_manager=None
    ):

        if memento.command_type != "UseItemCommand":
            raise ValueError("Invalid UseItemCommand memento!")

        self.__game_state = game_state
        self.__entity_id = memento.data["entity_id"]
        self.__item_id = memento.data["item_id"]
        self.__old_state = deepcopy(memento.data["old_state"])
        self.__executed = memento.data["executed"]
        self.__name = "Use"

        # Restore manager references
        self.__command_manager = command_manager
        self.__game_state_manager = game_state_manager

        # Convert serialized game state back into a memento
        if isinstance(self.__old_state, dict):
            self.__old_state = game_state_manager.data_to_memento(self.__old_state)


# Tick Command extends from Command
class TickCommand(Command):
    # Initialize Tick Command
    # Params:   game_state - GameState - Current game state
    # Returns: None
    def __init__(self, game_state, command_manager, game_state_manager):
        self.__game_state = game_state
        self.__name = "Tick"
        self.__old_state = None
        self.__executed = False
        self.__command_manager = command_manager
        self.__game_state_manager = game_state_manager
        self.__new_state = None

    # Execute
    # Advances the turn and updates all entity turn timers
    # Params: None
    # Returns: None
    def execute(self):

        # Preserve original game state
        if not self.__executed:
            self.__old_state = self.__game_state.create_memento(
                self.__command_manager,
                include_command_history=False,
            )

        # Process current turn
        self.__game_state.process_turn()

        # Preserve resulting game state
        self.__new_state = self.__game_state.create_memento(
            self.__command_manager,
            include_command_history=False,
        )

        # Mark command as executed
        self.__executed = True

    # Undo
    # Restores the game state before the turn was advanced
    # Params: None
    # Returns: None
    def undo(self):
        # Ensure command was executed
        if not self.__executed:
            raise ValueError("Tick has not been executed!")

        # Restore original state
        self.__game_state.restore(
            self.__old_state,
            self.__command_manager,
            self.__game_state_manager,
            restore_command_history=False,
        )

        # Mark command as undone
        self.__executed = False

    # Redo
    # Redo's the tick again after undoing
    # Params: None
    # Returns: None
    def redo(self):
        # Ensure command was undone
        if self.__executed:
            raise ValueError("Tick has already been executed!")

        # Ensure resulting state exists
        elif self.__new_state is None:
            raise ValueError("Tick has not been executed!")

        # Restore resulting game state
        self.__game_state.restore(
            self.__new_state,
            self.__command_manager,
            self.__game_state_manager,
            restore_command_history=False,
        )

        # Mark command as executed
        self.__executed = True

    # Get Name
    # Gets the command name
    # Params: None
    # Returns: string - Name of command
    def get_name(self):
        return self.__name

    # Create Memento
    # Creates a memento of the command
    # Params: None
    # Returns: Command Memento
    def create_memento(self):
        return Command.Memento(
            command_type="TickCommand",
            data={
                "old_state": deepcopy(self.__old_state),
                "executed": self.__executed,
                "new_state": deepcopy(self.__new_state),
            },
        )

    # Restore
    # Restores the command based on its memento
    # Params: memento - Command Memento
    #         game_state - GameState
    # Returns: None
    def restore(
        self, memento, game_state, game_state_manager=None, command_manager=None
    ):
        if memento.command_type != "TickCommand":
            raise ValueError("Invalid TickCommand memento!")

        self.__game_state = game_state
        self.__old_state = deepcopy(memento.data["old_state"])
        self.__name = "Tick"
        self.__executed = memento.data["executed"]
        self.__game_state_manager = game_state_manager
        self.__command_manager = command_manager
        self.__new_state = deepcopy(memento.data["new_state"])

        # Convert serialized game state back into a memento
        if isinstance(self.__old_state, dict):
            self.__old_state = game_state_manager.data_to_memento(self.__old_state)

        # Convert serialized state back into a Memento
        if isinstance(self.__new_state, dict):
            self.__new_state = game_state_manager.data_to_memento(self.__new_state)


# Init Map Command extends Command
class InitCommand(Command):
    def __init__(self, game_state, width, height, command_manager, game_state_manager):
        self.__game_state = game_state
        self.__width = int(width)
        self.__height = int(height)
        self.__name = "Init Map"
        self.__old_state = None
        self.__executed = False
        self.__command_manager = command_manager
        self.__game_state_manager = game_state_manager

    # Execute
    # Creates a new map
    # Params: None
    # Returns: None
    def execute(self):
        # Save current state before initializing map
        if not self.__executed:
            self.__old_state = self.__game_state.create_memento(
                self.__command_manager, include_command_history=False
            )

        # Reset map if one already exists
        if self.__game_state.is_map_created():
            self.__game_state.reset_map()

        # Create new map
        self.__game_state.create_grid(self.__width, self.__height)

        # Mark command as executed
        self.__executed = True

    # Undo
    # Restores the game state before the map was initialized
    # Params: None
    # Returns: None
    def undo(self):
        # Command has not been executed
        if not self.__executed:
            raise ValueError("Map has not been initialized!")

        # Restore previous game state
        self.__game_state.restore(
            self.__old_state,
            self.__command_manager,
            self.__game_state_manager,
            restore_command_history=False,
        )

        # Mark command as not executed
        self.__executed = False

    # Redo
    # Reinitializes the map
    # Params: None
    # Returns: None
    def redo(self):
        # Command has already been executed
        if self.__executed:
            raise ValueError("Map has already been initialized!")
        # Execute command again
        self.execute()

    # Get Name
    # Gets the name of the command
    # Params: None
    # Returns: name - string - Name of command
    def get_name(self):
        return self.__name

    # Create Memento
    # Creates a memento of the command
    # Params: None
    # Returns: Command Memento
    def create_memento(self):
        return Command.Memento(
            command_type="InitCommand",
            data={
                "width": self.__width,
                "height": self.__height,
                "old_state": deepcopy(self.__old_state),
                "executed": self.__executed,
            },
        )

    # Restore
    # Restores the command based on its memento
    # Params: memento - Command Memento
    #         game_state - GameState
    # Returns: None
    def restore(
        self, memento, game_state, game_state_manager=None, command_manager=None
    ):
        if memento.command_type != "InitCommand":
            raise ValueError("Invalid InitCommand memento!")

        self.__game_state = game_state
        self.__width = memento.data["width"]
        self.__height = memento.data["height"]
        self.__old_state = deepcopy(memento.data["old_state"])
        self.__name = "Init Map"
        self.__executed = memento.data["executed"]
        self.__game_state_manager = game_state_manager
        self.__command_manager = command_manager

        # Convert serialized game state back into a memento
        if isinstance(self.__old_state, dict):
            self.__old_state = game_state_manager.data_to_memento(self.__old_state)


# Save Command extends Commad
class SaveCommand(Command):
    def __init__(self, game_state, game_state_manager, filename, command_manager):
        self.__game_state = game_state
        self.__game_state_manager = game_state_manager
        self.__filename = filename
        self.__name = "Save"
        self.__executed = False
        self.__command_manager = command_manager

    # Execute
    # Saves the current game state to a file
    # Params: None
    # Returns: None
    def execute(self):
        # Save game state
        self.__game_state_manager.save_game(
            self.__game_state, self.__filename, self.__command_manager
        )

        # Mark command as executed
        self.__executed = True

    # Undo
    # Deletes the save file created by this command
    # Params: None
    # Returns: None
    def undo(self):
        pass
        """# Command has not been executed
        if not self.__executed:
            raise ValueError("Game has not been saved!")

        # Delete save file
        self.__game_state_manager.delete_save(self.__filename)

        # Mark command as not executed
        self.__executed = False"""

    # Redo
    # Saves the game state again
    # Params: None
    # Returns: None
    def redo(self):
        pass
        """# Command has already been executed
        if self.__executed:
            raise ValueError("Game has already been saved!")

        # Execute command again
        self.execute()"""

    # Get Name
    # Gets the name of the command
    # Params: None
    # Returns: name - string - Name of command
    def get_name(self):
        return self.__name

    # Is Undoable
    # Determines whether this command can be undone
    # Params: None
    # Returns: bool - Whether command is undoable
    def is_undoable(self):
        return False

    # Create Memento
    # Creates a memento of the command
    # Params: None
    # Returns: Command Memento
    def create_memento(self):
        return Command.Memento(
            command_type="SaveCommand",
            data={
                "filename": self.__filename,
                "executed": self.__executed,
            },
        )

    # Restore
    # Restores the command based on its memento
    # Params: memento - Command Memento
    #         game_state - GameState
    # Returns: None
    def restore(self, memento, game_state, game_state_manager, command_manager):
        if memento.command_type != "SaveCommand":
            raise ValueError("Invalid SaveCommand memento!")

        if game_state_manager is None:
            raise ValueError("GameStateManager is required to restore SaveCommand!")

        self.__game_state = game_state
        self.__game_state_manager = game_state_manager
        self.__filename = memento.data["filename"]
        self.__name = "Save"
        self.__executed = memento.data["executed"]
        self.__command_manager = command_manager


# Load Command extends Command
class LoadCommand(Command):
    def __init__(self, game_state, game_state_manager, filename, command_manager):
        self.__game_state = game_state
        self.__game_state_manager = game_state_manager
        self.__filename = filename
        self.__name = "Load"
        self.__memento = None
        self.__executed = False
        self.__command_manager = command_manager

    # Execute Command
    # Loads the saved game state
    # Params: None
    # Returns: None
    def execute(self):

        # Load saved game state
        self.__game_state_manager.load_game(
            self.__game_state,
            self.__filename,
            self.__command_manager,
        )

        # Mark command as executed
        self.__executed = True

    # Undo Command
    # Restores game state from before loading
    # Params: None
    # Returns: None
    def undo(self):
        pass
        """# Verify command was executed
        if not self.__executed:
            raise ValueError("Game has not been loaded!")

        # Restore previous game state
        self.__game_state.restore(
            self.__memento, self.__command_manager, self.__game_state_manager
        )

        # Mark command as undone
        self.__executed = False"""

    # Redo Command
    # Loads the saved game state again
    # Params: None
    # Returns: None
    def redo(self):
        pass
        """# Verify command was undone
        if self.__executed:
            raise ValueError("Game has already been loaded!")

        # Load saved game state again
        self.__game_state_manager.load_game(
            self.__game_state, self.__filename, self.__command_manager
        )

        # Mark command as executed
        self.__executed = True"""

    # Get Name
    # Gets the command name
    # Params: None
    # Returns: string - command name
    def get_name(self):
        return self.__name

    # Is Undoable
    # Determines whether this command can be undone
    # Params: None
    # Returns: bool - Whether command is undoable
    def is_undoable(self):
        return False

    # Create Memento
    # Creates a memento of the command
    # Params: None
    # Returns: Command Memento
    def create_memento(self):
        return Command.Memento(
            command_type="LoadCommand",
            data={
                "filename": self.__filename,
                "memento": deepcopy(self.__memento),
                "executed": self.__executed,
            },
        )

    # Restore
    # Restores the command based on its memento
    # Params: memento - Command Memento
    #         game_state - GameState
    # Returns: None
    def restore(
        self, memento, game_state, game_state_manager=None, command_manager=None
    ):
        if memento.command_type != "LoadCommand":
            raise ValueError("Invalid LoadCommand memento!")

        if game_state_manager is None:
            raise ValueError("GameStateManager is required to restore LoadCommand!")

        if command_manager is None:
            raise ValueError("CommandManager is required to restore LoadCommand!")

        self.__game_state = game_state
        self.__game_state_manager = game_state_manager
        self.__filename = memento.data["filename"]
        self.__memento = deepcopy(memento.data["memento"])
        self.__name = "Load"
        self.__executed = memento.data["executed"]
        self.__command_manager = command_manager


# Inspect Command extends from Command
class InspectCommand(Command):

    # Initialize Inspect Command
    def __init__(self, game_state, entity_id):
        self.__game_state = game_state
        self.__entity_id = int(entity_id)
        self.__name = "Inspect"

    # Execute
    # Displays information about the specified entity - Expanded to inspect all aspects of entity
    # Params: None
    # Returns: None
    def execute(self):
        entity_info = self.__game_state.get_entity_info_from_list(self.__entity_id)

        if entity_info is None:
            raise ValueError("Entity does not exist!")

        # Display basic entity information
        print(f"Id: {entity_info.id}")
        print(f"Type: {entity_info.e_type}")
        print(f"Position: {entity_info.position}")
        print(f"Health: {entity_info.health}/{entity_info.max_health}")
        print(f"Attack: {entity_info.attack}")
        print(f"Defence: {entity_info.defence}")
        print(f"Speed: {entity_info.speed}")
        print(f"Active Modifiers: {entity_info.active_modifiers}")

        # Display Mage-specific information
        if entity_info.e_type.lower() == "mage":
            print(f"Mana: {entity_info.mana}/{entity_info.max_mana}")
            print(f"Spell Power: {entity_info.spell_power}")

        # Display equipped items
        slots = ("Weapon", "Armor", "Accessory")

        for index, slot in enumerate(slots):
            item = entity_info.inventory[index]

            # Check for empty equipment slot
            if item is None or item.item_id == 0:
                print(f"{slot}: None")

            else:
                # Display equipment information
                print(f"{slot}: [{item.item_id}] " f"{item.rarity} {item.name}")

        # Display backpack capacity
        print(f"Backpack: {len(entity_info.backpack)}" f"/{Entity.BACKPACK_SIZE}")

    # Undo
    # No action required because this command does not modify game state
    # Params: None
    # Returns: None
    def undo(self):
        pass

    # Redo
    # Re-executes the inspect command
    # Params: None
    # Returns: None
    def redo(self):
        self.execute()

    # Get Name
    # Gets the name of the command
    # Params: None
    # Returns: name - String - command name
    def get_name(self):
        return self.__name

    # Is Undoable
    # Determines whether the command should be added to undo history
    # Params: None
    # Returns: bool - False if command cant be undone
    def is_undoable(self):
        return False


# Inventory Command extends from Command
class InventoryCommand(Command):

    # Initialize Inventory Command
    def __init__(self, game_state, entity_id):
        self.__game_state = game_state
        self.__entity_id = int(entity_id)
        self.__name = "Inventory"

    # Execute
    # Displays the inventory of the specified entity
    # Params: None
    # Returns: None
    def execute(self):
        # Get entity information
        entity_info = self.__game_state.get_entity_info_from_list(self.__entity_id)

        # Get entity for is_alive check
        entity = self.__game_state.get_entity_from_list(self.__entity_id)

        # Check if entity exists
        if entity_info is None:
            raise ValueError("Player entity does not exist!")

        # Display equipped items
        slots = ("Weapon", "Armor", "Accessory")

        for index, slot in enumerate(slots):
            item = entity_info.inventory[index]

            # Check for empty equipment slot
            if item is None or item.item_id == 0:
                print(f"{slot}: None")

            else:
                # Display equipment information
                print(f"{slot}: [{item.item_id}] " f"{item.rarity} {item.name}")

                # Display equipment effects
                for stat, value in item.effects:
                    print(f"    {stat}: {value}")

        # Display backpack slots
        print("Backpack Slots:")

        # Iterate through all backpack slots
        for index in range(Entity.BACKPACK_SIZE):

            # Check if slot contains an item
            if index < len(entity_info.backpack):
                item = entity_info.backpack[index]

                # Check for empty slot
                if item is None:
                    print(f"{index + 1}. Empty")
                    continue

                # Display item information
                print(f"{index + 1}. [{item.item_id}] " f"{item.rarity} {item.name}")

                # Display consumable effects
                if isinstance(item, equipment.ConsumableInfo):

                    # Display instant effects
                    for effect_type, effects in item.instant_effects:
                        for stat, value in effects:
                            suffix = "%" if effect_type == "Percent_modifiers" else ""

                            print(f"    Instant {stat}: {value}{suffix}")

                    # Display over time effects
                    for effect_type, effects in item.over_time_effects:
                        for stat, value in effects:
                            suffix = "%" if effect_type == "Percent_modifiers" else ""

                            print(f"    Over Time {stat}: {value}{suffix}")

                    # Display duration if applicable
                    if item.duration > 0:
                        print(f"    Duration: {item.duration} turns")

                # Display regular equipment effects
                else:
                    for stat, value in item.effects:
                        print(f"    {stat}: {value}")

            else:
                # Slot is empty
                print(f"{index + 1}. Empty")

    # Undo
    # No action required because this command does not modify game state
    # Params: None
    # Returns: None
    def undo(self):
        pass

    # Redo
    # Re-executes the inventory command
    # Params: None
    # Returns: None
    def redo(self):
        self.execute()

    # Get Name
    # Gets the name of the command
    # Params: None
    # Returns: name - String - command name
    def get_name(self):
        return self.__name

    # Is Undoable
    # Determines whether the command should be added to undo history
    # Params: None
    # Returns: bool - False because inventory does not modify game state
    def is_undoable(self):
        return False


# Tile Command extends from Command
class TileCommand(Command):

    # Initialize Tile Command
    def __init__(self, game_state, x, y):
        self.__game_state = game_state
        self.__x = x
        self.__y = y
        self.__name = "Tile"

    # Execute
    # Displays information about the tile at the specified grid position - included items present as well
    # Params: None
    # Returns: None
    def execute(self):
        # Ensure map exists
        if not self.__game_state.is_map_created():
            raise ValueError("Map does not exist!")

        # Check if x and y are valid integers
        elif not are_valid_ints(self.__x, self.__y):
            raise ValueError("x and y are not valid integers!")

        # Check if x and y exceed grid bounds
        elif not self.__game_state.is_valid_grid_position(self.__x, self.__y):
            raise ValueError("x and y exceed current grid bounds!")

        # Display coordinates
        print(f"Coordinate: {self.__x}, {self.__y}")

        # Get tile information
        current_tile_info = self.__game_state.get_game_tile_info(
            int(self.__x), int(self.__y)
        )

        if current_tile_info is None:
            raise ValueError("No tile exists at this position!")

        # Display tile type
        # Special case with shallowwater for proper capitalization
        if current_tile_info.tile_type.lower() == "shallowwater":
            print("Type: ShallowWater")
        else:
            print(f"Type: {current_tile_info.tile_type.capitalize()}")

        # Display passable
        print(f"Passable: {current_tile_info.passable}")

        # Display occupants
        if len(current_tile_info.occupants) == 0:
            print("Occupants: None")
        else:
            print(f"Occupants: {current_tile_info.occupants[0]}")

        # Display tile modifiers
        print(f"Modifiers: {current_tile_info.modifiers}")

        # Display loot on tile
        if len(current_tile_info.item_list) == 0:
            print("Items: None")

        else:
            print("Items:")

            # Iterate through all items on tile
            for item in current_tile_info.item_list:

                # Display item information
                print(f"    [{item.item_id}] " f"{item.rarity} {item.name}")

                # Display consumable effects
                if isinstance(item, equipment.ConsumableInfo):

                    # Display instant effects
                    for effect_type, effects in item.instant_effects:
                        for stat, value in effects:
                            suffix = "%" if effect_type == "Percent_modifiers" else ""

                            print(f"        Instant {stat}: {value}{suffix}")

                    # Display over time effects
                    for effect_type, effects in item.over_time_effects:
                        for stat, value in effects:
                            suffix = "%" if effect_type == "Percent_modifiers" else ""

                            print(f"        Over Time {stat}: {value}{suffix}")

                    # Display duration
                    if item.duration > 0:
                        print(f"        Duration: {item.duration} turns")

                else:
                    # Display equipment effects
                    for stat, value in item.effects:
                        print(f"        {stat}: {value}")

        # Get current dungeon floor information
        floor_info = self.__game_state.get_current_floor_info()

        # Check whether tile is an entrance or exit
        if floor_info is not None:
            position = (int(self.__x), int(self.__y))

            if position == floor_info.entrance:
                print("Dungeon Entrance: True")

            elif position == floor_info.exit:
                print("Dungeon Exit: True")

    # Undo
    # No action required because this command does not modify game state
    # Params: None
    # Returns: None
    def undo(self):
        pass

    # Redo
    # Re-executes the tile command
    # Params: None
    # Returns: None
    def redo(self):
        self.execute()

    # Get Name
    # Gets the name of the command
    # Params: None
    # Returns: name - String - command name
    def get_name(self):
        return self.__name

    # Is Undoable
    # Determines whether the command should be added to undo history
    # Params: None
    # Returns: bool - False because this command does not modify game state
    def is_undoable(self):
        return False


# State Info Command extends from Command
class StateInfoCommand(Command):

    # Initialize State Info Command
    def __init__(self, game_state):
        self.__game_state = game_state
        self.__name = "State-Info"

    # Execute
    # Displays information about the current game state
    # Params: None
    # Returns: None
    def execute(self):
        # Check that game state exists and is active
        if not self.__game_state.game_state_is_active():
            raise ValueError(" Game State is not initialized!")

        else:
            # Get game state information
            try:
                game_state_info = self.__game_state.get_game_state_info()

                # Display general game state information
                print(
                    f"ok: turn {game_state_info[0]}, "
                    f"entities: {game_state_info[1]}, "
                    f"saved: {str(game_state_info[2]).lower()}"
                )

                # Get current dungeon floor information
                floor_info = self.__game_state.get_current_floor_info()

                # Display dungeon floor information
                if floor_info is not None:
                    print(f"Floor: {floor_info.floor_number}")
                    print(f"Dimensions: " f"{floor_info.width} x {floor_info.height}")
                    print(f"Entrance: {floor_info.entrance}")
                    print(f"Exit: {floor_info.exit}")

            # Extensive error checking
            except (AttributeError, TypeError, ValueError) as error:
                raise error

    # Undo
    # No action required because this command does not modify game state
    # Params: None
    # Returns: None
    def undo(self):
        pass

    # Redo
    # Re-executes the state-info command
    # Params: None
    # Returns: None
    def redo(self):
        self.execute()

    # Get Name
    # Gets the name of the command
    # Params: None
    # Returns: name - String - command name
    def get_name(self):
        return self.__name

    # Is Undoable
    # Determines whether the command should be added to undo history
    # Params: None
    # Returns: bool - False because this command does not modify game state
    def is_undoable(self):
        return False


# History Command extends from Command
# Displays the number of commands in the undo and redo histories
class HistoryCommand(Command):

    # Initialize History Command
    # Params: command_manager - CommandManager - Command manager instance
    # Returns: None
    def __init__(self, command_manager):
        self.__command_manager = command_manager
        self.__name = "History"

    # Execute
    # Displays the undo and redo history counts
    # Params: None
    # Returns: None
    def execute(self):
        history_info = self.__command_manager.get_history_info()

        print(f"ok: undo_stack: {history_info[0]}, redo_stack: {history_info[1]}")

    # Undo
    # History is not an undoable command
    # Params: None
    # Returns: None
    def undo(self):
        pass

    # Redo
    # Re-displays the history information
    # Params: None
    # Returns: None
    def redo(self):
        self.execute()

    # Get Name
    # Returns name of command
    # Params: None
    # Returns: command name - String
    def get_name(self):
        return self.__name

    # Is Undoable
    # History is not an undoable command
    # Params: None
    # Returns: False
    def is_undoable(self):
        return False


# Undo Command extends from Command
# Reverses the last successfully executed command
class UndoCommand(Command):

    # Initialize Undo Command
    # Params: command_manager - CommandManager - Command manager instance
    # Returns: None
    def __init__(self, command_manager):
        self.__command_manager = command_manager
        self.__name = "Undo"

    # Execute
    # Reverses the last command in the undo history
    # Params: None
    # Returns: None
    def execute(self):
        is_undone, command_undone = self.__command_manager.undo_last_command()

        if is_undone:
            name = command_undone.get_name()
            print(f"ok: undone {name}!")
        else:
            print("error: undo_failed - No commands to undo!")

    # Undo
    # Undo commands cannot themselves be undone
    # Params: None
    # Returns: None
    def undo(self):
        pass

    # Redo
    # Repeats the undo operation
    # Params: None
    # Returns: None
    def redo(self):
        self.execute()

    # Get Name
    # Returns name of command
    # Params: None
    # Returns: command name - String
    def get_name(self):
        return self.__name

    # Is Undoable
    # Determines if it will be added to history
    # Params: None
    # Returns: False
    def is_undoable(self):
        return False


# Redo Command extends from Command
# Re-executes the most recently undone command
class RedoCommand(Command):

    # Initialize Redo Command
    # Params: command_manager - CommandManager - Command manager instance
    # Returns: None
    def __init__(self, command_manager):
        self.__command_manager = command_manager
        self.__name = "Redo"

    # Execute
    # Re-executes the last command in the redo history
    # Params: None
    # Returns: None
    def execute(self):
        is_redone, command_redone = self.__command_manager.redo_last_command()

        if is_redone:
            name = command_redone.get_name()
            print(f"ok: redone {name}!")
        else:
            print("error: redo_failed - No commands to redo!")

    # Undo
    # Redo commands cannot themselves be undone
    # Params: None
    # Returns: None
    def undo(self):
        pass

    # Redo
    # Repeats the redo operation
    # Params: None
    # Returns: None
    def redo(self):
        self.execute()

    # Get Name
    # Returns name of command
    # Params: None
    # Returns: command name - String
    def get_name(self):
        return self.__name

    # Is Undoable
    # Determines if it will be added to history
    # Params: None
    # Returns: False
    def is_undoable(self):
        return False


# State Command extends Command
# Displays the current behavioral state of an entity
class StateCommand(Command):

    # Initialize State Command
    def __init__(self, game_state, entity_id):
        self.__game_state = game_state
        self.__entity_id = int(entity_id)
        self.__name = "State"

    # Execute
    # Displays the entity's current behavioral state
    # Params: None
    # Returns: None
    def execute(self):
        # Get entity
        entity = self.__game_state.get_entity_from_list(self.__entity_id)

        if entity is None:
            raise ValueError("Entity does not exist!")

        # Get current behavioral state
        state_name = entity.get_entity_state_name()

        if state_name is None:
            raise ValueError("Entity does not have a behavioral state")

        # Success output
        print(f"ok: entity {self.__entity_id} state: {state_name}!")

    # Undo
    # Read-only command
    def undo(self):
        pass

    # Redo
    # Re-executes the query
    def redo(self):
        self.execute()

    # Get Name
    def get_name(self):
        return self.__name

    # Is Undoable
    def is_undoable(self):
        return False


# Force State Command extends Command
# Forces an enemy into a specified behavioral state
class ForceStateCommand(Command):

    # Initialize Force State Command
    def __init__(self, game_state, entity_id, state_name):
        self.__game_state = game_state
        self.__entity_id = int(entity_id)
        self.__state_name = state_name
        self.__name = "Force State"
        self.__old_state = None
        self.__executed = False

    # Execute
    # Forces the entity into the requested behavioral state
    def execute(self):
        # Get entity
        entity = self.__game_state.get_entity_from_list(self.__entity_id)

        if entity is None:
            raise ValueError("Entity does not exist!")

        # Ensure entity supports behavioral states
        if entity.get_entity_state_name() is None:
            raise ValueError("Entity does not have a behavioral state!")

        # Save original behavioral state for undo
        if self.__old_state is None:
            self.__old_state = entity.create_state_manager_memento()

        # Create state using the entity's state machine
        new_state = entity.create_entity_state(self.__state_name)

        entity.transition_entity_state(new_state)

        # Mark game as modified
        self.__game_state.mark_as_unsaved()

        self.__executed = True

        print(f"ok: entity {self.__entity_id} " f"transitioned to {self.__state_name}!")

    # Undo
    # Restores the entity's previous behavioral state
    def undo(self):
        if not self.__executed:
            raise ValueError("State has not been forced!")

        # Get entity
        entity = self.__game_state.get_entity_from_list(self.__entity_id)

        if entity is None:
            raise ValueError("Entity does not exist!")

        # Get previous state name
        old_state_name = self.__old_state.state_name

        # Create previous state using the entity's state machine
        old_state = entity.create_entity_state(old_state_name)

        # Restore old state
        entity.restore_previous_entity_state(old_state)

        # Mark game as modified
        self.__game_state.mark_as_unsaved()
        self.__executed = False

    # Redo
    # Forces the state again
    def redo(self):
        if self.__executed:
            raise ValueError("State has already been forced!")

        self.execute()

    # Get Name
    def get_name(self):
        return self.__name

    # Create Memento
    # Saves command information for persistence
    def create_memento(self):
        return Command.Memento(
            command_type="ForceStateCommand",
            data={
                "entity_id": self.__entity_id,
                "state_name": self.__state_name,
                "old_state": (
                    self.__old_state.state_name
                    if self.__old_state is not None
                    else None
                ),
                "executed": self.__executed,
            },
        )

    # Restore
    # Reconstructs the command from its Memento
    def restore(
        self, memento, game_state, game_state_manager=None, command_manager=None
    ):
        if not isinstance(memento, Command.Memento):
            raise TypeError("Invalid Force State Command memento!")

        if memento.command_type != "ForceStateCommand":
            raise ValueError("Incorrect Force State Command memento!")

        self.__game_state = game_state
        self.__entity_id = memento.data["entity_id"]
        self.__state_name = memento.data["state_name"]
        self.__executed = memento.data["executed"]
        self.__name = "Force State"

        old_state_name = memento.data["old_state"]

        self.__old_state = (
            Entity.StateManagerMemento(old_state_name)
            if old_state_name is not None
            else None
        )


# Simulate Command extends Command
# Evaluates an entity's AI behavior
class SimulateCommand(Command):

    # Initialize Simulate Command
    def __init__(self, game_state, entity_id, command_manager, game_state_manager):
        self.__game_state = game_state
        self.__entity_id = int(entity_id)
        self.__command_manager = command_manager
        self.__game_state_manager = game_state_manager
        self.__name = "Simulate"
        self.__old_state = None
        self.__executed = False

    # Execute
    # Evaluates the entity's behavioral state
    def execute(self):
        # Get entity
        entity = self.__game_state.get_entity_from_list(self.__entity_id)

        if entity is None:
            raise ValueError("Entity does not exist!")

        # Ensure entity has AI
        if entity.get_entity_state_name() is None:
            raise ValueError("Entity does not have a behavioral state!")

        # Save game state for undo
        if not self.__executed:
            self.__old_state = self.__game_state.create_memento(
                self.__command_manager, include_command_history=False
            )

        # Evaluate AI and execute current behavior
        try:
            result = entity.update_entity_state()
        except Exception:
            self.__game_state.restore(
                self.__old_state,
                self.__command_manager,
                self.__game_state_manager,
                restore_command_history=False,
            )
            raise

        # Mark game as modified
        self.__game_state.mark_as_unsaved()
        self.__executed = True

        # Print result returned by AI
        print(f"ok: simulated for {self.__entity_id} " f"command: {result}!")

    # Undo
    # Restores the game state before simulation
    def undo(self):
        if not self.__executed:
            raise ValueError("Simulation has not been executed!")

        self.__game_state.restore(
            self.__old_state,
            self.__command_manager,
            self.__game_state_manager,
            restore_command_history=False,
        )

        self.__game_state.mark_as_unsaved()
        self.__executed = False

    # Redo
    # Simulates the entity again
    def redo(self):
        if self.__executed:
            raise ValueError("Simulation has already been executed!")

        self.execute()

    # Get Name
    def get_name(self):
        return self.__name

    # Create Memento
    def create_memento(self):
        return Command.Memento(
            command_type="SimulateCommand",
            data={
                "entity_id": self.__entity_id,
                "old_state": deepcopy(self.__old_state),
                "executed": self.__executed,
            },
        )

    # Restore
    def restore(
        self, memento, game_state, game_state_manager=None, command_manager=None
    ):
        if not isinstance(memento, Command.Memento):
            raise TypeError("Invalid Simulate Command memento!")

        if memento.command_type != "SimulateCommand":
            raise ValueError("Incorrect Simulate Command memento!")

        self.__game_state = game_state
        self.__entity_id = memento.data["entity_id"]
        self.__old_state = deepcopy(memento.data["old_state"])
        self.__executed = memento.data["executed"]
        self.__game_state_manager = game_state_manager
        self.__command_manager = command_manager
        self.__name = "Simulate"

        # Convert serialized game state back into a memento
        if isinstance(self.__old_state, dict):
            self.__old_state = game_state_manager.data_to_memento(self.__old_state)


# Map Command extends Command
class MapCommand(Command):

    # Initialize Map Command
    def __init__(self, game_state):
        self.__game_state = game_state
        self.__renderer = DungeonMapRenderer()
        self.__name = "Map"

    # Execute
    # Displays the current dungeon map
    # Params: None
    # Returns: None
    def execute(self):

        # Generate current map
        rendered_map = self.__renderer.render_map(self.__game_state)

        # Display rendered map
        print(rendered_map)

    # Undo
    # No action required because this command does not modify game state
    # Params: None
    # Returns: None
    def undo(self):
        pass

    # Redo
    # Re-executes the map command
    # Params: None
    # Returns: None
    def redo(self):
        self.execute()

    # Get Name
    # Gets the name of the command
    # Params: None
    # Returns: name - String - command name
    def get_name(self):
        return self.__name

    # Is Undoable
    # Determines whether the command should be added to undo history
    # Params: None
    # Returns: bool - False because this command does not modify game state
    def is_undoable(self):
        return False


# Player Turn Command extends Command
class PlayerTurnCommand(Command):

    # Initialize Palyer Turn Command
    def __init__(
        self,
        game_state,
        command_manager,
        game_state_manager,
        action_command=None,
    ):
        self.__game_state = game_state
        self.__command_manager = command_manager
        self.__game_state_manager = game_state_manager
        self.__action_command = action_command

        # Set command name based on player action
        self.__name = (
            action_command.get_name() if action_command is not None else "Wait"
        )

        # Store game state before and after the turn
        self.__old_state = None
        self.__new_state = None

        # Track execution status
        self.__executed = False

    # Execute
    # Executes player action and processes the associated turn
    # Params: None
    # Returns: None
    def execute(self):
        # Ensure command has not already been executed
        if self.__executed:
            raise ValueError("Player turn has already been executed!")

        # Ensure game is not over
        elif self.__game_state.is_game_over():
            raise ValueError("Game is over!")

        # Capture game state before player action
        self.__old_state = self.__game_state.create_memento(
            self.__command_manager,
            include_command_history=False,
        )

        try:

            # Execute player action if one was provided
            if self.__action_command is not None:
                self.__action_command.execute()
            else:
                self.__game_state.record_action("Player waited.")

            # Process entity timers and enemy AI
            self.__game_state.process_turn()

            # Capture resulting game state
            self.__new_state = self.__game_state.create_memento(
                self.__command_manager,
                include_command_history=False,
            )

        # Restore original state if turn execution fails
        except Exception:

            self.__game_state.restore(
                self.__old_state,
                self.__command_manager,
                self.__game_state_manager,
                restore_command_history=False,
            )

            raise

        # Mark command as executed
        self.__executed = True

    # Undo
    # Restores the game state before the player performed their action
    # Params: None
    # Returns: None
    def undo(self):

        # Ensure command has been executed
        if not self.__executed:
            raise ValueError("Player turn has not been executed!")

        # Restore original game state
        self.__game_state.restore(
            self.__old_state,
            self.__command_manager,
            self.__game_state_manager,
            restore_command_history=False,
        )

        # Mark command as undone
        self.__executed = False

    # Redo
    # Restores the resulting game state without rerolling random events
    # Params: None
    # Returns: None
    def redo(self):

        # Ensure command has been undone
        if self.__executed:
            raise ValueError("Player turn has already been executed!")

        # Ensure resulting state exists
        elif self.__new_state is None:
            raise ValueError("Player turn has not been executed!")

        # Restore resulting game state
        self.__game_state.restore(
            self.__new_state,
            self.__command_manager,
            self.__game_state_manager,
            restore_command_history=False,
        )

        # Mark command as executed
        self.__executed = True

    # Get Name
    # Gets the command name
    # Params: None
    # Returns: str - Command name
    def get_name(self):
        return self.__name

    # Create Memento
    # Creates a snapshot of the player turn command
    # Params: None
    # Returns: Command Memento
    def create_memento(self):

        return Command.Memento(
            command_type="PlayerTurnCommand",
            data={
                "name": self.__name,
                "old_state": deepcopy(self.__old_state),
                "new_state": deepcopy(self.__new_state),
                "executed": self.__executed,
            },
        )

    # Restore
    # Restores a saved player turn command
    # Params:   memento - Command Memento
    #           game_state - GameState
    #           game_state_manager - GameStateManager
    #           command_manager - CommandManager
    # Returns: None
    def restore(
        self,
        memento,
        game_state,
        game_state_manager=None,
        command_manager=None,
    ):

        # Ensure correct command memento
        if memento.command_type != "PlayerTurnCommand":
            raise ValueError("Invalid PlayerTurnCommand memento!")

        # Restore manager references
        self.__game_state = game_state
        self.__game_state_manager = game_state_manager
        self.__command_manager = command_manager

        # Restore command information
        self.__name = memento.data["name"]
        self.__executed = memento.data["executed"]

        # Restore original and resulting game states
        self.__old_state = deepcopy(memento.data["old_state"])
        self.__new_state = deepcopy(memento.data["new_state"])

        # Convert serialized original state back into a memento
        if isinstance(self.__old_state, dict):
            self.__old_state = game_state_manager.data_to_memento(self.__old_state)

        # Convert serialized resulting state back into a memento
        if isinstance(self.__new_state, dict):
            self.__new_state = game_state_manager.data_to_memento(self.__new_state)

        # Original action is not needed for undo or redo
        self.__action_command = None


# Display UI Command extends Command
class DisplayUICommand(Command):

    # Init
    # Initializes the Display UI Command
    # Params: game_state - GameState
    # Returns: None
    def __init__(self, game_state):

        self.__game_state = game_state
        self.__dungeon_ui = DungeonUI()
        self.__name = "Display UI"

    # Execute
    # Displays the complete dungeon gameplay interface
    # Params: None
    # Returns: None
    def execute(self):

        clear_interactive_screen()
        print(self.__dungeon_ui.render_ui(self.__game_state))

    # Undo
    # Display UI Command is not undoable
    # Params: None
    # Returns: None
    def undo(self):
        pass

    # Redo
    # Displays the complete dungeon gameplay interface
    # Params: None
    # Returns: None
    def redo(self):
        self.execute()

    # Get Name
    # Gets the command name
    # Params: None
    # Returns: str - Command name
    def get_name(self):
        return self.__name

    # Is Undoable
    # Determines whether the command is undoable
    # Params: None
    # Returns: Bool - False
    def is_undoable(self):
        return False

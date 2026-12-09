"""
Author: Tony Pescatore
Major:  Computer Science
Creation Date: October 12, 2026
Due Date: Multiple Due Dates
Course: CPSC 520
Professor: Dr. Schwesinger
Assignment: Text Based RPG
Filename: game_state.py
Purpose: Record game state stats and house all functions and methods used by the game state.
"""

# Imports
from dataclasses import dataclass
from collections import deque
from action_log import ActionLog
from grid import Grid
from equipment import Consumable
from spell import get_spell
import entity as ent
import domain_library as dl
import equipment
from dungeon_floor import DungeonFloor
from dungeon_generator import DungeonGenerator
from dungeon_population_manager import DungeonPopulationManager

# CONSTANTS
PLAYER_ID = 1  # Always 1 as it is created first before anything else is created


# GamesState Class to handle game state stats
class GameState:

    # Init with necessary variables
    def __init__(self):
        self.__grid = None
        self.__current_floor = None
        self.__enemy_action_points = {}
        self.__action_log = ActionLog()
        self.__enemies_defeated = 0
        self.__entity_list = []  # List of real entity objects, not copies
        self.__entity_ids_issued = 1
        self.__map_created = False
        self.__turn_number = 1
        self.__is_saved = True
        self.__player_id = PLAYER_ID
        self.__dungeon_generator = DungeonGenerator()
        self.__item_ids_issued = 0
        self.__dungeon_population_manager = DungeonPopulationManager()

    # Memento class stores a snapshot of the GameState
    @dataclass(frozen=True)
    class Memento:
        grid_memento: object
        entity_mementos: tuple
        entity_ids_issued: int
        item_ids_issued: int
        map_created: bool
        turn_number: int
        is_saved: bool
        command_manager_memento: object
        floor_memento: object = None
        enemy_action_points: tuple = ()
        action_log_memento: ActionLog.Memento = ActionLog.Memento(())
        enemies_defeated: int = 0

    # Record Action
    # Records a gameplay event only during a dungeon run.
    # Params: message - str - Event description
    # Returns: None
    def record_action(self, message):
        if self.__current_floor is not None:
            self.__action_log.add_entry(self.__turn_number, message)
            self.mark_as_unsaved()

    # Get Action Log
    # Returns recent gameplay events.
    # Params: None
    # Returns: tuple
    def get_action_log(self):
        return self.__action_log.get_entries()

    # Is Map Created
    # True/False if map is created
    # Params: None
    # Returns Bool - True if map created
    def is_map_created(self):
        return self.__map_created

    # Reset Entity List Start
    # resets entity list back to empty to prevent errors with testing
    # Params: None
    # Return: None
    def reset_entity_list(self):
        self.__enemy_action_points = {}
        self.__entity_list = []

    # Reset ID Issuer Tracker Start
    # resets entity id issues number back to 1 to prevent errors with testing
    # Params: None
    # Return: None
    def reset_id_issuer_tracker(self):
        self.__entity_ids_issued = 1

    # Reset Turn Number Start
    # resets turn back to 1 to prevent errors with testing
    # Params: None
    # Return: None
    def reset_turn_number(self):
        self.__turn_number = 1

    # Advance Turn Start
    # Advances turn by one
    # Params: None
    # Return: None
    def advance_turn(self):
        self.__turn_number += 1
        print(f"ok: advanced to turn {self.__turn_number}!")
        self.mark_as_unsaved()

    # Mark As Unsaved Start
    # Sets is saved to False
    # Params: None
    # Return: None
    def mark_as_unsaved(self):
        self.__is_saved = False

    # Mark As Saved Start
    # Sets is saved to True
    # Params: None
    # Return: None
    def mark_as_saved(self):
        self.__is_saved = True

    # Mark Map Created
    # Marks map created as True
    # Params: None
    # Returns: None
    def mark_map_created(self):
        self.__map_created = True

    # Create grid
    # Creates grid/dungeon_floor for the game state
    # Params: width/height - ints - grid bounds
    # Returns: None
    def create_grid(self, width, height):
        # params checked before calling of method
        # Assign/Create grid
        self.__grid = Grid(width, height)
        # Set map created to True
        self.mark_map_created()
        # Unsaved
        self.mark_as_unsaved()

    # Create New Game
    # Starts a new run with a procedurally generated dungeon - Entities/Floors all cleared
    # Params:   width/height - ints - Grid dimensions
    #           player_type - str - Chosen player type (Warrior or Mage) > Defaults to "Warrior"
    # Returns: None
    def create_new_game(self, width, height, player_type="warrior"):
        # Player can only be a warrior or mage
        if not isinstance(player_type, str) or player_type.lower() not in (
            "warrior",
            "mage",
        ):
            raise ValueError("Player type must be Warrior or Mage")

        # Generate the first dungeon floor
        self.__current_floor = self.__dungeon_generator.generate(
            1,
            width,
            height,
        )

        # Get the generated floor's grid
        self.__grid = self.__current_floor.get_grid()

        # Reset all entities and run information
        self.__action_log.clear()
        self.__enemies_defeated = 0
        self.__enemy_action_points = {}
        self.__entity_list = []
        self.__turn_number = 1
        self.__entity_ids_issued = 1
        self.__item_ids_issued = 0

        # Spawn in the player at the generated entrance (entity_id = 1)
        entrance_x, entrance_y = self.__current_floor.get_info().entrance

        player_id = self.spawn_entity(
            entrance_x,
            entrance_y,
            player_type.lower(),
        )

        # Check that player was spawned correctly
        if player_id != PLAYER_ID:
            raise RuntimeError("Failed to create the starting player")

        # Mark the map as created
        self.mark_map_created()

        # Populate dungeon floor with enemies and randomized loot
        self.__dungeon_population_manager.populate_floor(self)

        # Mark the game as unsaved
        self.mark_as_unsaved()

    # Advance Floor
    # Generates the next floor and transfers the existing player entity
    # Params:   width/height - ints - New floor dimensions
    # Returns:  new_floor - DungeonFloor - Newly generated floor
    def advance_floor(self, width=None, height=None):
        # Ensure an active dungeon exists
        if self.__current_floor is None:
            raise ValueError("Cannot advance without an active dungeon floor")

        # Get current floor dimensions and information
        current_info = self.__current_floor.get_info()

        # Keep dimensions the same unless specified
        width = current_info.width if width is None else width
        height = current_info.height if height is None else height

        # Ensure the player exists
        player = self.get_entity_from_list(self.__player_id)

        if player is None:
            raise ValueError("No player entity exists!")

        # Get player information
        player_info = player.get_info()

        # Ensure entity is a player
        if player_info.e_type.lower() not in ("warrior", "mage"):
            raise ValueError("No player entity exists!")

        # Ensure player is alive
        if self.is_game_over():
            raise ValueError("Player is dead!")

        # Ensure dungeon floor has an exit
        if current_info.exit is None:
            raise ValueError("Dungeon floor does not have an exit!")

        # Ensure player is standing on the exit
        if tuple(player_info.position) != current_info.exit:
            raise ValueError("Player is not standing on the exit!")

        # Generate the next floor
        new_floor = self.__dungeon_generator.generate(
            current_info.floor_number + 1,
            width,
            height,
        )

        # Get the new floor's grid and entrance
        grid = new_floor.get_grid()
        entrance_x, entrance_y = new_floor.get_info().entrance

        # Move the existing player to the new entrance
        player.move_to(entrance_x, entrance_y)

        # Mark the entrance tile as occupied
        grid.occupy(
            entrance_x,
            entrance_y,
            player_info.id,
        )

        # Update the active floor and grid
        self.__current_floor = new_floor
        self.__grid = grid

        # Remove previous-floor enemies, keeping only the player
        self.__enemy_action_points = {}
        self.__entity_list = [player]

        # Reconnect the player's state manager
        player.reconnect_state_manager(self)

        # Update player stats for the new terrain
        player.update_stats(self)

        # Populate new dungeon floor with enemies and randomized loot
        self.__dungeon_population_manager.populate_floor(self)

        # Mark the game as unsaved
        self.mark_as_unsaved()

        self.record_action(
            f"Entered dungeon floor {new_floor.get_info().floor_number}."
        )

        # Return the new floor
        return new_floor

    # Reset Map
    # Resets map and all associated variables
    # Params: None
    # Returns: None
    def reset_map(self):
        self.__action_log.clear()
        self.__enemies_defeated = 0
        # Reset the active floor
        self.__current_floor = None
        # Reset Grid
        self.__grid = None
        # reset entity id counter
        self.__entity_ids_issued = 1
        # reset map created
        self.__map_created = False
        # Reset entity list
        self.__enemy_action_points = {}
        self.__entity_list = []

    # Get Current Floor
    # Returns the active DungeonFloor, or None if no game exists
    # Params:   None
    # Returns: current_floor - DungeonFloor or None
    def get_current_floor(self):
        return self.__current_floor

    # Get Current Floor Info
    # Returns immutable floor metadata or None
    # Params: None
    # Returns: current_floor.get_info - DungeonFloorInfo or None
    def get_current_floor_info(self):
        if self.__current_floor is None:
            return None
        return self.__current_floor.get_info()

    # Set Game Grid Tile
    # Sets tile in active game grid
    # Params:   x/y - ints - tile position
    #           tile_type - string - Type of tile to set
    # Returns: None
    def set_game_grid_tile(self, x, y, tile_type):
        self.__grid.set_tile(int(x), int(y), tile_type)
        self.mark_as_unsaved()

    # Is Grid Tile Occupied
    # Returns t/f if tile is occupied
    # Params: x/y - ints - tile position
    # Returns: bool - if tile is occupied > True
    def is_grid_tile_occupied(self, x, y):
        return self.__grid.is_occupied(int(x), int(y))

    # Is Tile Passable
    # Returns t/f is tile is passable
    # Params: x/y - ints - tile position
    # Returns: Bool - True if tile is passable, else False
    def is_tile_passable(self, x, y):
        return self.__grid.is_passable(int(x), int(y))

    # Get Game Tile Info
    # Returns tile in game grid
    # Params: x,y - ints - tile position
    # Returns: TileInfo - all info about the current tile
    def get_game_tile_info(self, x, y):
        return self.__grid.get_tile_info(int(x), int(y))

    # Is Within Range
    # Returns bool if tile is within range
    # Params:   start_x/start_y - ints - starting tile position
    #           target_x/target_y - ints - target tile position
    #           Range - int - range from tile
    # Returns:  Bool - True if within range, else False
    def is_within_range(self, start_x, start_y, target_x, target_y, range):
        return self.__grid.is_within_range(
            [start_x, start_y], [target_x, target_y], range
        )

    # Get entity id from tile
    # Gets the entity id from the tile
    # Params: x/y - ints - tile position
    # Returns: id - int - entity id
    def get_entity_id_from_tile(self, x, y):
        # Get tile info
        tile_info = self.__grid.get_tile_info(int(x), int(y))
        # None is occupants is 0
        if len(tile_info.occupants) == 0:
            return None
        else:
            return tile_info.occupants[0]

    # Get entity from list
    # Gets real entity from entity list
    # Params: id - int - entity ID
    # Returns: entity if it exists - immutable copy of entity, else None
    def get_entity_from_list(self, id):
        for entity in self.__entity_list:
            # Get entity info
            entity_info = entity.get_info()
            # temp_entity = entity
            if int(entity_info.id) == int(id):
                return entity
        return None

    # Get entity info from list
    # Gets entity info from entity list
    # Params: id - int - entity ID
    # Returns: entity info if it exists - immutable copy of entity, else None
    def get_entity_info_from_list(self, id):
        for entity in self.__entity_list:
            # Get entity info
            entity_info = entity.get_info()
            try:
                if int(entity_info.id) == int(id):
                    return entity_info
            except:
                return None

    # Process Tick For All Entities
    # Processes turn ticks for all entities
    # Params: None
    # Returns: List - entity IDs that should be removed from the grid
    def process_tick_for_all_entities(self):

        entities_to_remove = []

        for entity in self.__entity_list:

            # Get entity information
            entity_info = entity.get_info()

            # Prevent processing a dead player during dungeon runs
            if (
                self.__current_floor is not None
                and entity_info.id == self.__player_id
                and not entity.is_alive()
            ):
                continue

            # Process the entity's turn
            should_remove = entity.process_tick_on_entity()

            # If the entity should be removed
            if should_remove:
                entity_id = entity.get_info().id
                entities_to_remove.append(entity_id)

            # Update living entities after processing temporary buffs
            elif entity.is_alive():
                entity.update_stats(self)

        return entities_to_remove

    # Remove Entity From Game
    # Removes an entity from the board but keeps it in the entity list.
    # Params: entity_id - int - ID of entity to remove
    # Returns: None
    def remove_entity_from_game(self, entity_id):
        # Get entity info
        entity_info = self.get_entity_info_from_list(entity_id)

        # Check if entity exists
        if entity_info is None:
            return

        # Get grid position of entity
        entity_x = entity_info.position[0]
        entity_y = entity_info.position[1]

        # Clear tile occupant without deleting the entity
        self.__grid.clear_occupant(entity_x, entity_y, entity_info.id)
        # Find and remove the entity from the entity list
        for entity in self.__entity_list:
            if entity.get_info().id == entity_id:
                self.__entity_list.remove(entity)
                self.__enemy_action_points.pop(entity_id, None)
                break

    # Remove Defeated Entity
    # Removes a defeated entity and potentially generates loot
    # Params: entity_id - int - ID of defeated entity
    # Returns: None
    def remove_defeated_entity(self, entity_id):

        # Get entity
        entity = self.get_entity_from_list(entity_id)

        # Ensure entity exists
        if entity is None:
            return

        # Prevent removing the player during dungeon runs
        elif self.__current_floor is not None and entity_id == self.__player_id:
            return

        # Get entity information
        entity_info = entity.get_info()

        # Get entity type and position
        entity_type = entity_info.e_type.lower()
        x, y = entity_info.position

        # Get current dungeon floor information
        floor_info = self.get_current_floor_info()

        # Remove defeated entity from the game
        self.remove_entity_from_game(entity_id)

        # Mark game as unsaved
        self.mark_as_unsaved()

        # Only generate randomized drops during dungeon runs
        if floor_info is None:
            return

        # Prevent player entities from dropping loot
        elif entity_type in ("warrior", "mage"):
            return

        # Roll for enemy loot
        loot = self.__dungeon_population_manager.roll_enemy_loot(
            entity_type,
            floor_info.floor_number,
        )

        # Check if loot was generated
        if loot is not None:

            # Get item name and rarity
            item_name, rarity = loot

            # Spawn randomized equipment at defeated enemy's position
            self.spawn_loot(
                x,
                y,
                item_name,
                rarity,
            )

            self.record_action(
                f"{entity_info.e_type.capitalize()} [{entity_id}] dropped {rarity} {item_name} at ({x}, {y})."
            )

            # Display generated loot
            print(
                f"ok: {entity_info.e_type} dropped "
                f"{rarity} {item_name} at {x}, {y}!"
            )

    # Update Entity
    # Updates the matching entity
    # Params: id - int - entity ID
    # Returns: None
    def update_entity(self, id):
        entity = self.get_entity_from_list(id)
        if entity == None:
            pass
        else:
            entity.update_stats(self)
            self.mark_as_unsaved()

    # Is Valid Grid Position
    # Returns t/f is grid positon is valid
    # Params: x/y - ints - grid position
    # Returns: Bool - t/f - true if position is valid
    def is_valid_grid_position(self, x, y):
        # Get grid info
        grid_info = self.__grid.get_info()
        return Grid.is_valid_grid_position(grid_info, int(x), int(y))

    # Spawn Entity
    # Spawns entity for game grid
    # Params: x/y - ints - positions on grid
    #         entity_type - String - type of entity to spawn
    # Returns: id - int - entity id
    def spawn_entity(self, x, y, entity_type):

        # Ensure only one player exists during a dungeon run
        if self.__current_floor is not None and entity_type.lower() in (
            "warrior",
            "mage",
        ):

            # Check if a player already exists
            for existing_entity in self.__entity_list:
                existing_info = existing_entity.get_info()

                if existing_info.e_type.lower() in ("warrior", "mage"):
                    raise ValueError("Only one player entity is allowed!")

        # Spawn entity on grid
        spawned_entity = self.__grid.spawn_entity(
            int(x),
            int(y),
            entity_type,
            self.__entity_ids_issued,
        )

        # Check if entity was created successfully
        if spawned_entity is None:
            return None

        # Get newly assigned entity ID
        entity_id = self.__entity_ids_issued

        # Increment entity IDs issued
        self.__entity_ids_issued += 1

        # Add real entity object to list
        self.__entity_list.append(spawned_entity)

        # Initialize state manager for enemy entities
        spawned_entity.initialize_state_manager(self)

        # Apply dungeon scaling to enemies
        if self.__current_floor is not None and entity_type.lower() not in (
            "warrior",
            "mage",
        ):

            # Get current floor number
            floor_number = self.__current_floor.get_info().floor_number

            # Generate enemy scaling buff
            scaling_buff = self.__dungeon_population_manager.get_enemy_scaling_buff(
                floor_number
            )

            # Apply scaling buff if one was generated
            if scaling_buff is not None:
                spawned_entity.add_temp_buff(scaling_buff)

        # Update entity stats
        self.update_entity(entity_id)

        # Ensure newly spawned enemies start with full health
        if self.__current_floor is not None and entity_type.lower() not in (
            "warrior",
            "mage",
        ):

            # Get updated entity information
            entity_info = spawned_entity.get_info()

            # Set current health to scaled maximum health
            spawned_entity.update_single_stat(
                "Health",
                entity_info.max_health,
            )

        # Mark game as unsaved
        self.mark_as_unsaved()

        return entity_id

    # Spawn Loot
    # Spawns loot on game grid
    # Params:   x/y - ints - grid position
    #           Item_name - string - name of item to spawn
    #           Rarity - string - item rarity > default = common
    # Returns: None
    def spawn_loot(self, x, y, item_name, rarity="Common"):
        # Create new equipment instance
        item = self.create_item(item_name, rarity)

        # Add equipment to tile
        self.add_item_to_tile(x, y, item)

        # Mark game as  unsaved
        self.mark_as_unsaved()

    # Entities Exist
    # Returns t/f if entities exist
    # Params: None
    # Return: Bool - True if entites exist else False
    def entities_exists(self):
        if len(self.__entity_list) > 0:
            return True
        else:
            return False

    # Remove Item From Tile
    # Removes item from tiles item list
    # Params:   x/y - ints - tile position
    #           item_id - int - ID of item to remove
    # Returns: item - Equipment - item removed from tile
    def remove_item_from_tile(self, x, y, item_id):
        # Remove the specified item
        item = self.__grid.remove_item_from_tile_item_list(
            int(x),
            int(y),
            int(item_id),
        )
        # Mark game as unsaved if item was removed
        if item is not None:
            self.mark_as_unsaved()

        return item

    # Add Item From Tile
    # Adds item from tiles item list
    # Params:   x/y - ints - tile position
    #           item_name - Item - Item to add
    # Returns:  None
    def add_item_to_tile(self, x, y, item):
        # Ensure a valid equipment instance was provided
        if not isinstance(item, equipment.Equipment):
            raise TypeError("Invalid equipment instance!")

        # Prevent empty equipment slots from being added
        if item.item_id <= 0:
            raise ValueError("Invalid item ID!")

        # Add existing item to tile
        self.__grid.add_item_to_tile_item_list(
            int(x),
            int(y),
            item,
        )

        # Mark game as unsaved
        self.mark_as_unsaved()

    # Use Consumable
    # Uses a specific consumable from an entity's backpack
    # Params:   entity_id - int - ID of entity
    #           item_id - int - ID of consumable to use
    # Returns:  item - Consumable - Consumed equipment instance
    def use_consumable(self, entity_id, item_id):

        # Get entity
        entity = self.get_entity_from_list(entity_id)

        # Validate entity
        if entity is None:
            raise ValueError("Entity does not exist!")

        # Get existing item from backpack
        item = self.get_item_from_backpack(
            entity_id,
            item_id,
        )

        # Ensure item exists
        if item is None:
            raise ValueError("Item not found in backpack!")

        # Ensure item is a consumable
        if not isinstance(item, Consumable):
            raise ValueError("Item is not a consumable!")

        # Apply actual consumable effects
        Consumable.use_consumable(item, entity, self)

        # Remove consumed item from backpack
        self.remove_item_from_backpack(
            entity_id,
            item_id,
        )

        # Mark game as unsaved
        self.mark_as_unsaved()

        self.record_action(f"Entity {entity_id} used {item.name}.")
        return item

    # Move Entity
    # Moves entity to x, y
    # Params:   entity_id - Entity.id - id of entity to move
    #           x,y - ints - target tile position
    # Returns: None
    def move_entity(self, entity_id, x, y):
        # Needs entity object and read only object
        entity = self.get_entity_from_list(entity_id)
        entity_info = entity.get_info()
        self.__grid.occupy(x, y, entity_info.id)
        self.__grid.clear_occupant(
            entity_info.position[0], entity_info.position[1], entity_info.id
        )
        entity.move_to(x, y)
        # Update entity stats after move
        entity.update_stats(self)
        self.mark_as_unsaved()
        self.record_action(
            f"{entity_info.e_type.capitalize()} [{entity_id}] moved to ({x}, {y})."
        )

    # Attack Entity
    # Attacks entity with another entity
    # Params:   attacker_id - Entity.id - id of entity to attack with
    #           defender_id - Entity.id - id of entity to attack
    # Returns: None
    def attack_entity(self, attacker_id, defender_id):
        # Needs entity object
        attacker = self.get_entity_from_list(attacker_id)
        defender = self.get_entity_from_list(defender_id)
        # Attack
        was_alive = defender.is_alive()
        damage = attacker.attack_entity(defender)
        self.mark_as_unsaved()
        self.record_action(
            f"{attacker.get_info().e_type.capitalize()} [{attacker_id}] attacked {defender.get_info().e_type} [{defender_id}] for {damage:g} damage."
        )
        if was_alive and not defender.is_alive():
            self.record_enemy_defeat(defender_id)
            self.record_action(
                f"{defender.get_info().e_type.capitalize()} [{defender_id}] was defeated."
            )
        return damage

    # Cast Spell
    # Casts spell from entity to another entity
    # Params:   caster_id - Entity.id - id of entity to cast spell with
    #           target_id - Entity.id - id of entity to cast spell on
    #          spell_name - String - name of spell to cast
    # Returns: effect - string - String message about what the spell has done
    def cast_spell(self, caster_id, target_id, spell_name):
        # Get entity objects
        caster = self.get_entity_from_list(caster_id)
        target = self.get_entity_from_list(target_id)

        # Ensure entities exist
        if caster is None:
            raise ValueError("Casting entity does not exist!")

        elif target is None:
            raise ValueError("Targeted entity does not exist!")

        # Get caster information
        caster_info = caster.get_info()

        # Ensure caster is a Mage
        if not isinstance(caster_info, ent.MageInfo):
            raise ValueError("Entity is not a valid spellcaster!")

        # Get spell object and information
        spell = get_spell(spell_name.lower())
        spell_info = spell.get_info()

        # Ensure caster has enough mana
        if caster_info.mana < spell_info.mana_cost:
            raise ValueError("Not enough mana!")

        # Cast spell
        was_alive = target.is_alive()
        effect = spell.cast_spell(caster, target, self)

        # Deduct mana from caster
        caster.update_single_stat(
            "mana",
            caster_info.mana - spell_info.mana_cost,
        )

        # Mark game as unsaved
        self.mark_as_unsaved()

        self.record_action(
            f"Entity {caster_id} cast {spell_name} on entity {target_id}: {effect}"
        )
        if was_alive and not target.is_alive():
            self.record_enemy_defeat(target_id)
            self.record_action(
                f"{target.get_info().e_type.capitalize()} [{target_id}] was defeated."
            )
        return effect

    # Record Enemy Defeat
    # Counts a living enemy becoming defeated during a dungeon run.
    # Params: entity_id - int - Defeated entity ID
    # Returns: None
    def record_enemy_defeat(self, entity_id):
        if self.__current_floor is not None and entity_id != self.__player_id:
            self.__enemies_defeated += 1

    # Get Enemies Defeated
    # Returns the current run's combat defeat count.
    # Params: None
    # Returns: int
    def get_enemies_defeated(self):
        return self.__enemies_defeated

    # Update Single Entity Stat
    # Updates single entity stat based on entity info
    # Params:   entity_id - Entity.id - id of entity to update
    #           stat - String - stat to update
    #           value - int - value to update stat to
    # Returns: None
    def update_single_entity_stat(self, entity_id, stat, value):
        entity = self.get_entity_from_list(entity_id)
        entity.update_single_stat(stat, value)

    # Add Temp Buff To Entity
    # Adds temp buff to entity based on entity info
    # Params:   entity_id - Entity.id - id of entity to add buff to
    #           buff - dict - includes all buff attributes (name, effects, duration)
    # Returns: None
    def add_temp_buff_to_entity(self, entity_id, buff):
        entity = self.get_entity_from_list(entity_id)
        entity.add_temp_buff(buff)

    # Get Spell Info
    # Gets spellinfo from spell name
    # Params:   spell_name - string - name of spell\
    # Returns:  SpellInfo - All needed spell info
    def get_spell_info(self, spell_name):
        spell = get_spell(spell_name)
        return spell.get_info()

    # Get Game State Info
    # Returns the relevant game state information
    # Params: None
    # Returns: info - tuple - turn number, entity count, and svae status
    def get_game_state_info(self):
        return (self.__turn_number, len(self.__entity_list), self.__is_saved)

    # Game State Is Active
    # Returns true if game state is initialized
    # Params: None
    # Returns: Bool - True if game state exists, else false
    def game_state_is_active(self):
        return self.__grid is not None and self.__map_created

    # Create Memento
    # Creates memento of the game state
    # Params:   Command Manager Instance
    #           include_command_history - bool - determines if command history is saved as memento as well --> default true
    # Returns: Memento of the game state
    def create_memento(self, command_manager, include_command_history=True):
        # Save the Grid's state if a Grid exists
        grid_memento = None

        if self.__grid is not None:
            grid_memento = self.__grid.create_memento()

        # Save a Memento for each Entity
        entity_mementos = []

        for entity in self.__entity_list:
            entity_mementos.append(entity.create_memento())

        # Create command history memento if requested
        command_manager_memento = None

        if include_command_history:
            command_manager_memento = command_manager.create_memento()

        # Save current dungeon floor
        floor_memento = (
            self.__current_floor.create_memento()
            if self.__current_floor is not None
            else None
        )

        # Mark as saved - NOT YET --> REMOVE?
        # self.__is_saved = True

        return GameState.Memento(
            grid_memento=grid_memento,
            entity_mementos=tuple(entity_mementos),
            entity_ids_issued=self.__entity_ids_issued,
            item_ids_issued=self.__item_ids_issued,
            map_created=self.__map_created,
            turn_number=self.__turn_number,
            is_saved=self.__is_saved,
            command_manager_memento=command_manager_memento,
            floor_memento=floor_memento,
            enemy_action_points=tuple(sorted(self.__enemy_action_points.items())),
            action_log_memento=self.__action_log.create_memento(),
            enemies_defeated=self.__enemies_defeated,
        )

    # Restore Memento
    # Restores memento of the game state
    # Params:   memento - Memento - Contains all info for the game state to be restored
    #           command_manager - command manager instance
    #           game_state_manager - game state manager instance
    #           restore_command_history - bool - determines if command history should be restored --> default true
    # Returns: None
    def restore(
        self,
        memento,
        command_manager,
        game_state_manager,
        restore_command_history=True,
    ):
        # Ensure the provided Memento is valid
        if not isinstance(memento, GameState.Memento):
            raise TypeError("Invalid GameState Memento")

        if type(memento.enemies_defeated) is not int or memento.enemies_defeated < 0:
            raise ValueError("Invalid enemies defeated!")
        restored_log = ActionLog()
        restored_log.restore(memento.action_log_memento)

        # Recreate all Entities before changing the current GameState
        restored_entities = []

        for entity_memento in memento.entity_mementos:

            # Get the base Entity Memento for the saved entity.
            if isinstance(entity_memento, ent.Mage.Memento):
                base_memento = entity_memento.entity_memento
            else:
                base_memento = entity_memento

            # Get the Entity's saved position
            position = base_memento.position.data

            x = position[0]
            y = position[1]

            # Create the correct Entity subclass
            entity = ent.create_entity(
                base_memento.e_type,
                x,
                y,
                base_memento.entity_id,
            )

            # Ensure the Entity type is valid
            if entity is None:
                raise ValueError(f"Unable to restore Entity {base_memento.entity_id}")

            # Restore the Entity's saved state
            entity.restore(entity_memento)

            # Add the restored Entity to the new list
            restored_entities.append(entity)

        # Restore grid and dungeon floor
        restored_grid = None
        restored_floor = None

        # Restore dungeon floor if one exists
        if memento.floor_memento is not None:

            floor_memento = memento.floor_memento

            # Create dungeon floor
            restored_floor = DungeonFloor(
                floor_memento.floor_number,
                width=floor_memento.grid_memento.width,
                height=floor_memento.grid_memento.height,
            )

            # Restore dungeon floor and its grid
            restored_floor.restore(floor_memento)

            # Retrieve restored grid
            restored_grid = restored_floor.get_grid()

        # Restore standalone grid if no dungeon floor exists
        elif memento.grid_memento is not None:

            restored_grid = Grid(
                memento.grid_memento.width,
                memento.grid_memento.height,
            )

            restored_grid.restore(memento.grid_memento)

        # Replace the current GameState after restoration succeeds
        self.__current_floor = restored_floor
        self.__grid = restored_grid
        self.__entity_list = list(restored_entities)
        self.__enemy_action_points = dict(memento.enemy_action_points)
        self.__action_log = restored_log
        self.__enemies_defeated = memento.enemies_defeated
        self.__entity_ids_issued = memento.entity_ids_issued

        # Restore item ID counter
        if restore_command_history:
            self.__item_ids_issued = memento.item_ids_issued

        # Prevent reuse of previously issued IDs during undo
        else:
            self.__item_ids_issued = max(
                self.__item_ids_issued,
                memento.item_ids_issued,
            )

        self.__map_created = memento.map_created
        self.__turn_number = memento.turn_number
        self.__player_id = PLAYER_ID

        # Reconnect state managers after restoring entities
        for entity in self.__entity_list:
            entity.reconnect_state_manager(self)

        # Restore command history only when requested
        if restore_command_history:
            # Restore the Command Manager's history if one exists.
            if memento.command_manager_memento is not None:
                command_manager.restore(
                    memento.command_manager_memento,
                    self,
                    game_state_manager,
                    command_manager,
                )
            else:
                command_manager.clear_history()

        # Resets save status after restoration
        self.__is_saved = False

    # Undo Spawn
    # Undos a spawn and decreases the entity counter
    # Params: entity_id - int - entity to remove
    # Returns:
    def undo_spawn(self, entity_id):
        # Remove entity
        self.remove_entity_from_game(entity_id)
        # Reduce ids counter
        self.__entity_ids_issued -= 1

    # Restore Entity Health
    # Restores entity health when any damage is undone against the target
    # Params:   entity_id - int - id of target for the attack
    #           damage - int - damage to recover
    # Returns: None
    def restore_entity_health(self, entity_id, damage):
        # Get entity info
        entity = self.get_entity_from_list(entity_id)
        entity_info = entity.get_info()
        # Calculate new health value
        new_health = min(entity_info.max_health, entity_info.health + damage)
        # Update stats
        self.update_single_entity_stat(entity_id, "Health", new_health)

    # Undo Cast
    # Undos a spell cast
    # Params:   caster_id/Target_id - ints - ids corresponding to target and caster entities
    #           old_mana/old_health - ints - Values of stats used to reset the corresponding stat values
    # Returns:  None
    def undo_cast(self, caster_id, target_id, old_mana, old_health):
        # Restore caster mana
        self.update_single_entity_stat(caster_id, "Mana", old_mana)

        # Restore target health
        self.update_single_entity_stat(target_id, "Health", old_health)

        # Additional undo logic is needed here for temporary buffs and death status
        self.mark_as_unsaved()

    # Get Equipped Item Info
    # Gets the item info that is equipped to the given slot
    # Params:   entity_id - int - entity id
    #           item_slot - string - Item slot to get item info from
    # Returns:  item_info - EquipmentInfo - all needed item information
    def get_equipped_item_info(self, entity_id, item_slot):
        # Get entity info
        entity_info = self.get_entity_info_from_list(entity_id)

        # Get item slot value if an enum was provided
        if isinstance(item_slot, dl.EquipmentSlot):
            item_slot = item_slot.value

        # Find matching equipped item
        for item in entity_info.inventory:
            if item.slot.lower() == item_slot.lower():
                return item

        return None

    # Get Nearest Player
    # Gets player nearest to the entity
    # Params: entity_info - EntityInfo - The entity searching for a player
    # Returns: nearest_player - EntityInfo/None - Nearest living player information
    def get_nearest_player(self, entity_info):
        # Get entity position
        entity_x = entity_info.position[0]
        entity_y = entity_info.position[1]

        # Initialize nearest player variables
        nearest_player = None
        nearest_distance = float("inf")

        # Check if grid exists
        if self.__grid is None:
            return None

        # Search through all entities
        for entity in self.__entity_list:
            # Get entity information
            player_info = entity.get_info()

            # Only consider Warriors and Mages - Player entities
            if player_info.e_type.lower() not in ("warrior", "mage"):
                continue

            # Check if player is alive
            if not entity.is_alive():
                continue

            # Get player position
            player_x = player_info.position[0]
            player_y = player_info.position[1]

            # Calculate actual path distance accounting for walls
            distance = self.__grid.get_path_distance(
                [entity_x, entity_y],
                [player_x, player_y],
            )

            # Skip unreachable players
            if distance is None:
                continue

            # Check if this player is closer
            if distance < nearest_distance:
                nearest_distance = distance
                nearest_player = player_info

        # Return nearest reachable player information
        return nearest_player

    # Get Path Distance Between Entities
    # Gets the shortest path distance between two entities
    # Params: entity_info - EntityInfo - starting entity
    #         target_info - EntityInfo - target entity
    # Returns: distance - int/None - shortest distance or None
    def get_distance_between_entities(self, entity_info, target_info):
        if self.__grid is None:
            return None

        return self.__grid.get_path_distance(
            entity_info.position,
            target_info.position,
        )

    # Get Flee Position
    # Finds the farthest reachable tile from a target within movement speed
    # Params: entity_info - EntityInfo - fleeing entity
    #         target_info - EntityInfo - threatening entity
    # Returns: position - list/None - best escape position
    def get_flee_position(self, entity_info, target_info):
        # Check grid exists
        if self.__grid is None:
            return None

        # Search reachable, unoccupied tiles within effective movement speed
        start = tuple(entity_info.position)
        target = target_info.position
        speed = max(0, int(entity_info.speed))
        queue = deque([(start, 0)])
        visited = {start}
        best_position = None
        best_distance = abs(start[0] - target[0]) + abs(start[1] - target[1])

        while queue:
            position, steps = queue.popleft()
            if steps >= speed:
                continue
            for x, y in self.__grid.get_neighbors(position):
                neighbor = (x, y)
                if neighbor in visited or self.__grid.is_occupied(x, y):
                    continue
                visited.add(neighbor)
                queue.append((neighbor, steps + 1))
                distance = abs(x - target[0]) + abs(y - target[1])
                if distance > best_distance:
                    best_distance = distance
                    best_position = [x, y]

        return best_position

    # Get Shortest Path Between Entities
    # Gets the shortest reachable path between two entities
    # Params: entity_info - EntityInfo - starting entity information
    #         target_info - EntityInfo - target entity information
    # Returns: path - list/None - shortest path or None if unreachable
    def get_shortest_path_between_entities(self, entity_info, target_info):
        # Check grid exists
        if self.__grid is None:
            return None

        # Get shortest path
        return self.__grid.get_shortest_path(
            entity_info.position,
            target_info.position,
        )

    # Process AI For All Entities
    # Updates the behavioral state of all active AI entities
    # Params: None
    # Returns: None
    def process_ai_for_all_entities(self):
        if self.__current_floor is not None:
            self.__process_dungeon_ai()
            return

        # Snapshot entities before processing
        entity_ids = [entity.get_info().id for entity in self.__entity_list]

        # Process each entity
        for entity_id in entity_ids:

            # Stop processing AI if the player has died
            if self.is_game_over():
                break

            # Get entity
            entity = self.get_entity_from_list(entity_id)

            # Entity no longer exists
            if entity is None:
                continue

            # Get entity information
            entity_info = entity.get_info()

            # Skip entities without behavioral states
            if entity.get_entity_state_name() is None:
                continue

            # Skip dead entities
            is_dead = any(
                dict(buff).get("Name") == "Dead" for buff in entity_info.temp_buffs
            )

            if is_dead:
                continue

            # Update AI and execute behavior
            entity.update_entity_state()

    # Process Dungeon AI
    # Accumulates enemy action points and resolves actions in speed order.
    # Params: None
    # Returns: None
    def __process_dungeon_ai(self):
        if self.is_game_over():
            return

        player_speed = max(1, self.get_player_info().speed)
        enemies = []
        for entity in self.__entity_list:
            info = entity.get_info()
            if entity.get_entity_state_name() is None or not entity.is_alive():
                self.__enemy_action_points.pop(info.id, None)
                continue
            speed = max(0, info.speed)
            if speed == 0:
                continue
            self.__enemy_action_points[info.id] = (
                self.__enemy_action_points.get(info.id, 0) + speed
            )
            enemies.append((speed, info.id))

        # Faster enemies act first; ties are resolved by entity ID.
        enemies.sort(key=lambda entry: (-entry[0], entry[1]))

        # Resolve one action per eligible enemy per round.
        while not self.is_game_over():
            acted = False
            for _, entity_id in enemies:
                if self.is_game_over():
                    return
                entity = self.get_entity_from_list(entity_id)
                if entity is None or not entity.is_alive():
                    self.__enemy_action_points.pop(entity_id, None)
                    continue
                if entity.get_info().speed <= 0:
                    continue
                if self.__enemy_action_points.get(entity_id, 0) < player_speed:
                    continue
                self.__enemy_action_points[entity_id] -= player_speed
                previous_state = entity.get_entity_state_name()
                entity.update_entity_state()
                current_state = entity.get_entity_state_name()
                if previous_state != current_state:
                    self.record_action(
                        f"{entity.get_info().e_type.capitalize()} [{entity_id}]: {previous_state} -> {current_state}."
                    )
                acted = True
            if not acted:
                break

    # Generate Item ID
    # Generates a unique ID for a new equipment instance
    # Params: None
    # Returns: int - New item ID
    def generate_item_id(self):
        # First ID will start at 1 - consistent with entity IDs
        self.__item_ids_issued += 1

        # Mark game as unsaved
        self.mark_as_unsaved()

        return self.__item_ids_issued

    # Create Item
    # Creates a new equipment instance - excludes none-equipments
    # Params: item_name - str - Type of equipment to create
    #         rarity - str - Rarity of equipment
    # Returns: Equipment - Newly created equipment
    def create_item(self, item_name, rarity="Common"):

        # Ensure equipment name is valid
        if not isinstance(item_name, str):
            raise ValueError("Invalid equipment name!")

        # Normalize equipment name
        item_name = item_name.lower()

        # Prevent creation of empty equipment placeholders
        if item_name in (
            "none_wep",
            "none_armor",
            "none_acc",
        ):
            raise ValueError("Invalid equipment name!")

        # Ensure equipment name exists
        elif item_name not in equipment.get_equipment_names():
            raise ValueError("Invalid equipment name!")

        # Generate unique item ID
        item_id = self.generate_item_id()

        # Create equipment
        item = equipment.create_equipment(
            item_name,
            item_id,
            rarity,
        )

        # Validate equipment
        if item is None:
            raise ValueError("Invalid equipment name!")

        # Return newly created equipment
        return item

    # Add Item To Backpack
    # Adds an existing equipment instance to an entity's backpack
    # Params: entity_id - int - ID of receiving entity
    #         item - Equipment - Item to add
    # Returns: None
    def add_item_to_backpack(self, entity_id, item):

        # Get entity
        entity = self.get_entity_from_list(entity_id)

        # Validate entity
        if entity is None:
            raise ValueError("Entity does not exist!")

        # Validate equipment
        if not isinstance(item, equipment.Equipment):
            raise TypeError("Invalid equipment instance!")

        # Prevent empty equipment slots from being added
        if item.item_id <= 0:
            raise ValueError("Invalid item ID!")

        # Add existing equipment instance
        entity.add_item_to_backpack(item)

        # Mark game as unsaved
        self.mark_as_unsaved()

    # Remove Item From Backpack
    # Removes a specific item from an entity's backpack
    # Params: entity_id - int - ID of entity
    #         item_id - int - ID of item to remove
    # Returns: Equipment or None - Removed item
    def remove_item_from_backpack(self, entity_id, item_id):

        # Get entity
        entity = self.get_entity_from_list(entity_id)

        # Validate entity
        if entity is None:
            raise ValueError("Entity does not exist!")

        # Remove the specified equipment instance
        item = entity.remove_item_from_backpack(int(item_id))

        # Mark game as unsaved if item was removed
        if item is not None:
            self.mark_as_unsaved()

        return item

    # Get Item From Backpack
    # Retrieves a specific equipment instance from a backpack
    # Params: entity_id - int - ID of entity
    #         item_id - int - ID of item to retrieve
    # Returns: Equipment or None
    def get_item_from_backpack(self, entity_id, item_id):

        # Get entity
        entity = self.get_entity_from_list(entity_id)

        # Validate entity
        if entity is None:
            raise ValueError("Entity does not exist!")

        # Return matching equipment instance
        return entity.get_item_from_backpack(int(item_id))

    # Equip Item
    # Equips an existing equipment instance to an entity
    # Params: entity_id - int - ID of entity
    #         item - Equipment or None - Item to equip
    #         slot - str - Equipment slot
    # Returns: Equipment or None - Previously equipped item
    def equip_item(self, entity_id, item, slot):

        # Get entity
        entity = self.get_entity_from_list(entity_id)

        # Validate entity
        if entity is None:
            raise ValueError("Entity does not exist!")

        # Validate equipment
        if item is not None:
            if not isinstance(item, equipment.Equipment):
                raise TypeError("Invalid equipment instance!")

            # Consumables cannot be equipped
            if isinstance(item, Consumable):
                raise ValueError("Cannot equip a consumable!")

        # Equip existing equipment instance
        previous_item = entity.equip_item(item, slot)

        # Mark game as unsaved
        self.mark_as_unsaved()

        return previous_item

    # Get Grid Dimensions
    # Gets the dimensions of the currently active grid
    # Params: None
    # Returns: tuple or None - Width and height of current grid
    def get_grid_dimensions(self):

        # Ensure grid exists
        if self.__grid is None:
            return None

        # Get grid information
        grid_info = self.__grid.get_info()

        # Return grid dimensions
        return (grid_info.width, grid_info.height)

    # Process Turn
    # Processes entity timers, defeated entities, enemy AI, and advances the turn
    # Params: None
    # Returns: None
    def process_turn(self):
        # Process turn only while player is alive
        if not self.is_game_over():

            # Check if entities exist
            if self.entities_exists():

                # Process autonomous enemy AI
                self.process_ai_for_all_entities()

                # Process entity turn timers
                entities_to_remove = self.process_tick_for_all_entities()

                # Remove defeated entities and potentially generate loot
                for entity_id in entities_to_remove:
                    self.remove_defeated_entity(entity_id)

        # Advance the current turn
        self.advance_turn()

    # Is Game Over
    # Determines whether the player has died during a dungeon run
    # Params: None
    # Returns: Bool - True if the dungeon run is over
    def is_game_over(self):

        # Game over only applies to procedural dungeon runs
        if self.__current_floor is None:
            return False

        # Get player entity
        player = self.get_entity_from_list(self.__player_id)

        # Ensure player exists
        if player is None:
            return True

        # Get player information
        player_info = player.get_info()

        # Check player health and death status
        return player_info.health <= 0 or not player.is_alive()

    # Get Player Info
    # Gets information about the current player
    # Params: None
    # Returns: EntityInfo, MageInfo or None - Player information
    def get_player_info(self):

        # Ensure dungeon run exists
        if self.__current_floor is None:
            return None

        # Return player information
        return self.get_entity_info_from_list(self.__player_id)

    # Get All Entities Info
    # Gets information about all entities currently in the game
    # Params: None
    # Returns: Tuple - Information objects for all entities
    def get_all_entities_info(self):

        # Return immutable entity information
        return tuple(entity.get_info() for entity in self.__entity_list)

    # Get Available Movement Positions
    # Gets all positions that an entity can currently move to
    # Params: entity_id - int - ID of entity
    # Returns: List - List of valid (x, y) movement positions
    def get_available_movement_positions(self, entity_id):

        # Store available movement positions
        available_positions = []

        # Ensure map exists
        if not self.__map_created:
            return available_positions

        # Ensure dungeon run is not over
        elif self.is_game_over():
            return available_positions

        # Get entity
        entity = self.get_entity_from_list(entity_id)

        # Ensure entity exists and is alive
        if entity is None or not entity.is_alive():
            return available_positions

        # Get entity information
        entity_info = entity.get_info()

        # Get current entity position
        start_x, start_y = entity_info.position

        # Get entity movement range
        movement_range = int(entity_info.speed)

        # Ensure entity can move
        if movement_range <= 0:
            return available_positions

        # Get grid information
        grid_info = self.__grid.get_info()

        # Determine potential movement bounds
        min_x = max(0, start_x - movement_range)
        max_x = min(
            grid_info.width - 1,
            start_x + movement_range,
        )

        min_y = max(0, start_y - movement_range)
        max_y = min(
            grid_info.height - 1,
            start_y + movement_range,
        )

        # Iterate through potential movement positions
        for y in range(min_y, max_y + 1):
            for x in range(min_x, max_x + 1):

                # Skip current entity position
                if (x, y) == (start_x, start_y):
                    continue

                # Skip positions outside maximum possible range
                elif abs(x - start_x) + abs(y - start_y) > movement_range:
                    continue

                # Skip occupied tiles
                elif self.is_grid_tile_occupied(x, y):
                    continue

                # Skip impassable tiles
                elif not self.is_tile_passable(x, y):
                    continue

                # Ensure position is within movement range
                elif not self.is_within_range(
                    start_x,
                    start_y,
                    x,
                    y,
                    entity_info.speed,
                ):
                    continue

                # Add valid movement position
                available_positions.append((x, y))

        return available_positions

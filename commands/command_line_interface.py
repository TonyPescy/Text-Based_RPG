"""
Author: Tony Pescatore
Major:  Computer Science
Creation Date: September 3, 2026
Due Date: Multiple Due Dates
Course: CPSC 520
Professor: Dr. Schwesinger
Assignment: Text Based RPG
Filename: command_line_interface.py
Purpose: Run all public facing functions that the player will use to interact with the game. Handles user inputted commands and parses them accordingly.
"""

# Imports
from equipment import equipment  # Could be a cleaner import
import domain_library as dl
from grids import Grid, Tile
from entities import Entity, EntityInfo, MageInfo
from game.game_state_manager import GameStateManager
from game.game_state import GameState
from .command import (
    MoveCommand,
    SpawnCommand,
    SpawnLootCommand,
    AttackCommand,
    CastSpellCommand,
    SetTileCommand,
    PickupCommand,
    GiveItemCommand,
    DropItemCommand,
    SwapItemCommand,
    UseItemCommand,
    TickCommand,
    InitCommand,
    SaveCommand,
    LoadCommand,
    InspectCommand,
    InventoryCommand,
    TileCommand,
    StateInfoCommand,
    HistoryCommand,
    UndoCommand,
    RedoCommand,
    StateCommand,
    SimulateCommand,
    ForceStateCommand,
    MapCommand,
    PlayerTurnCommand,
    DisplayUICommand,
)
from .command_manager import CommandManager


# Handles all Command Line Interface commands for the game
class CLI:

    # CLI Constants
    DUNGEON_MASTER_COMMANDS = (  # Commands unavailable during standard dungeon runs
        "spawn",
        "give",
        "set",
        "force",
        "simulate",
    )
    GAME_OVER_BLOCKED_COMMANDS = (  # Commands that cannot be executed after a game over
        "move",
        "attack",
        "cast",
        "pickup",
        "drop",
        "swap",
        "use",
        "tick",
        "next",
        "spawn",
        "give",
        "set",
        "force",
        "simulate",
    )
    # Commands that will trigger automatic map + UI reload
    AUTO_UI_COMMANDS = (
        "move",
        "attack",
        "cast",
        "pickup",
        "drop",
        "swap",
        "use",
        "tick",
        "next",
        "undo",
        "redo",
    )

    # Initialize CLI
    def __init__(self):
        self.game_state = GameState()
        self.game_state_manager = GameStateManager()
        self.command_manager = CommandManager()

    # Process Command Start
    # Handles all commands that user can write
    # Params: command - string - The command entered by the user
    # Return: None
    def process_command(self, command):
        # Split command into command_pieces for use in match statements and the associated methods
        command_pieces = command.lower().split()

        # Check for empty command
        if not command_pieces:
            print("error: Empty command!")
            return

        # Dictionary with command handlers
        command_handlers = {
            "init": self.process_init_command,
            "set": self.process_set_command,
            "spawn": self.process_spawn_command,
            # "equip": self.process_equip_command,
            "inventory": self.process_inventory_command,
            "inspect": self.process_inspect_command,
            "tile": self.process_tile_command,
            "pickup": self.process_pickup_item_command,
            "give": self.process_give_item_command,
            "drop": self.process_drop_item_command,
            "swap": self.process_swap_item_command,
            "use": self.process_use_item_command,
            "move": self.process_move_command,
            "attack": self.process_attack_command,
            "cast": self.process_cast_command,
            "tick": self.process_tick_command,
            "save": self.process_save_command,
            "load": self.process_load_command,
            "state-info": self.process_state_info_command,
            "undo": self.process_undo_command,
            "redo": self.process_redo_command,
            "history": self.process_history_command,
            "state": self.process_state_command,
            "simulate": self.process_simulate_command,
            "force": self.process_force_state_command,
            "new": self.process_new_game_command,
            "next": self.process_next_floor_command,
            "map": self.process_map_command,
            "ui": self.process_ui_command,
        }

        # Match handler to command
        handler = command_handlers.get(command_pieces[0])

        # Check for unknown command
        if handler is None:
            print("error: Unknown command!")
            return

        # Prevent gameplay commands after the player dies
        elif (
            self.game_state.is_game_over()
            and command_pieces[0] in self.GAME_OVER_BLOCKED_COMMANDS
        ):
            print("error: Game is over!")
            return
        # Prevent Dungeon Master commands during dungeon runs
        elif (
            self.game_state.get_current_floor_info() is not None
            and command_pieces[0] in self.DUNGEON_MASTER_COMMANDS
        ):
            print(f"error: {command_pieces[0]} is not available during dungeon runs!")
            return

        # Store game-over status before processing command
        was_game_over = self.game_state.is_game_over()

        # Store dungeon floor information before processing command
        previous_floor_info = self.game_state.get_current_floor_info()

        # Store previous turn number
        previous_turn = None

        if previous_floor_info is not None:
            previous_turn = self.game_state.get_game_state_info()[0]

        # Process Command
        handler(command_pieces)

        # Get updated dungeon floor information
        current_floor_info = self.game_state.get_current_floor_info()

        # Check if currently playing a dungeon run
        if current_floor_info is not None:

            # Check if command may require automatic UI display
            if command_pieces[0] in self.AUTO_UI_COMMANDS:

                # Get current turn number
                current_turn = self.game_state.get_game_state_info()[0]

                # Determine if dungeon floor changed
                floor_changed = (
                    previous_floor_info is None
                    or previous_floor_info.floor_number
                    != current_floor_info.floor_number
                )

                # Determine if turn changed
                turn_changed = previous_turn != current_turn

                # Display updated UI if game progressed
                if floor_changed or turn_changed:

                    # Create Display UI Command
                    ui_command = DisplayUICommand(self.game_state)

                    # Execute Display UI Command
                    self.command_manager.execute_command(ui_command)

        # Check if the player's run has ended
        if self.game_state.is_game_over() and not was_game_over:
            self.display_game_over()

    # Process Init Command Start
    # Creates a map if one does not already exist
    # Params: command_pieces - list - list of strings that make up the command
    # Returns: None
    def process_init_command(self, command_pieces):
        # Test for valid amount of command pieces and full command
        if len(command_pieces) == 4 and command_pieces[1] == "map":
            # Assign width and height
            width = command_pieces[2]
            height = command_pieces[3]
        else:
            print("error: map_init_failed due to invalid arguments.")
            return
        # width and height are not valid ints
        if not dl.are_valid_ints(width, height):
            print("error: map_init_failed - Width and height are not valid integers!")
            return
        # width and heigth within bounds
        elif not Grid.within_bounds(width, height):
            print(
                "error: map_init_failed - Width and height exceed bound minimum and maximum!"
            )
            return

        """# Map already created
        elif self.game_state.is_map_created():
            # Reset map and continue
            self.game_state.reset_map()"""

        # Valid inputs
        # Create Command
        command = InitCommand(
            self.game_state,
            width,
            height,
            self.command_manager,
            self.game_state_manager,
        )
        # Execute Command
        self.command_manager.execute_command(command)
        # Success Message
        print(f"ok: map_initialized width: {width} height: {height}!")

    # Process set command
    # Sets tile at given position
    # Params: command_pieces - list - list of strings that make up the command
    # Returns: None
    def process_set_command(self, command_pieces):
        # Test for valid amount of command pieces and correct commands/typing
        if len(command_pieces) == 5 and command_pieces[1] == "tile":
            # Set variables
            x = command_pieces[2]
            y = command_pieces[3]
            tile_type = command_pieces[4]
        else:
            print("error: set_tile_failed - Invalid arguments!")
            return

        # checks if map was created
        if not self.game_state.is_map_created():
            print("error: tile_set_failed - Map does not exist!")
        # x and y are not valid ints
        elif not dl.are_valid_ints(x, y):
            print("error: set_tile_failed - x and y are not valid integers!")
        # x and y exceeds current grid bounds
        elif not self.game_state.is_valid_grid_position(x, y):
            print("error: set_tile_failed - x and y exceed current grid bounds!")
        # tile is not valid
        elif not Tile.is_valid_tile(tile_type):
            print("error: set_tile_failed - Tile type provided was invalid!")

        else:
            # Create Command
            command = SetTileCommand(self.game_state, x, y, tile_type)

            # Execute command
            self.command_manager.execute_command(command)
            # success output -  with special case for shallowwater
            if tile_type.lower() == "shallowwater":
                print(f"ok: tile_set {x}, {y} type: ShallowWater!")
            else:
                print(f"ok: tile_set {x}, {y} type: {tile_type.capitalize()}!")

    # Spawns an entity or loot at designated position
    # Params: command_pieces - list - list of strings that make up the command
    # Return: None
    def process_spawn_command(self, command_pieces):
        # Test for valid amount of command pieces and correct commands/typing
        if len(command_pieces) == 4 and dl.is_valid_entity(command_pieces[1]):
            x = command_pieces[2]
            y = command_pieces[3]
            entity_type = command_pieces[1]

            # Spawn entity
            self.spawn_entity_for_cli(x, y, entity_type)

        elif len(command_pieces) in (5, 6) and command_pieces[1] == "loot":
            # Set variables
            item_name = command_pieces[2]
            x = command_pieces[3]
            y = command_pieces[4]

            # Get rarity if provided, otherwise default to Common
            rarity = (
                command_pieces[5].capitalize() if len(command_pieces) == 6 else "Common"
            )

            # Spawn loot
            self.spawn_loot_for_cli(item_name, x, y, rarity)

        else:
            print("error: spawn_failed - Invalid arguments!")
            return

    # Process Inventory Command Start
    # displays current inventory to user
    # Player system is not added yet so will default player to be first entity created entity_list[0]
    # Params: command_pieces - list - list of strings that make up the command
    # Return: None
    def process_inventory_command(self, command_pieces):
        if len(command_pieces) != 2:
            print("error: inventory_failed - Invalid command!")
            return
        else:
            # Validate e_id as int
            try:
                e_id = int(command_pieces[1])
            except ValueError:
                print("error: inventory - Entity id is not valid integer!")
                return
        try:
            command = InventoryCommand(self.game_state, e_id)
            self.command_manager.execute_command(command)
        except ValueError as error:
            print(f"error: inventory_failed - {error}")

    # Process Inspect Command Start
    # Inspects entity with given ID
    # Params:   command_pieces - list - list of strings that make up the command
    # Return: None
    def process_inspect_command(self, command_pieces):
        # Test for valid amount of command pieces
        if len(command_pieces) == 2:
            # Run inspect with entity ID
            e_id = command_pieces[1]
        else:
            print("error: inspect_failed - Invalid arguments!")
            return

        # Ensure entities exists
        if not self.game_state.entities_exists():
            print("error: inspect_failed - No entities exist yet!")
            return

        # Validate e_id as int
        try:
            e_id = int(e_id)
        except ValueError:
            print("error: inspect_failed - Entity id is not valid integer!")
            return

        entity_info = self.game_state.get_entity_info_from_list(e_id)
        # Error message for entity existence
        if entity_info is None:
            print("error: inspect_failed - Entity does not exist!")
            return
        # Check to see if entity is dead
        elif not Entity.is_alive_from_info(entity_info):
            print("error: inspect_failed - Player entity is dead!")
            return

        # update entity stats - in case changes occurred
        # self.game_state.update_entity(entity_info.id)
        command = InspectCommand(self.game_state, entity_info.id)

        self.command_manager.execute_command(command)

    # Process Tile Command Start
    # Will describe the tile at the given grid position
    # Params: command_pieces - list - list of strings that make up the command
    # Returns: None
    def process_tile_command(self, command_pieces):
        # Test for valid amount of command pieces and correct commands/typing
        if len(command_pieces) == 3:
            # Run spawn with x and y - position checked in grid functions
            x = command_pieces[1]
            y = command_pieces[2]
        else:
            print("error: tile_failed - Invalid command!")
            return

        try:
            command = TileCommand(self.game_state, command_pieces[1], command_pieces[2])

            self.command_manager.execute_command(command)

        except ValueError as error:
            print(f"error: tile_failed - {error}")

    # Process Pickup Item Command
    # Handles picking up of items at position of entity's id
    # Params: command_pieces - list - list of strings that make up the command
    # Returns: None
    def process_pickup_item_command(self, command_pieces):
        # Test for valid amount of command pieces and correct commands/typing
        if len(command_pieces) == 3:
            # assign commands
            entity_id = command_pieces[1]
            item_id = command_pieces[2]
        else:
            print("error: pickup_failed - Invalid command!")
            return

        # Ensure map exists
        if not self.game_state.is_map_created():
            print("error: pickup_failed - Map does not exist!")
            return

        # Ensure entity ID is a valid integer
        elif not dl.are_valid_ints(entity_id):
            print("error: pickup_failed - Entity does not exist!")
            return

        # Get entity
        entity_info = self.game_state.get_entity_info_from_list(int(entity_id))

        # ensure entity_id is valid and within list
        if not (
            (isinstance(entity_info, EntityInfo) or isinstance(entity_info, MageInfo))
            and entity_id == str(entity_info.id)
        ):
            print("error: pickup_failed - Entity does not exist!")
            return
        # Prevent controlling enemies during dungeon runs
        elif (
            self.game_state.get_current_floor_info() is not None and entity_info.id != 1
        ):
            print("error: pickup_failed - Cannot control enemy entities!")
            return
        # Ensure item ID is valid
        elif not dl.are_valid_ints(item_id) or int(item_id) <= 0:
            print("error: pickup_failed - Item ID is not valid!")
            return

        # Convert item ID to integer
        item_id = int(item_id)

        # Assign variables
        entity_x = entity_info.position[0]
        entity_y = entity_info.position[1]

        # Ensure entity is alive
        if not Entity.is_alive_from_info(entity_info):
            print("error: pickup_failed - Entity is dead!")
            return

        # Check for backpack space
        if len(entity_info.backpack) >= Entity.BACKPACK_SIZE:
            print("error: pickup_failed - Backpack if full!")
            return

        # Find the item at the entity's location
        ent_tile_info = self.game_state.get_game_tile_info(entity_x, entity_y)

        if ent_tile_info is None:
            print("error: pickup_failed - No tile found!")
            return

        # Get tile item
        tile_item = None

        for item in ent_tile_info.item_list:
            if item.item_id == item_id:
                tile_item = item
                break

        # Ensure item is on the tile
        if tile_item is None:
            print("error: pickup_failed - Item not in tiles item list!")
            return

        else:  # item is present and there is backpack space - pickup
            # Create Command
            command = PickupCommand(
                self.game_state,
                entity_info.id,
                item_id,
            )

            # Execute complete player turn during dungeon runs
            if self.game_state.get_current_floor_info() is not None:
                turn_command = PlayerTurnCommand(
                    self.game_state,
                    self.command_manager,
                    self.game_state_manager,
                    command,
                )

                self.command_manager.execute_command(turn_command)

            # Execute regular command for standalone maps
            else:
                self.command_manager.execute_command(command)

            # Success message
            print(f"ok: picked_up {tile_item.name} into backpack!")

    # Process Give Item Command
    # Gives matching entity the provided item
    # Params: command_pieces - list - list of strings that make up the command
    # Returns: None
    def process_give_item_command(self, command_pieces):
        # Test for valid amount of command pieces and correct commands/typing
        if len(command_pieces) in (3, 4):
            # assign commands
            entity_id = command_pieces[1]
            item_name = command_pieces[2]

            # Get rarity if provided
            rarity = (
                command_pieces[3].capitalize() if len(command_pieces) == 4 else "Common"
            )

        else:
            print("error: give_failed - Invalid command!")
            return

        # Ensure map exists
        if not self.game_state.is_map_created():
            print("error: give_failed - Map does not exist!")
            return

        # Ensure entity ID is a valid integer
        elif not dl.are_valid_ints(entity_id):
            print("error: give_failed - Entity does not exist!")
            return

        # Get entity
        entity_info = self.game_state.get_entity_info_from_list(int(entity_id))

        # ensure entity_id is valid and within list
        if not (
            (isinstance(entity_info, EntityInfo) or isinstance(entity_info, MageInfo))
            and entity_id == str(entity_info.id)
        ):
            print("error: give_failed - Entity does not exist!")
            return

        # ensure item_name is valid
        elif item_name.lower() not in (
            name.lower() for name in equipment.get_equipment_names()
        ):
            print("error: give_failed - Item name not found!")
            return

        # Ensure empty equipment placeholders cannot be given
        elif item_name.lower() in ("none_wep", "none_armor", "none_acc"):
            print("error: give_failed - Item name not found!")
            return

        # Ensure rarity is valid
        elif rarity not in equipment.RARITY_CONFIG:
            print("error: give_failed - Invalid equipment rarity!")
            return

        # Ensure entity is alive
        if not Entity.is_alive_from_info(entity_info):
            print("error: give_failed - Entity is dead!")
            return

        # Check for backpack space
        if len(entity_info.backpack) >= Entity.BACKPACK_SIZE:
            print("error: give_failed - Backpack if full!")
            return

        else:
            # Create Command
            command = GiveItemCommand(
                self.game_state,
                entity_info.id,
                item_name,
                rarity,
            )

            # Execute command
            self.command_manager.execute_command(command)

            # Success message
            print(f"ok: added {item_name} to {entity_info.id}'s backpack!")

    # Process Drop Item Command
    # Drop matching entitys provided item
    # Params: command_pieces - list - list of strings that make up the command
    # Returns: None
    def process_drop_item_command(self, command_pieces):
        # Test for valid amount of command pieces and correct commands/typing
        if len(command_pieces) == 3:
            # assign commands
            entity_id = command_pieces[1]
            item_id = command_pieces[2]
        else:
            print("error: drop_failed - Invalid command!")
            return

        # Ensure map exists
        if not self.game_state.is_map_created():
            print("error: drop_failed - Map does not exist!")
            return

        # Ensure entity ID is a valid integer
        elif not dl.are_valid_ints(entity_id):
            print("error: drop_failed - Entity does not exist!")
            return

        # Get Entity
        entity_info = self.game_state.get_entity_info_from_list(int(entity_id))

        # ensure entity_id is valid and within list
        if not (
            (isinstance(entity_info, EntityInfo) or isinstance(entity_info, MageInfo))
            and entity_id == str(entity_info.id)
        ):
            print("error: drop_failed - Entity does not exist!")
            return
        # Prevent controlling enemies during dungeon runs
        elif (
            self.game_state.get_current_floor_info() is not None and entity_info.id != 1
        ):
            print("error: drop_failed - Cannot control enemy entities!")
            return

        # Ensure item ID is valid
        elif not dl.are_valid_ints(item_id) or int(item_id) <= 0:
            print("error: drop_failed - Item ID is not valid!")
            return

        # Convert item ID to integer
        item_id = int(item_id)

        # Ensure entity is alive
        if not Entity.is_alive_from_info(entity_info):
            print("error: drop_failed - Entity is dead!")
            return

        # Find item in backpack
        item = None

        for temp_item in entity_info.backpack:
            if item_id == temp_item.item_id:
                item = temp_item
                break

        # Ensure item is in backpack
        if item is None:
            print("error: drop_failed - Item not in backpack!")
            return

        else:  # Success case
            # Create Command
            command = DropItemCommand(
                self.game_state,
                entity_info.id,
                item_id,
            )

            # Execute complete player turn during dungeon runs
            if self.game_state.get_current_floor_info() is not None:
                turn_command = PlayerTurnCommand(
                    self.game_state,
                    self.command_manager,
                    self.game_state_manager,
                    command,
                )

                self.command_manager.execute_command(turn_command)

            # Execute regular command for standalone maps
            else:
                self.command_manager.execute_command(command)

    # Process Swap Item Command
    # Swap matching entitys provided item with item in slot
    # Params: command_pieces - list - list of strings that make up the command
    # Returns: None
    def process_swap_item_command(self, command_pieces):
        # Test for valid amount of command pieces and correct commands/typing
        if len(command_pieces) == 4:
            # assign commands
            entity_id = command_pieces[1]
            item_slot = command_pieces[2]
            item_id = command_pieces[3]
        else:
            print("error: swap_failed - Invalid command!")
            return

        # Ensure map exists
        if not self.game_state.is_map_created():
            print("error: swap_failed - Map does not exist!")
            return

        # Ensure entity ID is a valid integer
        elif not dl.are_valid_ints(entity_id):
            print("error: swap_failed - Entity does not exist!")
            return

        # Get Entity
        entity_info = self.game_state.get_entity_info_from_list(int(entity_id))

        # ensure entity_id is valid and within list
        if not (
            (isinstance(entity_info, EntityInfo) or isinstance(entity_info, MageInfo))
            and entity_id == str(entity_info.id)
        ):
            print("error: swap_failed - Entity does not exist!")
            return
        # Prevent controlling enemies during dungeon runs
        elif (
            self.game_state.get_current_floor_info() is not None and entity_info.id != 1
        ):
            print("error: swap_failed - Cannot control enemy entities!")
            return

        # Ensure item ID is valid
        elif not dl.are_valid_ints(item_id) or int(item_id) <= 0:
            print("error: swap_failed - Item ID is not valid!")
            return

        # Convert item ID to integer
        item_id = int(item_id)

        # Ensure slot is valid
        slot = None

        for valid_slot in dl.EquipmentSlot:
            if item_slot.lower() == valid_slot.value.lower():
                slot = valid_slot
                break

        if slot is None:
            print("error: swap_failed - Item slot not valid inventory slot!")
            return

        # Find item in backpack
        item = None

        for temp_item in entity_info.backpack:
            if item_id == temp_item.item_id:
                item = temp_item
                break

        # Ensure item is in backpack
        if item is None:
            print("error: swap_failed - Item not in backpack!")
            return

        # Ensure entity is alive
        if not Entity.is_alive_from_info(entity_info):
            print("error: swap_failed - Entity is dead!")
            return

        # Ensure item is not a consumable
        elif isinstance(item, equipment.ConsumableInfo):
            print("error: swap_failed - Slot incorrect for item type!")
            return

        # Check for correct slot for item assignment
        elif item.slot.lower() != slot.value.lower():
            print("error: swap_failed - Slot incorrect for item type!")
            return

        else:  # Success - assign item
            # Create Command
            command = SwapItemCommand(
                self.game_state,
                entity_info.id,
                slot.value,
                item_id,
            )

            # Execute complete player turn during dungeon runs
            if self.game_state.get_current_floor_info() is not None:
                turn_command = PlayerTurnCommand(
                    self.game_state,
                    self.command_manager,
                    self.game_state_manager,
                    command,
                )

                self.command_manager.execute_command(turn_command)

            # Execute regular command for standalone maps
            else:
                self.command_manager.execute_command(command)

        # Success message
        print(f"ok: swapped {item.slot} with backpack item!")

    # Process Use Item Command
    # Use matching entitys provided item
    # Params: command_pieces - list - list of strings that make up the command
    # Returns: None
    def process_use_item_command(self, command_pieces):
        # Test for valid amount of command pieces and correct commands/typing
        if len(command_pieces) == 3:
            # assign commands
            entity_id = command_pieces[1]
            item_id = command_pieces[2]
        else:
            print("error: use_failed - Invalid command!")
            return

        # Ensure entity ID is a valid integer
        if not dl.are_valid_ints(entity_id):
            print("error: use_failed - Entity does not exist!")
            return

        # Get Entity
        entity_info = self.game_state.get_entity_info_from_list(int(entity_id))

        # ensure entity_id is valid and within list
        if not (
            (isinstance(entity_info, EntityInfo) or isinstance(entity_info, MageInfo))
            and entity_id == str(entity_info.id)
        ):
            print("error: use_failed - Entity does not exist!")
            return
        # Prevent controlling enemies during dungeon runs
        elif (
            self.game_state.get_current_floor_info() is not None and entity_info.id != 1
        ):
            print("error: use_failed - Cannot control enemy entities!")
            return

        # Ensure item ID is valid
        elif not dl.are_valid_ints(item_id) or int(item_id) <= 0:
            print("error: use_failed - Item ID is not valid!")
            return

        # Convert item ID to integer
        item_id = int(item_id)

        # Ensure entity is alive
        if not Entity.is_alive_from_info(entity_info):
            print("error: use_failed - Entity is dead!")
            return

        # Find item in backpack
        item = None

        for temp_item in entity_info.backpack:
            if item_id == temp_item.item_id:
                item = temp_item
                break

        # Ensure item is in backpack
        if item is None:
            print("error: use_failed - Item not in backpack!")
            return

        # Ensure that item is a consumable
        elif not isinstance(item, equipment.ConsumableInfo):
            print("error: use_failed - Item is not a consumable!")
            return

        else:  # Success case
            # Create Use Item Command
            command = UseItemCommand(
                self.game_state,
                entity_info.id,
                item_id,
                self.command_manager,
                self.game_state_manager,
            )

            # Execute complete player turn during dungeon runs
            if self.game_state.get_current_floor_info() is not None:
                turn_command = PlayerTurnCommand(
                    self.game_state,
                    self.command_manager,
                    self.game_state_manager,
                    command,
                )

                self.command_manager.execute_command(turn_command)

            # Execute regular command for standalone maps
            else:
                self.command_manager.execute_command(command)

            # Success message
            print(f"ok: used {item.name}!")

    # Process Move Command
    # Moves the entity to the grid position if able
    # Params: command_pieces - list - list of strings that make up the command
    # Returns: None
    def process_move_command(self, command_pieces):
        # Test for valid amount of command pieces and correct commands/typing
        if len(command_pieces) == 4:
            # assign commands
            entity_id = command_pieces[1]
            x = command_pieces[2]
            y = command_pieces[3]
        else:
            print("error: move_failed - Invalid command!")
            return

        # Map created?
        if not self.game_state.is_map_created():
            print("error: move_failed - Map does not exist!")
            return
        # x and y are not valid ints
        elif not dl.are_valid_ints(x, y):
            print("error: move_failed - x and y are not valid integers!")
            return

        # assign proper typing
        x = int(x)
        y = int(y)

        # x and y exceeds current grid bounds
        if not self.game_state.is_valid_grid_position(x, y):
            print("error: move_failed - x and y exceed current grid bounds!")
            return
        # ensure grid location is empty
        elif self.game_state.is_grid_tile_occupied(x, y):
            print(f"error: move_failed - Entity is already present at ({x}, {y})!")
            return
        # Ensure target tile is passable
        elif not self.game_state.is_tile_passable(x, y):
            print(f"error: move_failed - Target tile ({x}, {y}) is impassable!")
            return

        # Get Entity
        entity_info = self.game_state.get_entity_info_from_list(entity_id)

        # invalid entity type
        # ensure entity_id is valid and within list
        if not (
            (isinstance(entity_info, EntityInfo) or isinstance(entity_info, MageInfo))
            and entity_id == str(entity_info.id)
        ):
            print("error: move_failed - Entity does not exist!")
            return

        # Prevent controlling enemy entities during dungeon runs
        if self.game_state.get_current_floor_info() is not None and entity_info.id != 1:
            print("error: move_failed - Cannot control enemy entities!")
            return

        # Ensure entity is alive
        if not Entity.is_alive_from_info(entity_info):
            print("error: move_failed - Entity is dead!")
            return
        # Check if target grid position is within range of entity
        elif not self.game_state.is_within_range(
            entity_info.position[0],
            entity_info.position[1],
            x,
            y,
            entity_info.speed,
        ):
            print(f"error: move_failed - Target: {x}, {y} is out of entity's range!")
            return
        # Success Case
        else:
            # Create command
            command = MoveCommand(
                self.game_state,
                entity_info.id,
                x,
                y,
            )

            # Execute complete player turn during dungeon runs
            if self.game_state.get_current_floor_info() is not None:

                turn_command = PlayerTurnCommand(
                    self.game_state,
                    self.command_manager,
                    self.game_state_manager,
                    command,
                )

                self.command_manager.execute_command(turn_command)

            # Execute regular command for standalone maps
            else:
                self.command_manager.execute_command(command)

            # self.game_state.move_entity(entity_info.id, x, y)
            print(f"ok: moved {entity_id} to {x}, {y}!")
            return

    # Process Attack Command
    # Attacker entity attacks the defending entity and lowering their current health value (not max)
    # attack vs defence - Spells are done in cast command (involves spell power and defence)
    # Params: command_pieces - list - list of strings that make up the command
    # Returns: None
    def process_attack_command(self, command_pieces):
        # Test for valid amount of command pieces and full command
        if len(command_pieces) == 3:
            # Assign ids
            attacker_id = command_pieces[1]
            defender_id = command_pieces[2]
        else:
            print("error: attack_failed due to invalid arguments.")
            return

        # Valid ints for entity ids
        if not dl.are_valid_ints(attacker_id, defender_id):
            print("error: attack_failed - entity ids are not valid integers!")
            return

        # Get entities
        attacker_info = self.game_state.get_entity_info_from_list(int(attacker_id))
        defender_info = self.game_state.get_entity_info_from_list(int(defender_id))

        # Map created
        if not self.game_state.is_map_created():
            print("error: attack_failed - Map does not exist!")
            return
        # Valid entity ids in entity list
        elif not (attacker_info is not None and attacker_id == str(attacker_info.id)):
            print("error: attack_failed - Attacking entity does not exist!")
            return
        elif not (defender_info is not None and defender_id == str(defender_info.id)):
            print("error: attack_failed - Defending entity does not exist!")
            return
        # Prevent controlling enemies during dungeon runs
        elif (
            self.game_state.get_current_floor_info() is not None
            and attacker_info.id != 1
        ):
            print("error: attack_failed - Cannot control enemy entities!")
            return
        # assign grid positions
        attacker_x = attacker_info.position[0]
        attacker_y = attacker_info.position[1]
        defender_x = defender_info.position[0]
        defender_y = defender_info.position[1]
        # Ensure entity is alive
        if not Entity.is_alive_from_info(attacker_info):
            print("error: attack_failed - Attacker is dead!")
            return
        elif not Entity.is_alive_from_info(defender_info):
            print("error: attack_failed - Defender is dead!")
            return
        # Determine whether Entity can engage from range or just melee
        if attacker_info.attack_type == dl.AttackTypes.MELEE:  # Melee assignment
            attack_range = dl.MELEE_RANGE
        else:  # Ranged assignment
            attack_range = dl.RANGED_RANGE

        # Determine if defender is within attack range
        if self.game_state.is_within_range(
            attacker_x, attacker_y, defender_x, defender_y, attack_range
        ):
            # Create command
            command = AttackCommand(
                self.game_state,
                attacker_info.id,
                defender_info.id,
            )

            # Execute complete player turn during dungeon runs
            if self.game_state.get_current_floor_info() is not None:

                turn_command = PlayerTurnCommand(
                    self.game_state,
                    self.command_manager,
                    self.game_state_manager,
                    command,
                )

                self.command_manager.execute_command(turn_command)

            # Execute regular command for standalone maps / Testing
            else:
                self.command_manager.execute_command(command)

            # Get damage
            damage = command.get_damage()
            # Print success message
            print(
                f"ok: attack {attacker_id} dealt {damage} {attacker_info.attack_type} damage to {defender_id}!"
            )
        else:  # Cancel attack as defender is out of range
            print("error: attack_failed - Defender is out of range!")
            return

    # Process Cast Command
    # Caster entity casts a spell on the targeted entity. This can be offensive/supportive/control
    # Spells use spell power * spell-specific multipliers vs. defence
    # Params: command_pieces - list - list of strings that make up the command
    # Returns: None
    def process_cast_command(self, command_pieces):
        # Test for valid amount of command pieces and full command
        if len(command_pieces) == 4:
            # Assign variables
            caster_id = command_pieces[1]
            target_id = command_pieces[2]
            spell_name = command_pieces[3]
        else:
            print("error: cast_failed due to invalid arguments.")
            return

        # Valid ints for entity ids
        if not dl.are_valid_ints(caster_id, target_id):
            print("error: cast_failed - entity ids are not valid integers!")
            return

        # Get entities
        caster_info = self.game_state.get_entity_info_from_list(int(caster_id))
        target_info = self.game_state.get_entity_info_from_list(int(target_id))

        # Map created
        if not self.game_state.is_map_created():
            print("error: cast_failed - Map does not exist!")
            return

        # Valid ints for entity ids
        elif not (caster_info is not None and caster_id == str(caster_info.id)):
            print("error: cast_failed - Casting entity does not exist!")
            return
        elif not (target_info is not None and target_id == str(target_info.id)):
            print("error: cast_failed - Targeted entity does not exist!")
            return
        # Prevent controlling enemies during dungeon runs
        elif (
            self.game_state.get_current_floor_info() is not None and caster_info.id != 1
        ):
            print("error: cast_failed - Cannot control enemy entities!")
            return
        # Check for spell name within enums
        elif dl.is_valid_spell(spell_name):
            # Get spell info
            spell_info = self.game_state.get_spell_info(spell_name.lower())
        # Spell not found
        else:
            print("error: cast_failed - Spell does not exist!")
            return

        # Ensure entities are alive
        if not Entity.is_alive_from_info(caster_info):
            print("error: cast_failed - Caster is dead!")
            return
        # CHANGE THIS LOGIC WHEN/IF REVIVAL IS ADDED
        elif not Entity.is_alive_from_info(target_info):
            print("error: cast_failed - Target is dead!")
            return
        # Ensure entity is a spell caster - currently only mage
        elif not caster_info.e_type.lower() == "mage":
            print(
                f"error: cast_failed - Caster is {caster_info.e_type}, which is not a valid spellcaster!"
            )
            return
        # Ensure caster has enough mana
        elif caster_info.mana < spell_info.mana_cost:
            print("error: cast_failed - Not enough mana!")
            return

        # assign grid positions
        caster_x = caster_info.position[0]
        caster_y = caster_info.position[1]
        target_x = target_info.position[0]
        target_y = target_info.position[1]

        # Determine if this spell is within range
        if self.game_state.is_within_range(
            caster_x, caster_y, target_x, target_y, spell_info.spell_range
        ):
            # Create Command
            command = CastSpellCommand(
                self.game_state,
                caster_info.id,
                target_info.id,
                spell_info.name,
            )

            # Execute complete player turn during dungeon runs
            if self.game_state.get_current_floor_info() is not None:
                turn_command = PlayerTurnCommand(
                    self.game_state,
                    self.command_manager,
                    self.game_state_manager,
                    command,
                )

                self.command_manager.execute_command(turn_command)

            # Execute regular command for standalone maps
            else:
                self.command_manager.execute_command(command)

            # Get spell effect from original command
            effect = command.get_spell_result()

            # Print success message
            print(
                f"ok: cast {spell_info.name} from {caster_info.id} to {target_info.id} effect: {effect}"
            )

        else:
            print(
                f"error: cast_failed - Target outside of range! {spell_info.name} Range: {spell_info.spell_range}"
            )
            return

    # Process Tick Command Start
    # Increases turn ticker by 1 and updates all entities turn timers if they have one
    # Params: command_pieces - list - list of strings that make up the command
    # Returns: None
    def process_tick_command(self, command_pieces):

        # Test for valid amount of command pieces
        if not len(command_pieces) == 1:
            print("error: tick_failed due to invalid arguments!")
            return

        elif not self.game_state.is_map_created():
            print("error: tick_failed - Map does not exist!")
            return

        # Wait one turn during dungeon runs
        if self.game_state.get_current_floor_info() is not None:

            command = PlayerTurnCommand(
                self.game_state,
                self.command_manager,
                self.game_state_manager,
            )

        # Create regular Tick Command for standalone maps
        else:

            command = TickCommand(
                self.game_state,
                self.command_manager,
                self.game_state_manager,
            )

        # Execute Command
        self.command_manager.execute_command(command)

    # Process Save Command
    # Saves the game state to given file
    # Params: command_pieces - list - list of strings that make up the command
    # Returns: None
    def process_save_command(self, command_pieces):
        if len(command_pieces) == 2:
            filename = command_pieces[1]
        else:
            print("error: save_failed - Invalid command!")
            return

        # Check to see if game state is active and able to be saved
        if not self.game_state.game_state_is_active():
            # Not active
            print(
                "error: save_failed - Game State is not initialized and cannot be saved!"
            )
            return

        else:
            # Success - can be saved
            try:
                # Create Command
                command = SaveCommand(
                    self.game_state,
                    self.game_state_manager,
                    filename,
                    self.command_manager,
                )
                # Execute Command
                self.command_manager.execute_command(command)
                # Success Message
                print(f"ok: game saved to {filename}")
            # Extensive error catching
            except (OSError, ValueError, TypeError, KeyError) as error:
                print(f"error: save_failed - {error}!")

    # Process Load Command
    # Loads the game state from given file
    # Params: command_pieces - list - list of strings that make up the command
    # Returns: None
    def process_load_command(self, command_pieces):
        # Validate command arguments
        if len(command_pieces) == 2:
            filename = command_pieces[1]
        else:
            print("error: load_failed - Invalid command!")
            return

        # Attempt to load game
        try:

            # Create Load Command
            command = LoadCommand(
                self.game_state,
                self.game_state_manager,
                filename,
                self.command_manager,
            )

            # Execute Load Command
            self.command_manager.execute_command(command)

        except (OSError, ValueError, TypeError, KeyError) as error:
            print(f"error: load_failed - {error}!")
            return

        # Success message
        print(f"ok: game loaded from {filename}!")

        # Display loaded dungeon UI
        if self.game_state.get_current_floor_info() is not None:

            # Create Display UI Command
            ui_command = DisplayUICommand(self.game_state)

            # Execute Display UI Command
            self.command_manager.execute_command(ui_command)

    # Process State-Info Command
    # Displays the current game state info
    # Params: command_pieces - list - list of strings that make up the command
    # Returns: None
    def process_state_info_command(self, command_pieces):
        if len(command_pieces) != 1:
            print("error: state_info_failed - Invalid arguments!")
            return
        try:
            command = StateInfoCommand(self.game_state)
            self.command_manager.execute_command(command)

        except (AttributeError, TypeError, ValueError) as error:
            print(f"error: state_info_failed - {error}!")

    # Spawn Entity For CLI
    # Contains logic for all entity spawning in the CLI
    # Params: x,y - ints - Grid coordinates to spawn entity at
    #           entity_type - string - String used to create the correct entity type
    # Return: None
    def spawn_entity_for_cli(self, x, y, entity_type):
        if not self.game_state.is_map_created():
            print("error: spawn_failed - Map does not exist!")
            return
        # x and y are not valid ints
        elif not dl.are_valid_ints(x, y):
            print("error: spawn_failed - x and y are not valid integers!")
            return
        # x and y exceeds current grid bounds
        elif not self.game_state.is_valid_grid_position(x, y):
            print("error: spawn_failed - x and y exceed current grid bounds!")
            return
        # ensure grid location is empty
        elif self.game_state.is_grid_tile_occupied(x, y):
            print(f"error: spawn_failed - Entity is already present at ({x}, {y})!")
            return
        # invalid entity type
        elif not dl.is_valid_entity(entity_type):
            print("error: spawn_failed - Invalid entity type!")
            return
        # Ensure only one player exists during a dungeon run
        elif (
            self.game_state.get_current_floor_info() is not None
            and entity_type.lower() in ("warrior", "mage")
            and self.game_state.get_entity_info_from_list(1) is not None
        ):
            print("error: spawn_failed - Only one player entity is allowed!")
            return
        # All valid inputs
        else:
            # Creates and executes the command
            command = SpawnCommand(self.game_state, entity_type, x, y)
            # Spawn entity
            self.command_manager.execute_command(command)
            # success output
            print(
                f"ok: Spawned {entity_type} at {x}, {y}. id: {self.game_state.get_entity_id_from_tile(x, y)}!"
            )
            return

    # Spawn Loot For CLI
    # Contains logic for all loot spawning in the CLI
    # Params: item_name - string - Name of equipment to spawn
    #         x,y - ints - Grid coordinates to spawn loot at
    #         rarity - string - Rarity of equipment
    # Return: None
    def spawn_loot_for_cli(self, item_name, x, y, rarity="Common"):
        # checks if map was created
        if not self.game_state.is_map_created():
            print("error: spawn_failed - Map does not exist!")
            return

        # x and y are not valid ints
        elif not dl.are_valid_ints(x, y):
            print("error: spawn_failed - x and y are not valid integers!")
            return

        # x and y exceeds current grid bounds
        elif not self.game_state.is_valid_grid_position(x, y):
            print("error: spawn_failed - x and y exceed current grid bounds!")
            return

        # ensure item_name is valid
        elif item_name.lower() not in (
            name.lower() for name in equipment.get_equipment_names()
        ):
            print("error: spawn_failed - Item name not found!")
            return

        # Ensure empty equipment placeholders cannot be spawned
        elif item_name.lower() in ("none_wep", "none_armor", "none_acc"):
            print("error: spawn_failed - Item name not found!")
            return

        # Ensure rarity is valid
        elif rarity.capitalize() not in equipment.RARITY_CONFIG:
            print("error: spawn_failed - Invalid equipment rarity!")
            return

        else:  # Success
            # Create command
            command = SpawnLootCommand(
                self.game_state,
                item_name,
                int(x),
                int(y),
                rarity.capitalize(),
            )

            # Spawn loot
            self.command_manager.execute_command(command)

            # Success message
            print(f"ok: spawn_loot {item_name} at {x}, {y}!")
            return

    # Process Undo Command
    # Reverses the last successfully executed command
    # Params: command_pieces - list - list of strings that make up the command
    # Returns: None
    def process_undo_command(self, command_pieces):
        if len(command_pieces) != 1:
            print("error: undo_failed - Invalid command!")
            return

        undo_command = UndoCommand(self.command_manager)
        self.command_manager.execute_command(undo_command)

    # Process Redo Command
    # Reverses the most recently undo if a command has not been since the last undo
    # Params: command_pieces - list - list of strings making up the command
    # Returns: None
    def process_redo_command(self, command_pieces):
        if len(command_pieces) != 1:
            print("error: redo_failed - Invalid command!")
            return

        redo_command = RedoCommand(self.command_manager)
        self.command_manager.execute_command(redo_command)

    # Process History Command
    # Displays the number of commands in the undo and redo histories
    # Params: command_pieces - list - Parsed command
    # Returns: None
    def process_history_command(self, command_pieces):
        if len(command_pieces) != 1:
            print("error: history_failed - Invalid command!")
            return

        try:
            history_command = HistoryCommand(self.command_manager)
            self.command_manager.execute_command(history_command)

        except (AttributeError, TypeError, ValueError) as error:
            print(f"error: history_failed - {error}")

    # Capitalize If String Start
    # Will capitalize and return string if it is a string
    # Params: value - Any - Value to be tested if a string
    # Returns: value - Any - value will be Capitalized if a string
    def capitalize_if_string(value):
        # if value is a string
        if isinstance(value, str):
            return value.capitalize()
        else:
            return value

    # Process State Command
    # Displays the current behavioral state of an entity
    # Params: command_pieces - list - command arguments
    # Returns: None
    def process_state_command(self, command_pieces):
        # Validate command arguments
        if len(command_pieces) != 2:
            print("error: entity_state_failed - Invalid arguments!")
            return

        # Ensure map exists
        if not self.game_state.is_map_created():
            print("error: entity_state_failed - Map does not exist!")
            return

        try:
            # Validate entity ID
            entity_id = int(command_pieces[1])
            # Get Entity
            entity_info = self.game_state.get_entity_info_from_list(entity_id)
            if entity_info is None:
                print("error: entity_state_failed - Invalid entity ID!")
                return

            # Create Command
            command = StateCommand(self.game_state, entity_id)

            # Execute Command
            self.command_manager.execute_command(command)

        except (ValueError, TypeError) as error:
            print(f"error: entity_state_failed - {error}!")

    # Process Simulate Command
    # Forces an entity to evaluate and execute AI behavior
    # Params: command_pieces - list - command arguments
    # Returns: None
    def process_simulate_command(self, command_pieces):
        # Validate command arguments
        if len(command_pieces) != 2:
            print("error: simulate_ai_failed - Invalid arguments!")
            return

        # Ensure map exists
        if not self.game_state.is_map_created():
            print("error: simulate_ai_failed - Map does not exist!")
            return

        try:
            # Validate entity ID
            entity_id = int(command_pieces[1])
            # Get Entity
            entity_info = self.game_state.get_entity_info_from_list(entity_id)
            if entity_info is None:
                print("error: simulate_ai_failed - Invalid entity ID!")
                return
            # Create Command
            command = SimulateCommand(
                self.game_state,
                entity_id,
                self.command_manager,
                self.game_state_manager,
            )

            # Execute Command
            self.command_manager.execute_command(command)

        except (ValueError, TypeError) as error:
            print(f"error: simulate_ai_failed - {error}!")

    # Process Force State Command
    # Manually forces an entity into a behavioral state
    # Params: command_pieces - list - command arguments
    # Returns: None
    def process_force_state_command(self, command_pieces):
        # Validate command arguments
        if len(command_pieces) != 3:
            print("error: force_state_failed - Invalid arguments!")
            return

        # Ensure map exists
        if not self.game_state.is_map_created():
            print("error: force_state_failed - Map does not exist!")
            return

        # Normalize behavioral state name
        state_name = command_pieces[2].capitalize()

        # Validate behavioral state
        valid_states = ("Defending", "Attacking", "Fleeing", "Raging")

        if state_name not in valid_states:
            print("error: force_state_failed - Invalid behavioral state!")
            return

        try:
            # Validate entity ID
            entity_id = int(command_pieces[1])
            # Get Entity
            entity_info = self.game_state.get_entity_info_from_list(entity_id)
            if entity_info is None:
                print("error: force_state_failed - Invalid entity ID!")
                return

            # Only Ogres can rage
            elif state_name == "Raging" and entity_info.e_type.lower() != "ogre":
                print("error: force_state_failed - Only Ogres can enter Raging!")
                return

            # Ogres cannot flee
            elif state_name == "Fleeing" and entity_info.e_type.lower() == "ogre":
                print("error: force_state_failed - Ogres cannot enter Fleeing!")
                return

            # Create Command
            command = ForceStateCommand(self.game_state, entity_id, state_name)

            # Execute Command
            self.command_manager.execute_command(command)

        except (ValueError, TypeError) as error:
            print(f"error: force_state_failed - {error}!")

    # Process New Game Command
    # Creates a new procedurally generated dungeon run
    # Params: command_pieces - list - list of strings that make up the command
    # Returns: None
    def process_new_game_command(self, command_pieces):
        # Test for valid amount of command pieces and correct commands/typing
        if len(command_pieces) == 5 and command_pieces[1] == "game":
            width = command_pieces[2]
            height = command_pieces[3]
            player_type = command_pieces[4]
        else:
            print("error: new_game_failed - Invalid arguments!")
            return

        # Ensure width and height are valid integers
        if not dl.are_valid_ints(width, height):
            print("error: new_game_failed - Width and height are not valid integers!")
            return

        # Ensure width and height are within bounds
        elif not Grid.within_bounds(width, height):
            print(
                "error: new_game_failed - Width and height exceed bound minimum and maximum!"
            )
            return

        # Ensure player type is valid
        elif player_type.lower() not in ("warrior", "mage"):
            print("error: new_game_failed - Invalid player type!")
            return

        else:
            try:
                # Create new game
                self.game_state.create_new_game(
                    int(width),
                    int(height),
                    player_type,
                )

                # Clear history from previous game
                self.command_manager.clear_history()

                # Success message
                print(
                    f"ok: new_game width: {width} height: {height} "
                    f"player: {player_type.capitalize()}!"
                )

                # Create Display UI Command
                ui_command = DisplayUICommand(self.game_state)

                # Display newly generated dungeon UI
                self.command_manager.execute_command(ui_command)

            except (ValueError, TypeError) as error:
                print(f"error: new_game_failed - {error}")

    # Process Next Floor Command
    # Advances the player to the next dungeon floor
    # Params: command_pieces - list - list of strings that make up the command
    # Returns: None
    def process_next_floor_command(self, command_pieces):
        # Test for valid amount of command pieces and correct commands/typing
        if len(command_pieces) != 2 or command_pieces[1] != "floor":
            print("error: next_floor_failed - Invalid arguments!")
            return

        # Ensure map exists
        if not self.game_state.is_map_created():
            print("error: next_floor_failed - Map does not exist!")
            return

        # Get player entity
        entity_info = self.game_state.get_entity_info_from_list(1)

        # Ensure player exists
        if entity_info is None:
            print("error: next_floor_failed - Player does not exist!")
            return

        # Ensure entity is a player
        elif entity_info.e_type.lower() not in ("warrior", "mage"):
            print("error: next_floor_failed - Player does not exist!")
            return

        # Ensure player is alive
        elif not Entity.is_alive_from_info(entity_info):
            print("error: next_floor_failed - Player is dead!")
            return

        else:
            try:
                # Advance to next dungeon floor
                self.game_state.advance_floor()

                # Clear command history from previous floor
                self.command_manager.clear_history()

                # Success message
                print("ok: advanced to next dungeon floor!")

            except (ValueError, TypeError) as error:
                print(f"error: next_floor_failed - {error}")

    # Process Map Command
    # Displays the current game map
    # Params: command_pieces - list - list of strings that make up the command
    # Returns: None
    def process_map_command(self, command_pieces):

        # Ensure valid number of command pieces
        if len(command_pieces) != 1:
            print("error: map_failed - Invalid command!")
            return

        # Ensure map exists
        elif not self.game_state.is_map_created():
            print("error: map_failed - Map does not exist!")
            return

        # Create map command
        command = MapCommand(self.game_state)

        # Execute map command
        self.command_manager.execute_command(command)

    # Display Game Over - PLACEHOLDER
    # Displays stats about the player's completed dungeon run
    # Params: None
    # Returns: None
    def display_game_over(self):

        # Get dungeon floor information
        floor_info = self.game_state.get_current_floor_info()

        # Ensure dungeon floor exists
        if floor_info is None:
            return

        # Get player information
        player_info = self.game_state.get_entity_info_from_list(1)

        # Get current turn number
        turn_number = self.game_state.get_game_state_info()[0]

        # Display game over information
        print()
        print("=" * 40)
        print("               GAME OVER")
        print("=" * 40)

        # Display player information if player exists
        if player_info is not None:
            print(f"Player Class: {player_info.e_type}")
            print(f"Health: {player_info.health}/{player_info.max_health}")

        # Display run information
        print(f"Floor Reached: {floor_info.floor_number}")
        print(f"Final Turn: {turn_number}")
        print(f"Turns Survived: {max(0, turn_number - 1)}")
        print(f"Enemies Defeated: {self.game_state.get_enemies_defeated()}")

        print("-" * 40)
        print("Available options:")
        print("undo - Undo the previous turn")
        print("load <filename> - Load a saved game")
        print("new game <width> <height> <class> - Start a new run")
        print("quit - Exit game")
        print("=" * 40)
        print()

    # Process UI Command
    # Displays the complete dungeon gameplay interface
    # Params: command_pieces - list - list of strings that make up the command
    # Returns: None
    def process_ui_command(self, command_pieces):

        # Test for valid amount of command pieces
        if len(command_pieces) != 1:
            print("error: ui_failed - Invalid command!")
            return

        # Ensure map exists
        elif not self.game_state.is_map_created():
            print("error: ui_failed - Map does not exist!")
            return

        # Ensure dungeon run exists
        elif self.game_state.get_current_floor_info() is None:
            print("error: ui_failed - Dungeon run does not exist!")
            return

        # Create Display UI Command
        command = DisplayUICommand(self.game_state)

        # Execute Command
        self.command_manager.execute_command(command)

"""
Author: Tony Pescatore
Major:  Computer Science
Creation Date: October 16, 2026
Due Date: Multiple Due Dates
Course: CPSC 520
Professor: Dr. Schwesinger
Assignment: Text Based RPG
Filename: test_game_state.py
Purpose: Utilizes unittest to test all of the classes and methods in game_state.py file
"""

"""
NOTE: These commands are written with the idea that they will only be called with
the correct typing or the expected correct parameters from the CLIs process command. 
As such this testing may lack certain cases such as handling when occupy is called 
with another unit on the same x,y of the grid. This is handled in the CLI, which is
why the CLI test file is far larger than any other test file. To avoid the extra redundant
code in this file as well as the grid.py, we will only be looking at cases that can
be tested without an entire refactor of all of the entire game logic.

TLDR: This will primarily test only success cases as any and all error handling of 
these functions are handled within the CLI prior to calling this function.
"""

# Imports
import contextlib
import io
import unittest
from unittest.mock import patch, MagicMock, call
import domain_library as dl
import equipment
import entity as ent
from game_state import GameState
from command_manager import CommandManager
from game_state_manager import GameStateManager


# Class for testing GameState
class TestGameState(unittest.TestCase):

    # Set Up Test
    # Resets shared default inventory and creates a new GameState.
    # Params: None
    # Returns: None
    def setUp(self):
        self.game_state = GameState()

    # Create Test Grid
    # Creates a grid for testing.
    # Params: width/height - int - grid dimensions
    # Returns: None
    def create_test_grid(self, width=5, height=5):
        self.game_state.create_grid(width, height)

    # Create Spawned Entity
    # Creates and registers an entity for testing.
    # Params: entity_type - str - type of entity
    #         x/y - int - entity position
    # Returns: Entity - spawned entity
    def create_spawned_entity(self, entity_type="warrior", x=0, y=0):
        self.game_state.spawn_entity(x, y, entity_type)
        return self.game_state.get_entity_from_list(1)

    # Get Backpack Names
    # Gets the names of items in an entity's backpack.
    # Params: entity_id - int - entity ID
    # Returns: List - item names
    def get_backpack_names(self, entity_id):
        entity_info = self.game_state.get_entity_info_from_list(entity_id)
        return [item.name for item in entity_info.backpack]

    # Init Tests

    # Init Game State
    # Checks that a new game state has the expected initial values.
    # Params: None
    # Returns: None
    def test_init_game_state(self):
        self.assertFalse(self.game_state.is_map_created())
        self.assertFalse(self.game_state.entities_exists())
        self.assertIsNone(self.game_state.get_entity_from_list(1))
        self.assertIsNone(self.game_state.get_entity_info_from_list(1))

    # Is Map Created
    # Checks whether the map-created flag is returned correctly.
    # Params: None
    # Returns: None
    def test_is_map_created(self):
        self.assertFalse(self.game_state.is_map_created())

        self.game_state.mark_map_created()

        self.assertTrue(self.game_state.is_map_created())

    # Mark Map Created
    # Checks that the map-created flag becomes True.
    # Params: None
    # Returns: None
    def test_mark_map_created(self):
        self.game_state.mark_map_created()
        self.assertTrue(self.game_state.is_map_created())

    # Create Grid
    # Checks that creating a grid marks the map as created.
    # Params: None
    # Returns: None
    def test_create_grid(self):
        self.create_test_grid(10, 8)

        self.assertTrue(self.game_state.is_map_created())
        self.assertTrue(self.game_state.is_valid_grid_position(9, 7))
        self.assertFalse(self.game_state.is_valid_grid_position(10, 7))

    # Reset Map
    # Checks that resetting the map clears the grid and entities.
    # Params: None
    # Returns: None
    def test_reset_map(self):
        self.create_test_grid()
        self.create_spawned_entity()

        self.game_state.reset_map()

        self.assertFalse(self.game_state.is_map_created())
        self.assertFalse(self.game_state.entities_exists())
        self.assertIsNone(self.game_state._GameState__grid)

    # Reset Entity List
    # Checks that resetting the entity list removes registered entities.
    # Params: None
    # Returns: None
    def test_reset_entity_list(self):
        self.create_test_grid()
        self.create_spawned_entity()

        self.game_state.reset_entity_list()

        self.assertFalse(self.game_state.entities_exists())
        self.assertIsNone(self.game_state.get_entity_from_list(1))

    # Reset ID Issuer Tracker
    # Checks that the entity ID tracker resets to one.
    # Params: None
    # Returns: None
    def test_reset_id_issuer_tracker(self):
        self.create_test_grid()
        self.create_spawned_entity()

        self.game_state.reset_map()
        self.create_test_grid()
        self.game_state.reset_id_issuer_tracker()
        self.create_spawned_entity()

        self.assertEqual(self.game_state.get_entity_info_from_list(1).id, 1)

    # Reset Turn Number
    # Checks that resetting the turn number sets it to one.
    # Params: None
    # Returns: None
    def test_reset_turn_number(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.game_state.advance_turn()
            self.game_state.advance_turn()

        self.game_state.reset_turn_number()

        self.assertEqual(self.game_state._GameState__turn_number, 1)

    # Advance Turn
    # Checks that advancing a turn increases the turn number.
    # Params: None
    # Returns: None
    def test_advance_turn(self):
        output = io.StringIO()

        with contextlib.redirect_stdout(output):
            self.game_state.advance_turn()

        self.assertEqual(self.game_state._GameState__turn_number, 2)
        self.assertIn("advanced to turn 2", output.getvalue())

    # Mark As Unsaved
    # Checks that the saved-state flag becomes False.
    # Params: None
    # Returns: None
    def test_mark_as_unsaved(self):
        self.game_state.mark_as_unsaved()

        self.assertFalse(self.game_state._GameState__is_saved)

    # Mark As Saved
    # Checks that the saved-state flag becomes True.
    # Params: None
    # Returns: None
    def test_mark_as_saved(self):
        self.game_state.mark_as_unsaved()
        self.game_state.mark_as_saved()

        self.assertTrue(self.game_state._GameState__is_saved)

    # Grid Tests

    # Set Game Grid Tile
    # Checks that a tile can be changed through GameState.
    # Params: None
    # Returns: None
    def test_set_game_grid_tile(self):
        self.create_test_grid()

        self.game_state.set_game_grid_tile("1", "1", "wall")

        self.assertFalse(self.game_state.is_tile_passable(1, 1))

    # Is Grid Tile Occupied
    # Checks whether a tile is occupied.
    # Params: None
    # Returns: None
    def test_is_grid_tile_occupied(self):
        self.create_test_grid()

        self.assertFalse(self.game_state.is_grid_tile_occupied(0, 0))

        self.create_spawned_entity()

        self.assertTrue(self.game_state.is_grid_tile_occupied(0, 0))

    # Is Tile Passable
    # Checks passability for floor and wall tiles.
    # Params: None
    # Returns: None
    def test_is_tile_passable(self):
        self.create_test_grid()

        self.assertTrue(self.game_state.is_tile_passable(0, 0))

        self.game_state.set_game_grid_tile(1, 1, "wall")

        self.assertFalse(self.game_state.is_tile_passable(1, 1))

    # Get Game Tile Info
    # Checks that tile information can be retrieved.
    # Params: None
    # Returns: None
    def test_get_game_tile_info(self):
        self.create_test_grid()

        tile_info = self.game_state.get_game_tile_info("0", "0")

        self.assertIsNotNone(tile_info)
        self.assertEqual(tile_info.occupants, ())

    # Is Within Range
    # Checks whether a position is within range of another position.
    # Params: None
    # Returns: None
    def test_is_within_range(self):
        self.create_test_grid()

        self.assertTrue(self.game_state.is_within_range(0, 0, 1, 0, 1))
        self.assertFalse(self.game_state.is_within_range(0, 0, 3, 3, 1))

    # Is Valid Grid Position
    # Checks valid and invalid grid positions.
    # Params: None
    # Returns: None
    def test_is_valid_grid_position(self):
        self.create_test_grid(6, 7)

        self.assertTrue(self.game_state.is_valid_grid_position(5, 6))
        self.assertFalse(self.game_state.is_valid_grid_position(-1, 0))
        self.assertFalse(self.game_state.is_valid_grid_position(6, 6))

    # Entity Tests

    # Spawn Entity
    # Checks that spawning registers an entity and occupies its tile.
    # Params: None
    # Returns: None
    def test_spawn_entity(self):
        self.create_test_grid()

        self.game_state.spawn_entity(2, 3, "warrior")

        entity_info = self.game_state.get_entity_info_from_list(1)

        self.assertEqual(entity_info.id, 1)
        self.assertEqual(entity_info.e_type, "warrior")
        self.assertEqual(entity_info.position, (2, 3))
        self.assertTrue(self.game_state.entities_exists())
        self.assertTrue(self.game_state.is_grid_tile_occupied(2, 3))

    # Spawn Multiple Entities
    # Checks that each spawned entity receives a unique ID.
    # Params: None
    # Returns: None
    def test_spawn_multiple_entities(self):
        self.create_test_grid()

        self.game_state.spawn_entity(0, 0, "warrior")
        self.game_state.spawn_entity(1, 0, "goblin")

        self.assertEqual(self.game_state.get_entity_info_from_list(1).id, 1)
        self.assertEqual(self.game_state.get_entity_info_from_list(2).id, 2)
        self.assertEqual(self.game_state.get_entity_info_from_list(2).e_type, "goblin")

    # Get Entity From List
    # Checks that entity lookup returns the entity object.
    # Params: None
    # Returns: None
    def test_get_entity_from_list(self):
        self.create_test_grid()
        entity = self.create_spawned_entity()

        self.assertIs(self.game_state.get_entity_from_list("1"), entity)
        self.assertIsNone(self.game_state.get_entity_from_list(99))

    # Get Entity Info From List
    # Checks that entity info can be retrieved by ID.
    # Params: None
    # Returns: None
    def test_get_entity_info_from_list(self):
        self.create_test_grid()
        self.create_spawned_entity()

        entity_info = self.game_state.get_entity_info_from_list("1")

        self.assertEqual(entity_info.id, 1)
        self.assertIsNone(self.game_state.get_entity_info_from_list(99))

    # Get Entity ID From Tile
    # Checks that the occupying entity ID can be retrieved.
    # Params: None
    # Returns: None
    def test_get_entity_id_from_tile(self):
        self.create_test_grid()
        self.game_state.spawn_entity(2, 2, "warrior")

        self.assertEqual(self.game_state.get_entity_id_from_tile(2, 2), 1)

    # Entities Exist
    # Checks entity-existence status before and after spawning.
    # Params: None
    # Returns: None
    def test_entities_exists(self):
        self.create_test_grid()

        self.assertFalse(self.game_state.entities_exists())

        self.create_spawned_entity()

        self.assertTrue(self.game_state.entities_exists())

    # Update Entity
    # Checks that updating an existing entity does not raise an error.
    # Params: None
    # Returns: None
    def test_update_entity(self):
        self.create_test_grid()
        self.create_spawned_entity()

        self.game_state.update_entity(1)

        self.assertEqual(self.game_state.get_entity_info_from_list(1).id, 1)

    # Update Missing Entity
    # Checks that updating a nonexistent entity safely does nothing.
    # Params: None
    # Returns: None
    def test_update_missing_entity(self):
        self.create_test_grid()

        self.game_state.update_entity(99)

        self.assertIsNone(self.game_state.get_entity_from_list(99))

    # Remove Entity From Game
    # Checks that removing an entity clears its tile and registration.
    # Params: None
    # Returns: None
    def test_remove_entity_from_game(self):
        self.create_test_grid()
        self.game_state.spawn_entity(1, 1, "warrior")

        self.game_state.remove_entity_from_game(1)

        self.assertIsNone(self.game_state.get_entity_from_list(1))
        self.assertFalse(self.game_state.entities_exists())
        self.assertFalse(self.game_state.is_grid_tile_occupied(1, 1))

    # Process Tick For All Entities
    # Checks that IDs of entities requiring removal are returned.
    # Params: None
    # Returns: None
    def test_process_tick_for_all_entities(self):
        self.create_test_grid()
        entity = self.create_spawned_entity()

        with patch.object(entity, "process_tick_on_entity", return_value=True):
            self.assertEqual(self.game_state.process_tick_for_all_entities(), [1])

    # Loot Tests

    # Spawn Loot
    # Checks that loot can be added to a tile.
    # Params: None
    # Returns: None
    def test_spawn_loot(self):
        self.create_test_grid()

        self.game_state.spawn_loot(1, 1, "ironsword")

        tile_info = self.game_state.get_game_tile_info(1, 1)
        self.assertIn("ironsword", tile_info.item_list[0].name.lower())

    # Add Item To Tile
    # Checks that an item can be added to a tile.
    # Params: None
    # Returns: None
    def test_add_item_to_tile(self):
        self.create_test_grid()

        self.game_state.add_item_to_tile(
            1, 1, self.game_state.create_item("smallhealthpotion")
        )

        tile_info = self.game_state.get_game_tile_info(1, 1)
        self.assertIn("smallhealthpotion", tile_info.item_list[0].name.lower())

    # Remove Item From Tile
    # Checks that an item can be removed from a tile.
    # Params: None
    # Returns: None
    def test_remove_item_from_tile(self):
        self.create_test_grid()
        self.game_state.add_item_to_tile(1, 1, self.game_state.create_item("ironsword"))

        removed_item = self.game_state.remove_item_from_tile(1, 1, 1)

        self.assertEqual(removed_item.name.lower(), "ironsword")
        self.assertNotIn(
            "ironsword",
            [
                item.name.lower()
                for item in self.game_state.get_game_tile_info(1, 1).item_list
            ],
        )

    # Backpack Tests

    # Add Item To Backpack Based On Info
    # Checks that an item can be added to an entity's backpack.
    # Params: None
    # Returns: None
    def test_add_item_to_backpack_based_on_info(self):
        self.create_test_grid()
        self.create_spawned_entity()

        self.game_state.add_item_to_backpack(
            1, self.game_state.create_item("ironsword")
        )

        self.assertIn("IronSword", self.get_backpack_names(1))

    # Remove Item From Backpack Based On Info
    # Checks that an item can be removed from an entity's backpack.
    # Params: None
    # Returns: None
    def test_remove_item_from_backpack_based_on_info(self):
        self.create_test_grid()
        self.create_spawned_entity()
        self.game_state.add_item_to_backpack(
            1, self.game_state.create_item("ironsword")
        )

        self.game_state.remove_item_from_backpack(1, 1)

        self.assertNotIn("IronSword", self.get_backpack_names(1))

    # Update Inventory Based On Info
    # Checks that updating inventory preserves backpack items.
    # Params: None
    # Returns: None
    def test_update_inventory_based_on_info(self):
        self.create_test_grid()
        self.create_spawned_entity()
        self.game_state.add_item_to_backpack(
            1, self.game_state.create_item("ironsword")
        )

        self.game_state.update_entity(1)

        self.assertIn("IronSword", self.get_backpack_names(1))

    # Equip Item Based On Info
    # Checks that equipping a weapon increases attack.
    # Params: None
    # Returns: None
    def test_equip_item_based_on_info(self):
        self.create_test_grid()
        self.create_spawned_entity()
        attack_before = self.game_state.get_entity_info_from_list(1).attack

        self.game_state.equip_item(
            1, self.game_state.create_item("ironsword"), "Weapon"
        )
        self.game_state.update_entity(1)
        attack_after = self.game_state.get_entity_info_from_list(1).attack
        self.assertGreater(attack_after, attack_before)

    # Use Consumable
    # Checks that using a health potion restores health and removes it.
    # Params: None
    # Returns: None
    def test_use_consumable(self):
        self.create_test_grid()
        self.create_spawned_entity("warrior")
        self.game_state.add_item_to_backpack(
            1, self.game_state.create_item("smallhealthpotion")
        )
        self.game_state.update_single_entity_stat(1, "Health", 50)

        self.game_state.use_consumable(1, 1)

        entity_info = self.game_state.get_entity_info_from_list(1)
        self.assertGreater(entity_info.health, 50)
        self.assertNotIn("SmallHealthPotion", self.get_backpack_names(1))

    # Movement Tests

    # Move Entity
    # Checks that moving an entity updates its position and grid occupancy.
    # Params: None
    # Returns: None
    def test_move_entity(self):
        self.create_test_grid()
        self.game_state.spawn_entity(0, 0, "warrior")

        self.game_state.move_entity(1, 2, 2)

        entity_info = self.game_state.get_entity_info_from_list(1)
        self.assertEqual(entity_info.position, (2, 2))
        self.assertFalse(self.game_state.is_grid_tile_occupied(0, 0))
        self.assertTrue(self.game_state.is_grid_tile_occupied(2, 2))

    # Combat Tests

    # Attack Entity
    # Checks that attacking returns damage and reduces defender health.
    # Params: None
    # Returns: None
    def test_attack_entity(self):
        self.create_test_grid()
        self.game_state.spawn_entity(0, 0, "warrior")
        self.game_state.spawn_entity(1, 0, "goblin")

        health_before = self.game_state.get_entity_info_from_list(2).health
        damage = self.game_state.attack_entity(1, 2)
        health_after = self.game_state.get_entity_info_from_list(2).health

        self.assertGreater(damage, 0)
        self.assertLess(health_after, health_before)

    # Cast Spell
    # Checks that a mage can cast Fireball on a target.
    # Params: None
    # Returns: None
    def test_cast_spell(self):
        self.create_test_grid()
        self.game_state.spawn_entity(0, 0, "mage")
        self.game_state.spawn_entity(1, 0, "goblin")

        health_before = self.game_state.get_entity_info_from_list(2).health
        effect = self.game_state.cast_spell(1, 2, "Fireball")
        health_after = self.game_state.get_entity_info_from_list(2).health

        self.assertIsNotNone(effect)
        self.assertLess(health_after, health_before)

    # Stat Tests

    # Update Single Entity Stat
    # Checks that a single entity stat can be updated.
    # Params: None
    # Returns: None
    def test_update_single_entity_stat(self):
        self.create_test_grid()
        self.create_spawned_entity()

        self.game_state.update_single_entity_stat(1, "Health", 50)

        self.assertEqual(self.game_state.get_entity_info_from_list(1).health, 50)

    # Add Temp Buff To Entity
    # Checks that a temporary buff can be added.
    # Params: None
    # Returns: None
    def test_add_temp_buff_to_entity(self):
        self.create_test_grid()
        self.create_spawned_entity()

        buff = {
            "Name": "TestBuff",
            "Effects": {"Flat_modifiers": {"Attack": "+2"}, "Percent_modifiers": {}},
            "Turns": 3,
        }

        self.game_state.add_temp_buff_to_entity(1, buff)

        buffs = self.game_state.get_entity_info_from_list(1).temp_buffs
        self.assertIn("TestBuff", [temp_buff[0][1] for temp_buff in buffs])

    # Spell Tests

    # Get Spell Info
    # Checks that spell information can be retrieved by name.
    # Params: None
    # Returns: None
    def test_get_spell_info(self):
        spell_info = self.game_state.get_spell_info("fireball")

        self.assertEqual(spell_info.name, "Fireball")
        self.assertEqual(spell_info.spell_type, "Offensive")

    # Placeholder Tests

    # Checks that the Memento preserves the game state's current values.
    # Checks that the Memento preserves the game state's current values.
    def test_create_memento(self):
        self.create_test_grid(5, 6)
        self.create_spawned_entity("warrior", 1, 2)

        command_manager = CommandManager()

        memento = self.game_state.create_memento(command_manager)

        self.assertIsInstance(memento, GameState.Memento)
        self.assertIsNotNone(memento.grid_memento)
        self.assertEqual(memento.grid_memento.width, 5)
        self.assertEqual(memento.grid_memento.height, 6)
        self.assertEqual(len(memento.entity_mementos), 1)

        # Get the base Entity Memento if the entity is a Mage.
        entity_memento = memento.entity_mementos[0]

        if isinstance(entity_memento, ent.Mage.Memento):
            entity_memento = entity_memento.entity_memento

        self.assertEqual(entity_memento.entity_id, 1)
        self.assertEqual(memento.entity_ids_issued, 2)
        self.assertTrue(memento.map_created)
        self.assertEqual(memento.turn_number, 1)
        self.assertFalse(memento.is_saved)

        # Creating a Memento does not mark the game saved.
        self.assertFalse(self.game_state.get_game_state_info()[2])

    # Checks that creating a Memento works when no grid or entities exist.
    def test_create_memento_empty_game_state(self):
        command_manager = CommandManager()
        memento = self.game_state.create_memento(command_manager)

        self.assertIsNone(memento.grid_memento)
        self.assertEqual(memento.entity_mementos, ())
        self.assertEqual(memento.entity_ids_issued, 1)
        self.assertFalse(memento.map_created)
        self.assertEqual(memento.turn_number, 1)

    # Checks that restoring a Memento restores the grid and entity state.
    def test_restore_memento(self):
        self.create_test_grid(5, 6)
        entity = self.create_spawned_entity("warrior", 1, 2)
        command_manager = CommandManager()
        game_state_manager = GameStateManager()
        original_memento = self.game_state.create_memento(command_manager)

        self.game_state.restore(original_memento, command_manager, game_state_manager)

        # Check that restoring marks the game state as unsaved.
        self.assertFalse(self.game_state.get_game_state_info()[2])

        restored_memento = self.game_state.create_memento(command_manager)

        self.assertEqual(
            restored_memento.grid_memento.width, original_memento.grid_memento.width
        )
        self.assertEqual(
            restored_memento.grid_memento.height, original_memento.grid_memento.height
        )

        self.assertEqual(
            len(restored_memento.entity_mementos), len(original_memento.entity_mementos)
        )

        for restored_entity, original_entity in zip(
            restored_memento.entity_mementos, original_memento.entity_mementos
        ):
            # Access the base Entity Memento for each entity.
            if isinstance(original_entity, ent.Mage.Memento):
                restored_base = restored_entity.entity_memento
                original_base = original_entity.entity_memento
            else:
                restored_base = restored_entity
                original_base = original_entity

            self.assertEqual(restored_base.entity_id, original_base.entity_id)
            self.assertEqual(restored_base.e_type, original_base.e_type)
            self.assertEqual(restored_base.position, original_base.position)
            self.assertEqual(restored_base.health, original_base.health)
            self.assertEqual(restored_base.max_health, original_base.max_health)
            self.assertEqual(restored_base.attack, original_base.attack)
            self.assertEqual(restored_base.defence, original_base.defence)
            self.assertEqual(restored_base.speed, original_base.speed)
            self.assertEqual(
                restored_base.inventory.data[0].name,
                original_base.inventory.data[0].name,
            )
            self.assertEqual(
                restored_base.active_modifiers, original_base.active_modifiers
            )
            self.assertEqual(restored_base.backpack, original_base.backpack)
            self.assertEqual(restored_base.attack_type, original_base.attack_type)
            self.assertEqual(restored_base.temp_buffs, original_base.temp_buffs)

            # Compare Mage-specific state when applicable.
            if isinstance(original_entity, ent.Mage.Memento):
                self.assertEqual(restored_entity.mana, original_entity.mana)
                self.assertEqual(restored_entity.max_mana, original_entity.max_mana)
                self.assertEqual(
                    restored_entity.spell_power, original_entity.spell_power
                )

        self.assertEqual(
            restored_memento.entity_ids_issued, original_memento.entity_ids_issued
        )
        self.assertEqual(restored_memento.turn_number, original_memento.turn_number)
        self.assertIsNot(self.game_state.get_entity_from_list(1), entity)

    # Checks that restoring an invalid Memento raises a TypeError.
    def test_restore_invalid_memento(self):
        with self.assertRaises(TypeError):
            self.game_state.restore(None, CommandManager(), GameStateManager())

    # Checks that restoring a Memento with no grid clears the current grid.
    def test_restore_memento_without_grid(self):
        self.create_test_grid()
        command_manager_memento1 = CommandManager().create_memento()
        command_manager = CommandManager()
        memento = GameState.Memento(
            grid_memento=None,
            entity_mementos=(),
            entity_ids_issued=1,
            item_ids_issued=0,
            map_created=False,
            turn_number=1,
            is_saved=True,
            command_manager_memento=command_manager_memento1,
        )
        game_state_manager = GameStateManager()
        self.game_state.restore(memento, command_manager, game_state_manager)

        restored_memento = self.game_state.create_memento(command_manager)

        self.assertIsNone(restored_memento.grid_memento)
        self.assertEqual(restored_memento.entity_mementos, ())
        self.assertFalse(restored_memento.map_created)

    # Checks that restoring a Memento reconstructs multiple entity types.
    def test_restore_memento_multiple_entities(self):
        self.create_test_grid()
        self.create_spawned_entity("warrior", 0, 0)
        self.game_state.spawn_entity(1, 1, "mage")
        self.game_state.spawn_entity(2, 2, "goblin")
        command_manager = CommandManager()
        game_state_manager = GameStateManager()
        memento = self.game_state.create_memento(command_manager)

        self.game_state.restore(memento, command_manager, game_state_manager)

        restored_memento = self.game_state.create_memento(command_manager)

        self.assertEqual(len(restored_memento.entity_mementos), 3)

        self.assertEqual(
            len(restored_memento.entity_mementos), len(memento.entity_mementos)
        )

        for restored_entity, original_entity in zip(
            restored_memento.entity_mementos, memento.entity_mementos
        ):
            if isinstance(original_entity, ent.Mage.Memento):
                restored_type = restored_entity.entity_memento.e_type
                original_type = original_entity.entity_memento.e_type
            else:
                restored_type = restored_entity.e_type
                original_type = original_entity.e_type

            self.assertEqual(restored_type, original_type)
        self.assertEqual(
            [
                (
                    entity.entity_memento.entity_id
                    if isinstance(entity, ent.Mage.Memento)
                    else entity.entity_id
                )
                for entity in restored_memento.entity_mementos
            ],
            [1, 2, 3],
        )

    # Checks that restored entities preserve their inventory and backpack contents.
    def test_restore_memento_preserves_entity_items(self):
        self.create_test_grid()
        self.create_spawned_entity("warrior")
        command_manager = CommandManager()
        original_backpack = self.get_backpack_names(1)
        game_state_manager = GameStateManager()
        memento = self.game_state.create_memento(command_manager)

        self.game_state.restore(memento, command_manager, game_state_manager)

        self.assertEqual(self.get_backpack_names(1), original_backpack)

    # Checks that modifying the live game state does not change an existing Memento.
    def test_memento_preserves_original_state(self):
        self.create_test_grid()
        self.create_spawned_entity("warrior", 1, 1)
        command_manager = CommandManager()
        memento = self.game_state.create_memento(command_manager)

        self.game_state.spawn_entity(2, 2, "mage")

        self.assertEqual(len(memento.entity_mementos), 1)
        self.assertEqual(memento.entity_mementos[0].position.data, [1, 1])

    # Checks that restoring a Memento marks the game state as saved.
    def test_restore_memento_marks_game_as_saved(self):
        self.create_test_grid()
        self.create_spawned_entity("warrior")
        command_manager = CommandManager()
        game_state_manager = GameStateManager()
        memento = self.game_state.create_memento(command_manager)

        self.game_state.restore(memento, command_manager, game_state_manager)

        restored_memento = self.game_state.create_memento(command_manager)

        self.assertFalse(restored_memento.is_saved)

    # Checks that game state information is returned correctly.
    def test_get_game_state_info(self):
        self.create_test_grid(5, 6)
        self.create_spawned_entity("warrior", 1, 2)

        game_state_info = self.game_state.get_game_state_info()

        self.assertEqual(game_state_info[0], 1)
        self.assertEqual(game_state_info[1], 1)
        self.assertFalse(game_state_info[2])

    # Checks that an uninitialized game state is not active.
    def test_game_state_is_active_false(self):
        self.assertFalse(self.game_state.game_state_is_active())

    # Checks that a game state with an initialized grid is active.
    def test_game_state_is_active_true(self):
        self.create_test_grid(5, 6)

        self.assertTrue(self.game_state.game_state_is_active())

    # Test Undo Spawn
    def test_undo_spawn(self):
        self.create_test_grid()
        self.create_spawned_entity()

        self.game_state.undo_spawn(1)

        self.assertIsNone(self.game_state.get_entity_from_list(1))

    # Test Undo Spawn Decreases Entity Counter
    def test_undo_spawn_decreases_entity_counter(self):
        self.create_test_grid()
        self.create_spawned_entity()

        self.game_state.undo_spawn(1)

        # Spawn another entity and verify its ID
        self.game_state.spawn_entity(1, 1, "warrior")

        entity_info = self.game_state.get_entity_info_from_list(1)
        self.assertIsNotNone(entity_info)

    # Test Undo Spawn Removes Entity From Grid
    def test_undo_spawn_removes_entity_from_grid(self):
        self.create_test_grid()
        self.create_spawned_entity(x=0, y=0)

        self.game_state.undo_spawn(1)

        # Verify the entity no longer occupies its original tile
        self.assertIsNone(self.game_state.get_entity_id_from_tile(0, 0))

        # Test Restore Entity Health

    def test_restore_entity_health(self):
        self.create_test_grid()
        self.create_spawned_entity()

        original_health = self.game_state.get_entity_info_from_list(1).health

        self.game_state.update_single_entity_stat(1, "Health", 100)
        self.game_state.restore_entity_health(1, 20)

        entity_info = self.game_state.get_entity_info_from_list(1)
        self.assertEqual(entity_info.health, original_health)

    # Test Restore Entity Health With Partial Damage
    def test_restore_entity_health_partial_damage(self):
        self.create_test_grid()
        self.create_spawned_entity()

        damage = 10

        self.game_state.update_single_entity_stat(1, "Health", 100)
        self.game_state.restore_entity_health(1, damage)

        entity_info = self.game_state.get_entity_info_from_list(1)
        self.assertEqual(entity_info.health, 110)

    # Test Restore Entity Health With Zero Damage
    def test_restore_entity_health_zero_damage(self):
        self.create_test_grid()
        self.create_spawned_entity()

        original_health = self.game_state.get_entity_info_from_list(1).health

        self.game_state.restore_entity_health(1, 0)

        entity_info = self.game_state.get_entity_info_from_list(1)
        self.assertEqual(entity_info.health, original_health)

    # Success
    def test_undo_cast_restores_mana_and_health(self):
        # Create test grid
        self.create_test_grid()

        # Create caster and target
        self.create_spawned_entity("mage")
        self.game_state.spawn_entity(1, 1, "goblin")

        # Set original stats
        self.game_state.update_single_entity_stat(1, "Mana", 100)
        self.game_state.update_single_entity_stat(2, "Health", 45)

        # Change stats to simulate casting a spell
        self.game_state.update_single_entity_stat(1, "Mana", 75)
        self.game_state.update_single_entity_stat(2, "Health", 20)

        # Undo the spell cast
        self.game_state.undo_cast(1, 2, 100, 45)

        # Get updated entity info
        caster_info = self.game_state.get_entity_info_from_list(1)
        target_info = self.game_state.get_entity_info_from_list(2)

        # Check restored stats
        self.assertEqual(caster_info.mana, 100)
        self.assertEqual(target_info.health, 45)

    # Success
    def test_undo_cast_marks_game_state_as_unsaved(self):
        # Create test grid
        self.create_test_grid()

        # Create caster and target
        self.create_spawned_entity("mage")
        self.game_state.spawn_entity(1, 1, "goblin")

        # Mark game state as saved
        self.game_state.mark_as_saved()

        # Undo the spell cast
        self.game_state.undo_cast(1, 2, 100, 45)

        # Check game state is marked as unsaved
        self.assertFalse(self.game_state._GameState__is_saved)

    # Success
    def test_undo_cast_restores_mana_without_changing_other_stats(self):
        # Create test grid
        self.create_test_grid()

        # Create caster and target
        self.create_spawned_entity("mage")
        self.game_state.spawn_entity(1, 1, "goblin")

        # Get original target attack
        original_attack = self.game_state.get_entity_info_from_list(2).attack

        # Set mana and health to restore
        self.game_state.undo_cast(1, 2, 100, 45)

        # Get updated entity info
        caster_info = self.game_state.get_entity_info_from_list(1)
        target_info = self.game_state.get_entity_info_from_list(2)

        # Check restored stats
        self.assertEqual(caster_info.mana, 100)
        self.assertEqual(target_info.health, 45)

        # Check unrelated stats remain unchanged
        self.assertEqual(target_info.attack, original_attack)

    # Success
    def test_get_equipped_item_info_returns_matching_slot(self):
        # Create GameState
        test_game_state = GameState.__new__(GameState)

        # Create equipped items
        weapon = MagicMock()
        weapon.name = "Iron Sword"
        weapon.slot = "Weapon"

        armor = MagicMock()
        armor.name = "Iron Chestplate"
        armor.slot = "Armor"

        # Create entity info
        entity_info = MagicMock()
        entity_info.inventory = [weapon, armor]

        # Mock entity info lookup
        test_game_state.get_entity_info_from_list = MagicMock(return_value=entity_info)

        # Get equipped weapon info
        result = test_game_state.get_equipped_item_info(1, "Weapon")

        # Verify result
        self.assertIs(result, weapon)
        test_game_state.get_entity_info_from_list.assert_called_once_with(1)

    # Success
    def test_get_equipped_item_info_returns_matching_slot_case_insensitive(self):
        # Create GameState
        test_game_state = GameState.__new__(GameState)

        # Create equipped item
        weapon = MagicMock()
        weapon.name = "Iron Sword"
        weapon.slot = "Weapon"

        # Create entity info
        entity_info = MagicMock()
        entity_info.inventory = [weapon]

        # Mock entity info lookup
        test_game_state.get_entity_info_from_list = MagicMock(return_value=entity_info)

        # Get equipped item info
        result = test_game_state.get_equipped_item_info(1, "weapon")

        # Verify result
        self.assertIs(result, weapon)

    # Success
    def test_get_equipped_item_info_accepts_equipment_slot_enum(self):
        # Create GameState
        test_game_state = GameState.__new__(GameState)

        # Create equipped item
        weapon = MagicMock()
        weapon.name = "Iron Sword"
        weapon.slot = "Weapon"

        # Create entity info
        entity_info = MagicMock()
        entity_info.inventory = [weapon]

        # Mock entity info lookup
        test_game_state.get_entity_info_from_list = MagicMock(return_value=entity_info)

        # Get equipped item info
        result = test_game_state.get_equipped_item_info(1, dl.EquipmentSlot.WEAPON)

        # Verify result
        self.assertIs(result, weapon)

    # Failure
    def test_get_equipped_item_info_returns_none_for_empty_slot(self):
        # Create GameState
        test_game_state = GameState.__new__(GameState)

        # Create equipped item
        armor = MagicMock()
        armor.name = "Iron Chestplate"
        armor.slot = "Armor"

        # Create entity info
        entity_info = MagicMock()
        entity_info.inventory = [armor]

        # Mock entity info lookup
        test_game_state.get_entity_info_from_list = MagicMock(return_value=entity_info)

        # Get item info for an empty slot
        result = test_game_state.get_equipped_item_info(1, "Weapon")

        # Verify result
        self.assertIsNone(result)

    # Failure
    def test_get_equipped_item_info_returns_none_for_invalid_slot(self):
        # Create GameState
        test_game_state = GameState.__new__(GameState)

        # Create entity info
        entity_info = MagicMock()
        entity_info.inventory = []

        # Mock entity info lookup
        test_game_state.get_entity_info_from_list = MagicMock(return_value=entity_info)

        # Get item info for an invalid slot
        result = test_game_state.get_equipped_item_info(1, "Invalid")

        # Verify result
        self.assertIsNone(result)

    # Test get_nearest_player - no players
    def test_get_nearest_player_no_players(self):
        self.create_test_grid(7, 7)

        self.game_state.spawn_entity(1, 2, "goblin")

        goblin_info = self.game_state.get_entity_info_from_list(1)

        result = self.game_state.get_nearest_player(goblin_info)

        self.assertIsNone(result)

    # Test get_nearest_player - single warrior
    def test_get_nearest_player_single_warrior(self):
        self.create_test_grid(7, 7)

        self.game_state.spawn_entity(1, 2, "goblin")
        self.game_state.spawn_entity(4, 2, "warrior")

        goblin_info = self.game_state.get_entity_info_from_list(1)

        result = self.game_state.get_nearest_player(goblin_info)

        self.assertEqual(result.id, 2)

    # Test get_nearest_player - single mage
    def test_get_nearest_player_single_mage(self):
        self.create_test_grid(7, 7)

        self.game_state.spawn_entity(1, 2, "goblin")
        self.game_state.spawn_entity(5, 5, "mage")

        goblin_info = self.game_state.get_entity_info_from_list(1)

        result = self.game_state.get_nearest_player(goblin_info)

        self.assertEqual(result.id, 2)

    # Test get_nearest_player - closest of two players
    def test_get_nearest_player_two_players(self):
        self.create_test_grid(7, 7)

        self.game_state.spawn_entity(1, 2, "goblin")
        self.game_state.spawn_entity(3, 2, "warrior")
        self.game_state.spawn_entity(6, 6, "mage")

        goblin_info = self.game_state.get_entity_info_from_list(1)

        result = self.game_state.get_nearest_player(goblin_info)

        self.assertEqual(result.id, 2)

    # Test get_nearest_player - ignores monsters
    def test_get_nearest_player_ignores_monsters(self):
        self.create_test_grid(7, 7)

        self.game_state.spawn_entity(1, 2, "goblin")
        self.game_state.spawn_entity(2, 2, "skeleton")
        self.game_state.spawn_entity(5, 2, "warrior")

        goblin_info = self.game_state.get_entity_info_from_list(1)

        result = self.game_state.get_nearest_player(goblin_info)

        self.assertEqual(result.id, 3)

    # Test get_nearest_player - unreachable player
    def test_get_nearest_player_unreachable(self):
        self.create_test_grid(7, 7)

        self.game_state.spawn_entity(1, 1, "goblin")
        self.game_state.spawn_entity(3, 3, "warrior")

        # Surround Warrior with walls
        self.game_state.set_game_grid_tile(2, 3, "wall")
        self.game_state.set_game_grid_tile(4, 3, "wall")
        self.game_state.set_game_grid_tile(3, 2, "wall")
        self.game_state.set_game_grid_tile(3, 4, "wall")

        goblin_info = self.game_state.get_entity_info_from_list(1)

        result = self.game_state.get_nearest_player(goblin_info)

        self.assertIsNone(result)

    # Test get_nearest_player - chooses reachable player
    def test_get_nearest_player_reachable_over_blocked(self):
        self.create_test_grid(7, 7)

        self.game_state.spawn_entity(1, 1, "goblin")
        self.game_state.spawn_entity(3, 3, "warrior")
        self.game_state.spawn_entity(5, 5, "mage")

        # Surround Warrior with walls
        self.game_state.set_game_grid_tile(2, 3, "wall")
        self.game_state.set_game_grid_tile(4, 3, "wall")
        self.game_state.set_game_grid_tile(3, 2, "wall")
        self.game_state.set_game_grid_tile(3, 4, "wall")

        goblin_info = self.game_state.get_entity_info_from_list(1)

        result = self.game_state.get_nearest_player(goblin_info)

        self.assertEqual(result.id, 3)

    # Test get_nearest_player - shortest path instead of Manhattan
    def test_get_nearest_player_shortest_path(self):
        self.create_test_grid(7, 7)

        # Goblin
        self.game_state.spawn_entity(1, 2, "goblin")

        # Warrior is geometrically closer
        self.game_state.spawn_entity(5, 2, "warrior")

        # Mage has shorter walking path
        self.game_state.spawn_entity(1, 5, "mage")

        # Wall blocks direct route to Warrior
        for y in range(4):
            self.game_state.set_game_grid_tile(3, y, "wall")

        goblin_info = self.game_state.get_entity_info_from_list(1)

        result = self.game_state.get_nearest_player(goblin_info)

        # Mage should be selected
        self.assertEqual(result.id, 3)

    # Test get_nearest_player - no grid
    def test_get_nearest_player_no_grid(self):
        # No grid has been created
        goblin_info = MagicMock()
        goblin_info.position = [1, 2]

        result = self.game_state.get_nearest_player(goblin_info)

        self.assertIsNone(result)

    # Test get_distance_between_entities - no grid
    def test_get_distance_between_entities_no_grid(self):
        entity_info = MagicMock()
        entity_info.position = [1, 2]

        target_info = MagicMock()
        target_info.position = [4, 2]

        result = self.game_state.get_distance_between_entities(entity_info, target_info)

        self.assertIsNone(result)

    # Test get_distance_between_entities - horizontal path
    def test_get_distance_between_entities_horizontal(self):
        self.create_test_grid(7, 7)

        self.game_state.spawn_entity(1, 2, "goblin")
        self.game_state.spawn_entity(5, 2, "warrior")

        entity_info = self.game_state.get_entity_info_from_list(1)
        target_info = self.game_state.get_entity_info_from_list(2)

        result = self.game_state.get_distance_between_entities(entity_info, target_info)

        self.assertEqual(result, 4)

    # Test get_distance_between_entities - diagonal positions
    def test_get_distance_between_entities_diagonal(self):
        self.create_test_grid(7, 7)

        self.game_state.spawn_entity(1, 1, "goblin")
        self.game_state.spawn_entity(4, 4, "warrior")

        entity_info = self.game_state.get_entity_info_from_list(1)
        target_info = self.game_state.get_entity_info_from_list(2)

        result = self.game_state.get_distance_between_entities(entity_info, target_info)

        self.assertEqual(result, 6)

    # Test get_distance_between_entities - path around wall
    def test_get_distance_between_entities_around_wall(self):
        self.create_test_grid(7, 7)

        self.game_state.spawn_entity(1, 2, "goblin")
        self.game_state.spawn_entity(5, 2, "warrior")

        # Block direct path
        self.game_state.set_game_grid_tile(3, 2, "wall")

        entity_info = self.game_state.get_entity_info_from_list(1)
        target_info = self.game_state.get_entity_info_from_list(2)

        result = self.game_state.get_distance_between_entities(entity_info, target_info)

        self.assertEqual(result, 6)

    # Test get_distance_between_entities - unreachable target
    def test_get_distance_between_entities_unreachable(self):
        self.create_test_grid(7, 7)

        self.game_state.spawn_entity(1, 1, "goblin")
        self.game_state.spawn_entity(3, 3, "warrior")

        # Surround target with walls
        self.game_state.set_game_grid_tile(2, 3, "wall")
        self.game_state.set_game_grid_tile(4, 3, "wall")
        self.game_state.set_game_grid_tile(3, 2, "wall")
        self.game_state.set_game_grid_tile(3, 4, "wall")

        entity_info = self.game_state.get_entity_info_from_list(1)
        target_info = self.game_state.get_entity_info_from_list(2)

        result = self.game_state.get_distance_between_entities(entity_info, target_info)

        self.assertIsNone(result)

    # Test get_distance_between_entities - occupied tile blocks path
    def test_get_distance_between_entities_occupied_corridor(self):
        self.create_test_grid(7, 7)

        self.game_state.spawn_entity(1, 2, "goblin")
        self.game_state.spawn_entity(5, 2, "warrior")
        self.game_state.spawn_entity(3, 2, "skeleton")

        # Create corridor
        for x in range(7):
            self.game_state.set_game_grid_tile(x, 1, "wall")
            self.game_state.set_game_grid_tile(x, 3, "wall")

        entity_info = self.game_state.get_entity_info_from_list(1)
        target_info = self.game_state.get_entity_info_from_list(2)

        result = self.game_state.get_distance_between_entities(entity_info, target_info)

        self.assertIsNone(result)

    # Test get_flee_position - no grid
    def test_get_flee_position_no_grid(self):
        entity_info = MagicMock()
        entity_info.position = [2, 2]

        target_info = MagicMock()
        target_info.position = [3, 2]

        result = self.game_state.get_flee_position(entity_info, target_info)

        self.assertIsNone(result)

    # Test get_flee_position - flee left
    def test_get_flee_position_left(self):
        self.create_test_grid(7, 7)

        self.game_state.spawn_entity(3, 3, "goblin")
        self.game_state.spawn_entity(4, 3, "warrior")

        entity_info = self.game_state.get_entity_info_from_list(1)
        target_info = self.game_state.get_entity_info_from_list(2)

        # Block alternative escape routes
        self.game_state.set_game_grid_tile(3, 2, "wall")
        self.game_state.set_game_grid_tile(3, 4, "wall")

        result = self.game_state.get_flee_position(entity_info, target_info)

        self.assertIn(result, [[0, 0], [0, 6]])

    # Test get_flee_position - flee right
    def test_get_flee_position_right(self):
        self.create_test_grid(7, 7)

        self.game_state.spawn_entity(3, 3, "goblin")
        self.game_state.spawn_entity(2, 3, "warrior")

        entity_info = self.game_state.get_entity_info_from_list(1)
        target_info = self.game_state.get_entity_info_from_list(2)

        # Block alternative escape routes
        self.game_state.set_game_grid_tile(3, 2, "wall")
        self.game_state.set_game_grid_tile(3, 4, "wall")

        result = self.game_state.get_flee_position(entity_info, target_info)

        self.assertIn(result, [[6, 0], [6, 6]])

    # Test get_flee_position - flee upward
    def test_get_flee_position_up(self):
        self.create_test_grid(7, 7)

        self.game_state.spawn_entity(3, 3, "goblin")
        self.game_state.spawn_entity(3, 2, "warrior")

        entity_info = self.game_state.get_entity_info_from_list(1)
        target_info = self.game_state.get_entity_info_from_list(2)

        result = self.game_state.get_flee_position(entity_info, target_info)

        self.assertIn(result, [[0, 6], [6, 6]])

    # Test get_flee_position - flee downward
    def test_get_flee_position_down(self):
        self.create_test_grid(7, 7)

        self.game_state.spawn_entity(3, 3, "goblin")
        self.game_state.spawn_entity(3, 4, "warrior")

        entity_info = self.game_state.get_entity_info_from_list(1)
        target_info = self.game_state.get_entity_info_from_list(2)

        result = self.game_state.get_flee_position(entity_info, target_info)

        self.assertIn(result, [[0, 0], [6, 0]])

    # Test get_flee_position - surrounded by walls
    def test_get_flee_position_surrounded_by_walls(self):
        self.create_test_grid(7, 7)

        self.game_state.spawn_entity(3, 3, "goblin")
        self.game_state.spawn_entity(5, 5, "warrior")

        # Surround monster with walls
        self.game_state.set_game_grid_tile(2, 3, "wall")
        self.game_state.set_game_grid_tile(4, 3, "wall")
        self.game_state.set_game_grid_tile(3, 2, "wall")
        self.game_state.set_game_grid_tile(3, 4, "wall")

        entity_info = self.game_state.get_entity_info_from_list(1)
        target_info = self.game_state.get_entity_info_from_list(2)

        result = self.game_state.get_flee_position(entity_info, target_info)

        self.assertIsNone(result)

    # Test get_flee_position - occupied escape tile
    def test_get_flee_position_occupied_tile(self):
        self.create_test_grid(7, 7)

        self.game_state.spawn_entity(3, 3, "goblin")
        self.game_state.spawn_entity(4, 3, "warrior")

        # Occupy preferred escape tile
        self.game_state.spawn_entity(2, 3, "skeleton")

        # Block other escape routes
        self.game_state.set_game_grid_tile(3, 2, "wall")
        self.game_state.set_game_grid_tile(3, 4, "wall")

        entity_info = self.game_state.get_entity_info_from_list(1)
        target_info = self.game_state.get_entity_info_from_list(2)

        result = self.game_state.get_flee_position(entity_info, target_info)

        self.assertIsNone(result)

    # Test get_flee_position - alternative escape tile
    def test_get_flee_position_alternative_tile(self):
        self.create_test_grid(7, 7)

        self.game_state.spawn_entity(3, 3, "goblin")
        self.game_state.spawn_entity(4, 3, "warrior")

        # Block left escape route
        self.game_state.set_game_grid_tile(2, 3, "wall")

        entity_info = self.game_state.get_entity_info_from_list(1)
        target_info = self.game_state.get_entity_info_from_list(2)

        result = self.game_state.get_flee_position(entity_info, target_info)

        # Both vertical directions increase distance
        self.assertIn(result, [[0, 0], [0, 6]])

    # Test get_flee_position - does not move closer
    def test_get_flee_position_no_better_tile(self):
        self.create_test_grid(7, 7)

        self.game_state.spawn_entity(0, 0, "goblin")
        self.game_state.spawn_entity(1, 1, "warrior")

        # Block both possible escape tiles
        self.game_state.set_game_grid_tile(1, 0, "wall")
        self.game_state.set_game_grid_tile(0, 1, "wall")

        entity_info = self.game_state.get_entity_info_from_list(1)
        target_info = self.game_state.get_entity_info_from_list(2)

        result = self.game_state.get_flee_position(entity_info, target_info)

        self.assertIsNone(result)

    # Test get_flee_position - stays within grid bounds
    def test_get_flee_position_grid_boundary(self):
        self.create_test_grid(7, 7)

        self.game_state.spawn_entity(0, 0, "goblin")
        self.game_state.spawn_entity(1, 0, "warrior")

        entity_info = self.game_state.get_entity_info_from_list(1)
        target_info = self.game_state.get_entity_info_from_list(2)

        result = self.game_state.get_flee_position(entity_info, target_info)

        self.assertEqual(result, [0, 6])

    # Test get_shortest_path_between_entities - no grid
    def test_get_shortest_path_between_entities_no_grid(self):
        entity_info = MagicMock()
        entity_info.position = [1, 2]

        target_info = MagicMock()
        target_info.position = [4, 2]

        result = self.game_state.get_shortest_path_between_entities(
            entity_info, target_info
        )

        self.assertIsNone(result)

    # Test get_shortest_path_between_entities - horizontal path
    def test_get_shortest_path_between_entities_horizontal(self):
        self.create_test_grid(7, 7)

        self.game_state.spawn_entity(1, 2, "goblin")
        self.game_state.spawn_entity(5, 2, "warrior")

        entity_info = self.game_state.get_entity_info_from_list(1)
        target_info = self.game_state.get_entity_info_from_list(2)

        result = self.game_state.get_shortest_path_between_entities(
            entity_info, target_info
        )

        expected_path = [
            (1, 2),
            (2, 2),
            (3, 2),
            (4, 2),
            (5, 2),
        ]

        self.assertEqual(result, expected_path)

    # Test get_shortest_path_between_entities - diagonal path
    def test_get_shortest_path_between_entities_diagonal(self):
        self.create_test_grid(7, 7)

        self.game_state.spawn_entity(1, 1, "goblin")
        self.game_state.spawn_entity(4, 4, "warrior")

        entity_info = self.game_state.get_entity_info_from_list(1)
        target_info = self.game_state.get_entity_info_from_list(2)

        result = self.game_state.get_shortest_path_between_entities(
            entity_info, target_info
        )

        self.assertIsNotNone(result)
        self.assertEqual(result[0], (1, 1))
        self.assertEqual(result[-1], (4, 4))
        self.assertEqual(len(result), 7)

    # Test get_shortest_path_between_entities - around wall
    def test_get_shortest_path_between_entities_around_wall(self):
        self.create_test_grid(7, 7)

        self.game_state.spawn_entity(1, 2, "goblin")
        self.game_state.spawn_entity(5, 2, "warrior")

        # Block direct path
        self.game_state.set_game_grid_tile(3, 2, "wall")

        entity_info = self.game_state.get_entity_info_from_list(1)
        target_info = self.game_state.get_entity_info_from_list(2)

        result = self.game_state.get_shortest_path_between_entities(
            entity_info, target_info
        )

        self.assertIsNotNone(result)
        self.assertEqual(result[0], (1, 2))
        self.assertEqual(result[-1], (5, 2))
        self.assertEqual(len(result), 7)
        self.assertNotIn((3, 2), result)

    # Test get_shortest_path_between_entities - unreachable target
    def test_get_shortest_path_between_entities_unreachable(self):
        self.create_test_grid(7, 7)

        self.game_state.spawn_entity(1, 1, "goblin")
        self.game_state.spawn_entity(3, 3, "warrior")

        # Surround target with walls
        self.game_state.set_game_grid_tile(2, 3, "wall")
        self.game_state.set_game_grid_tile(4, 3, "wall")
        self.game_state.set_game_grid_tile(3, 2, "wall")
        self.game_state.set_game_grid_tile(3, 4, "wall")

        entity_info = self.game_state.get_entity_info_from_list(1)
        target_info = self.game_state.get_entity_info_from_list(2)

        result = self.game_state.get_shortest_path_between_entities(
            entity_info, target_info
        )

        self.assertIsNone(result)

    # Test get_shortest_path_between_entities - occupied corridor
    def test_get_shortest_path_between_entities_occupied_corridor(self):
        self.create_test_grid(7, 7)

        self.game_state.spawn_entity(1, 2, "goblin")
        self.game_state.spawn_entity(5, 2, "warrior")
        self.game_state.spawn_entity(3, 2, "skeleton")

        # Create corridor
        for x in range(7):
            self.game_state.set_game_grid_tile(x, 1, "wall")
            self.game_state.set_game_grid_tile(x, 3, "wall")

        entity_info = self.game_state.get_entity_info_from_list(1)
        target_info = self.game_state.get_entity_info_from_list(2)

        result = self.game_state.get_shortest_path_between_entities(
            entity_info, target_info
        )

        self.assertIsNone(result)

    # Test get_shortest_path_between_entities - occupied target
    def test_get_shortest_path_between_entities_occupied_target(self):
        self.create_test_grid(7, 7)

        self.game_state.spawn_entity(1, 2, "goblin")
        self.game_state.spawn_entity(4, 2, "warrior")

        entity_info = self.game_state.get_entity_info_from_list(1)
        target_info = self.game_state.get_entity_info_from_list(2)

        result = self.game_state.get_shortest_path_between_entities(
            entity_info, target_info
        )

        expected_path = [
            (1, 2),
            (2, 2),
            (3, 2),
            (4, 2),
        ]

        self.assertEqual(result, expected_path)

    # Test get_shortest_path_between_entities - distance consistency
    def test_get_shortest_path_between_entities_matches_distance(self):
        self.create_test_grid(7, 7)

        self.game_state.spawn_entity(1, 2, "goblin")
        self.game_state.spawn_entity(5, 2, "warrior")

        # Place obstacle
        self.game_state.set_game_grid_tile(3, 2, "wall")

        entity_info = self.game_state.get_entity_info_from_list(1)
        target_info = self.game_state.get_entity_info_from_list(2)

        path = self.game_state.get_shortest_path_between_entities(
            entity_info, target_info
        )

        distance = self.game_state.get_distance_between_entities(
            entity_info, target_info
        )

        self.assertIsNotNone(path)
        self.assertEqual(distance, len(path) - 1)
        self.assertEqual(distance, 6)

    # Test Spawn Entity - Goblin State Manager
    # Checks that spawning a Goblin initializes DefendingState
    def test_spawn_entity_goblin_state_manager(self):
        self.create_test_grid()

        entity_id = self.game_state.spawn_entity(2, 2, "goblin")

        entity = self.game_state.get_entity_from_list(entity_id)

        self.assertIsNotNone(entity)
        self.assertEqual(entity.get_entity_state_name(), "Defending")

    # Test Spawn Entity - Skeleton State Manager
    # Checks that spawning a Skeleton initializes DefendingState
    def test_spawn_entity_skeleton_state_manager(self):
        self.create_test_grid()

        entity_id = self.game_state.spawn_entity(2, 2, "skeleton")

        entity = self.game_state.get_entity_from_list(entity_id)

        self.assertIsNotNone(entity)
        self.assertEqual(entity.get_entity_state_name(), "Defending")

    # Test Spawn Entity - Warrior State Manager
    # Checks that Warriors do not have behavioral states
    def test_spawn_entity_warrior_no_state_manager(self):
        self.create_test_grid()

        entity_id = self.game_state.spawn_entity(2, 2, "warrior")

        entity = self.game_state.get_entity_from_list(entity_id)

        self.assertIsNone(entity.get_entity_state_name())

    # Test Spawn Entity - Mage State Manager
    # Checks that Mages do not have behavioral states
    def test_spawn_entity_mage_no_state_manager(self):
        self.create_test_grid()

        entity_id = self.game_state.spawn_entity(2, 2, "mage")

        entity = self.game_state.get_entity_from_list(entity_id)

        self.assertIsNone(entity.get_entity_state_name())

    # Test Spawn Entity - Initializes State Manager
    # Checks that the new entity receives the current GameState
    def test_spawn_entity_initializes_state_manager(self):
        self.create_test_grid()

        with patch.object(
            ent.Goblin, "initialize_state_manager", autospec=True
        ) as mock_initialize:

            entity_id = self.game_state.spawn_entity(2, 2, "goblin")

        entity = self.game_state.get_entity_from_list(entity_id)

        self.assertEqual(
            mock_initialize.call_args_list,
            [call(entity, None), call(entity, self.game_state)],
        )

    # Test Spawn Entity - Updates Entity
    # Checks that entity stats are updated after spawning
    def test_spawn_entity_calls_update_entity(self):
        self.create_test_grid()

        with patch.object(self.game_state, "update_entity") as mock_update:

            entity_id = self.game_state.spawn_entity(2, 2, "goblin")

        self.assertEqual(entity_id, 1)
        mock_update.assert_called_once_with(1)

    # Test Spawn Entity - Initializes Before Updating
    # Checks that the state manager is initialized before stats update
    def test_spawn_entity_initialization_order(self):
        self.create_test_grid()

        # Track method execution order
        call_order = []

        original_initialize = ent.Goblin.initialize_state_manager

        def track_initialize(entity, game_state):
            call_order.append("initialize")
            return original_initialize(entity, game_state)

        def track_update(entity_id):
            call_order.append("update")

        with patch.object(
            ent.Goblin, "initialize_state_manager", track_initialize
        ), patch.object(self.game_state, "update_entity", side_effect=track_update):
            self.game_state.spawn_entity(2, 2, "goblin")

        self.assertEqual(call_order, ["initialize", "initialize", "update"])

    # Test Spawn Entity - Returns Correct ID
    # Checks that each successful spawn returns its assigned ID
    def test_spawn_entity_returns_correct_ids(self):
        self.create_test_grid()

        first_id = self.game_state.spawn_entity(0, 0, "warrior")
        second_id = self.game_state.spawn_entity(1, 0, "goblin")
        third_id = self.game_state.spawn_entity(2, 0, "skeleton")

        self.assertEqual(first_id, 1)
        self.assertEqual(second_id, 2)
        self.assertEqual(third_id, 3)

    # Test Spawn Entity - Failed Spawn
    # Checks that a failed Grid spawn returns None
    def test_spawn_entity_failed_spawn(self):
        self.create_test_grid()

        # Mock Grid.spawn_entity to fail
        with patch.object(
            self.game_state._GameState__grid, "spawn_entity", return_value=None
        ):
            result = self.game_state.spawn_entity(2, 2, "goblin")

        self.assertIsNone(result)
        self.assertFalse(self.game_state.entities_exists())

        # Entity ID counter should remain unchanged
        self.assertEqual(self.game_state._GameState__entity_ids_issued, 1)

    # Test Spawn Entity - Failed Spawn Preserves ID
    # Checks that a failed spawn does not consume an entity ID
    def test_spawn_entity_failed_spawn_preserves_id(self):
        self.create_test_grid()

        # Force first spawn to fail
        with patch.object(
            self.game_state._GameState__grid, "spawn_entity", return_value=None
        ):
            failed_id = self.game_state.spawn_entity(0, 0, "goblin")

        # Spawn valid entity afterward
        successful_id = self.game_state.spawn_entity(1, 1, "warrior")

        self.assertIsNone(failed_id)
        self.assertEqual(successful_id, 1)

    # Test Spawn Entity - Registers Real Entity
    # Checks that GameState stores the actual spawned entity
    def test_spawn_entity_registers_real_entity(self):
        self.create_test_grid()

        entity_id = self.game_state.spawn_entity(2, 2, "goblin")

        entity = self.game_state.get_entity_from_list(entity_id)

        self.assertIsNotNone(entity)
        self.assertEqual(entity.get_entity_state_name(), "Defending")
        self.assertEqual(entity.get_info().position, (2, 2))

    # Test Spawn Entity - Marks Game As Unsaved
    # Checks that spawning changes the saved-state flag
    def test_spawn_entity_marks_game_unsaved(self):
        self.create_test_grid()

        # Simulate saved game
        self.game_state.mark_as_saved()

        self.assertTrue(self.game_state.get_game_state_info()[2])

        # Spawn entity
        self.game_state.spawn_entity(2, 2, "goblin")

        # Game should now be unsaved
        self.assertFalse(self.game_state.get_game_state_info()[2])

    # Test Spawn Entity - Converts String Coordinates
    # Checks that coordinates are converted to integers
    def test_spawn_entity_string_coordinates(self):
        self.create_test_grid()

        entity_id = self.game_state.spawn_entity("2", "3", "goblin")

        entity_info = self.game_state.get_entity_info_from_list(entity_id)

        self.assertEqual(entity_info.position, (2, 3))
        self.assertTrue(self.game_state.is_grid_tile_occupied(2, 3))

    # Test Spawn Entity - Failed Spawn Preserves Saved Status
    # Checks that unsuccessful spawning does not mark the game unsaved
    def test_spawn_entity_failed_spawn_preserves_saved_status(self):
        self.create_test_grid()

        # Mark game as saved
        self.game_state.mark_as_saved()

        # Force spawning failure
        with patch.object(
            self.game_state._GameState__grid, "spawn_entity", return_value=None
        ):
            result = self.game_state.spawn_entity(2, 2, "goblin")

        self.assertIsNone(result)

        # Saved status should remain unchanged
        self.assertTrue(self.game_state.get_game_state_info()[2])

    # Test Process AI For All Entities
    # Verify active AI entities update their behavioral state
    def test_process_ai_for_all_entities(self):
        self.create_test_grid()
        self.game_state.spawn_entity(2, 2, "goblin")

        goblin = self.game_state.get_entity_from_list(1)

        with patch.object(goblin, "update_entity_state") as mock_update:
            self.game_state.process_ai_for_all_entities()

            mock_update.assert_called_once_with()

    # Test Process AI For Multiple Entities
    # Verify all active AI entities are updated
    def test_process_ai_for_all_entities_multiple(self):
        self.create_test_grid()
        self.game_state.spawn_entity(1, 1, "goblin")
        self.game_state.spawn_entity(3, 3, "skeleton")

        goblin = self.game_state.get_entity_from_list(1)
        skeleton = self.game_state.get_entity_from_list(2)

        with patch.object(goblin, "update_entity_state") as mock_goblin:
            with patch.object(skeleton, "update_entity_state") as mock_skeleton:
                self.game_state.process_ai_for_all_entities()

                mock_goblin.assert_called_once_with()
                mock_skeleton.assert_called_once_with()

    # Test Process AI Skips Non-AI Entities
    # Verify entities without behavioral states are skipped
    def test_process_ai_for_all_entities_no_state(self):
        self.create_test_grid()
        self.game_state.spawn_entity(1, 1, "warrior")
        self.game_state.spawn_entity(3, 3, "goblin")

        warrior = self.game_state.get_entity_from_list(1)
        goblin = self.game_state.get_entity_from_list(2)

        with patch.object(warrior, "update_entity_state") as mock_warrior:
            with patch.object(goblin, "update_entity_state") as mock_goblin:
                self.game_state.process_ai_for_all_entities()

                mock_warrior.assert_not_called()
                mock_goblin.assert_called_once_with()

    # Test Process AI Skips Dead Entities
    # Verify dead AI entities are not updated
    def test_process_ai_for_all_entities_dead(self):
        self.create_test_grid()
        self.game_state.spawn_entity(2, 2, "goblin")

        goblin = self.game_state.get_entity_from_list(1)

        # Mock dead status in entity information
        dead_info = MagicMock()
        dead_info.temp_buffs = ((("Name", "Dead"), ("Turns", 0)),)

        with patch.object(goblin, "get_info", return_value=dead_info):
            with patch.object(goblin, "update_entity_state") as mock_update:
                self.game_state.process_ai_for_all_entities()

                mock_update.assert_not_called()

    # Test Process AI Skips Missing Entities
    # Verify removed entities are skipped during processing
    def test_process_ai_for_all_entities_missing(self):
        self.create_test_grid()
        self.game_state.spawn_entity(2, 2, "goblin")

        goblin = self.game_state.get_entity_from_list(1)

        with patch.object(self.game_state, "get_entity_from_list", return_value=None):
            with patch.object(goblin, "update_entity_state") as mock_update:
                self.game_state.process_ai_for_all_entities()

                mock_update.assert_not_called()

    # Test Process AI With No Entities
    # Verify processing an empty entity list does not raise an error
    def test_process_ai_for_all_entities_empty(self):
        self.create_test_grid()

        with patch.object(self.game_state, "get_entity_from_list") as mock_get_entity:
            self.game_state.process_ai_for_all_entities()

            mock_get_entity.assert_not_called()

    # Test Spawn Entity - Ogre State Manager
    # Checks that spawning an Ogre initializes DefendingState
    def test_spawn_entity_ogre_state_manager(self):
        self.create_test_grid()
        entity_id = self.game_state.spawn_entity(2, 2, "ogre")
        entity = self.game_state.get_entity_from_list(entity_id)

        self.assertIsNotNone(entity)
        self.assertEqual(entity.get_entity_state_name(), "Defending")

    # Test Spawn Entity - Ogre State Manager Initialization
    # Checks that the Ogre receives the current GameState
    def test_spawn_entity_ogre_initializes_state_manager(self):
        self.create_test_grid()

        with patch.object(
            ent.Ogre, "initialize_state_manager", autospec=True
        ) as mock_initialize:
            entity_id = self.game_state.spawn_entity(2, 2, "ogre")

        entity = self.game_state.get_entity_from_list(entity_id)
        self.assertEqual(
            mock_initialize.call_args_list,
            [call(entity, None), call(entity, self.game_state)],
        )

    # Test Process AI - Ogre
    # Checks that an active Ogre receives an AI update
    def test_process_ai_for_all_entities_ogre(self):
        self.create_test_grid()
        entity_id = self.game_state.spawn_entity(2, 2, "ogre")
        ogre = self.game_state.get_entity_from_list(entity_id)

        with patch.object(ogre, "update_entity_state") as mock_update:
            self.game_state.process_ai_for_all_entities()

        mock_update.assert_called_once_with()

    # Test Process AI - Multiple Enemy Types
    # Checks that Goblins, Skeletons, and Ogres all receive updates
    def test_process_ai_for_all_enemy_types(self):
        self.create_test_grid()
        self.game_state.spawn_entity(0, 0, "goblin")
        self.game_state.spawn_entity(1, 1, "skeleton")
        self.game_state.spawn_entity(2, 2, "ogre")

        enemies = [self.game_state.get_entity_from_list(i) for i in (1, 2, 3)]
        with patch.object(
            enemies[0], "update_entity_state"
        ) as goblin_update, patch.object(
            enemies[1], "update_entity_state"
        ) as skeleton_update, patch.object(
            enemies[2], "update_entity_state"
        ) as ogre_update:
            self.game_state.process_ai_for_all_entities()

        goblin_update.assert_called_once_with()
        skeleton_update.assert_called_once_with()
        ogre_update.assert_called_once_with()

    # Test Restore Memento - Ogre State
    # Checks that restoring a game preserves an Ogre's behavioral state
    def test_restore_memento_ogre_state(self):
        self.create_test_grid()
        entity_id = self.game_state.spawn_entity(2, 2, "ogre")
        original = self.game_state.get_entity_from_list(entity_id)
        self.assertEqual(original.get_entity_state_name(), "Defending")

        command_manager = CommandManager()
        game_state_manager = GameStateManager()
        memento = self.game_state.create_memento(command_manager)
        self.game_state.restore(memento, command_manager, game_state_manager)

        restored = self.game_state.get_entity_from_list(entity_id)
        self.assertIsNot(restored, original)
        self.assertEqual(restored.get_entity_state_name(), "Defending")

    # Equipment and consumable Memento regression tests

    def test_create_memento_preserves_equipped_item_details(self):
        self.create_test_grid()
        self.create_spawned_entity()
        self.game_state.equip_item(
            1, self.game_state.create_item("ironsword"), "Weapon"
        )
        manager = CommandManager()

        original = self.game_state.get_entity_from_list(1).create_memento()
        snapshot = self.game_state.create_memento(manager)
        equipped = snapshot.entity_mementos[0].inventory.data[0]

        self.assertEqual(equipped.name, original.inventory.data[0].name)
        self.assertEqual(equipped.slot, original.inventory.data[0].slot)
        self.assertEqual(equipped.rarity, original.inventory.data[0].rarity)
        self.assertEqual(
            equipped.rolled_effects, original.inventory.data[0].rolled_effects
        )

    def test_create_memento_preserves_backpack_equipment(self):
        self.create_test_grid()
        self.create_spawned_entity()
        self.game_state.add_item_to_backpack(
            1, self.game_state.create_item("ironsword")
        )

        snapshot = self.game_state.create_memento(CommandManager())
        item = snapshot.entity_mementos[0].backpack.items[0]

        self.assertIsInstance(item, equipment.EquipmentMemento)
        self.assertEqual(item.name.lower(), "ironsword")
        self.assertIsNotNone(item.slot)

    def test_create_memento_preserves_backpack_consumable(self):
        self.create_test_grid()
        self.create_spawned_entity()
        self.game_state.add_item_to_backpack(
            1, self.game_state.create_item("smallhealthpotion")
        )

        snapshot = self.game_state.create_memento(CommandManager())
        item = snapshot.entity_mementos[0].backpack.items[0]

        self.assertIsInstance(item, equipment.ConsumableMemento)
        self.assertEqual(item.equipment_memento.name.lower(), "smallhealthpotion")
        self.assertIsNotNone(item.instant_effects)
        self.assertIsNotNone(item.over_time_effects)

    def test_restore_preserves_equipped_item_memento(self):
        self.create_test_grid()
        self.create_spawned_entity()
        self.game_state.equip_item(
            1, self.game_state.create_item("ironsword"), "Weapon"
        )
        manager = CommandManager()
        saved = self.game_state.create_memento(manager)
        original_item = saved.entity_mementos[0].inventory.data[0]

        self.game_state.restore(saved, manager, GameStateManager())
        restored = self.game_state.create_memento(manager)
        restored_item = restored.entity_mementos[0].inventory.data[0]

        self.assertEqual(restored_item, original_item)

    def test_restore_preserves_backpack_equipment_memento(self):
        self.create_test_grid()
        self.create_spawned_entity()
        self.game_state.add_item_to_backpack(
            1, self.game_state.create_item("ironsword")
        )
        manager = CommandManager()
        saved = self.game_state.create_memento(manager)
        original_item = saved.entity_mementos[0].backpack.items[0]

        self.game_state.restore(saved, manager, GameStateManager())
        restored = self.game_state.create_memento(manager)

        self.assertEqual(restored.entity_mementos[0].backpack.items[0], original_item)

    def test_restore_preserves_backpack_consumable_memento(self):
        self.create_test_grid()
        self.create_spawned_entity()
        self.game_state.add_item_to_backpack(
            1, self.game_state.create_item("smallhealthpotion")
        )
        manager = CommandManager()
        saved = self.game_state.create_memento(manager)
        original_item = saved.entity_mementos[0].backpack.items[0]

        self.game_state.restore(saved, manager, GameStateManager())
        restored = self.game_state.create_memento(manager)

        self.assertEqual(restored.entity_mementos[0].backpack.items[0], original_item)

    def test_restore_preserves_tile_item_memento(self):
        self.create_test_grid()
        self.game_state.spawn_loot(2, 2, "ironsword")
        manager = CommandManager()
        saved = self.game_state.create_memento(manager)
        original_item = saved.grid_memento.tiles[2][2].item_list[0]

        self.game_state.restore(saved, manager, GameStateManager())
        restored = self.game_state.create_memento(manager)

        self.assertEqual(restored.grid_memento.tiles[2][2].item_list[0], original_item)

    def test_restore_preserves_tile_consumable_memento(self):
        self.create_test_grid()
        self.game_state.spawn_loot(2, 2, "smallhealthpotion")
        manager = CommandManager()
        saved = self.game_state.create_memento(manager)
        original_item = saved.grid_memento.tiles[2][2].item_list[0]

        self.game_state.restore(saved, manager, GameStateManager())
        restored = self.game_state.create_memento(manager)

        self.assertEqual(restored.grid_memento.tiles[2][2].item_list[0], original_item)

    # Floor progression tests

    def test_new_game_creates_first_floor(self):
        self.game_state.create_new_game(6, 7)
        floor = self.game_state.get_current_floor()
        self.assertIsNotNone(floor)
        self.assertEqual(floor.get_info().floor_number, 1)
        self.assertEqual((floor.get_info().width, floor.get_info().height), (6, 7))
        self.assertIs(self.game_state._GameState__grid, floor.get_grid())
        self.assertTrue(self.game_state.game_state_is_active())

    def test_new_game_resets_previous_run(self):
        self.game_state.create_new_game(5, 5)
        old = self.game_state.get_entity_from_list(1)
        self.game_state.advance_turn()
        self.game_state.create_new_game(7, 6)
        self.assertEqual(self.game_state.get_game_state_info()[0], 1)
        self.assertEqual(self.game_state.get_current_floor_info().floor_number, 1)
        self.assertIsNot(self.game_state.get_entity_from_list(1), old)
        self.assert_player_at_entrance()

    def test_get_current_floor_without_run(self):
        self.assertIsNone(self.game_state.get_current_floor())
        self.assertIsNone(self.game_state.get_current_floor_info())

    def test_reset_map_clears_active_floor(self):
        self.game_state.create_new_game(5, 5)
        self.game_state.reset_map()
        self.assertIsNone(self.game_state.get_current_floor())
        self.assertIsNone(self.game_state.get_current_floor_info())
        self.assertFalse(self.game_state.game_state_is_active())

    def assert_player_at_entrance(self):
        info = self.game_state.get_current_floor_info()
        player = self.game_state.get_player_info()
        self.assertEqual(player.position, info.entrance)
        self.assertEqual(self.game_state.get_entity_id_from_tile(*info.entrance), 1)
        self.assertEqual(
            [
                e.id
                for e in self.game_state.get_all_entities_info()
                if e.e_type.lower() in ("warrior", "mage")
            ],
            [1],
        )

    def go_to_exit(self):
        self.game_state.move_entity(1, *self.game_state.get_current_floor_info().exit)

    def advance(self, *args):
        self.go_to_exit()
        return self.game_state.advance_floor(*args)

    def test_advance_floor_preserves_single_warrior(self):
        self.game_state.create_new_game(10, 10)
        player = self.game_state.get_entity_from_list(1)
        old = self.game_state.get_current_floor()
        enemies = [
            self.game_state.get_entity_from_list(e.id)
            for e in self.game_state.get_all_entities_info()
            if e.id != 1
        ]
        new = self.advance(6, 7)
        self.assertIsNot(old, new)
        self.assertEqual(new.get_info().floor_number, 2)
        self.assertIs(self.game_state.get_entity_from_list(1), player)
        for enemy in enemies:
            self.assertIsNone(self.game_state.get_entity_from_list(enemy.get_info().id))
        self.assert_player_at_entrance()

    def test_advance_floor_preserves_mage_and_inventory(self):
        self.game_state.create_new_game(10, 10, "mage")
        player = self.game_state.get_entity_from_list(1)
        item = self.game_state.create_item("ironsword")
        self.game_state.add_item_to_backpack(1, item)
        self.advance()
        self.assertIs(self.game_state.get_entity_from_list(1), player)
        self.assertIs(self.game_state.get_item_from_backpack(1, item.item_id), item)
        self.assert_player_at_entrance()

    def test_advance_floor_discards_old_loot(self):
        self.game_state.create_new_game(10, 10)
        item = self.game_state.create_item("ironsword")
        self.game_state.add_item_to_tile(
            *self.game_state.get_current_floor_info().entrance, item
        )
        self.advance()
        w, h = self.game_state.get_grid_dimensions()
        self.assertNotIn(
            item.item_id,
            [
                i.item_id
                for x in range(w)
                for y in range(h)
                for i in self.game_state.get_game_tile_info(x, y).item_list
            ],
        )

    def test_advance_floor_reuses_dimensions(self):
        self.game_state.create_new_game(6, 7)
        self.advance()
        self.assertEqual(self.game_state.get_grid_dimensions(), (6, 7))

    def test_advance_floor_multiple_times(self):
        self.game_state.create_new_game(10, 10)
        for n in range(2, 7):
            self.advance()
            self.assertEqual(self.game_state.get_current_floor_info().floor_number, n)
            self.assert_player_at_entrance()

    def test_advance_floor_without_active_floor(self):
        with self.assertRaises(ValueError):
            self.game_state.advance_floor()

    def test_advance_floor_without_player(self):
        self.game_state.create_new_game(5, 5)
        old = self.game_state.get_current_floor()
        self.game_state._GameState__entity_list = []
        with self.assertRaises(ValueError):
            self.game_state.advance_floor()
        self.assertIs(self.game_state.get_current_floor(), old)

    def test_advance_floor_requires_exit(self):
        self.game_state.create_new_game(5, 5)
        before = self.game_state.create_memento(CommandManager())
        with self.assertRaisesRegex(ValueError, "Player is not standing on the exit!"):
            self.game_state.advance_floor()
        self.assertEqual(self.game_state.create_memento(CommandManager()), before)

    def test_floor_memento_preserves_metadata_and_grid(self):
        self.game_state.create_new_game(5, 5)
        self.advance()
        snapshot = self.game_state.create_memento(CommandManager())
        self.assertEqual(snapshot.floor_memento.floor_number, 2)
        self.assertEqual(
            snapshot.floor_memento.entrance,
            self.game_state.get_current_floor_info().entrance,
        )
        self.assertEqual(snapshot.floor_memento.grid_memento, snapshot.grid_memento)

    def test_restore_floor_memento(self):
        self.game_state.create_new_game(5, 5)
        self.advance()
        manager = CommandManager()
        snapshot = self.game_state.create_memento(manager)
        self.advance()
        self.game_state.restore(snapshot, manager, GameStateManager())
        self.assertEqual(self.game_state.get_current_floor_info().floor_number, 2)
        self.assert_player_at_entrance()
        self.assertIs(
            self.game_state._GameState__grid,
            self.game_state.get_current_floor().get_grid(),
        )

    def test_standalone_grid_restore_remains_standalone(self):
        self.create_test_grid()
        self.create_spawned_entity()
        manager = CommandManager()
        snapshot = self.game_state.create_memento(manager)
        self.game_state.restore(snapshot, manager, GameStateManager())
        self.assertIsNone(self.game_state.get_current_floor())
        self.assertEqual(self.game_state.get_grid_dimensions(), (5, 5))

    def test_default_warrior_spawns_at_entrance(self):
        self.game_state.create_new_game(15, 15)
        self.assert_player_at_entrance()
        self.assertEqual(self.game_state.get_player_info().e_type.lower(), "warrior")

    def test_mage_spawns_at_entrance(self):
        self.game_state.create_new_game(15, 15, "mage")
        self.assert_player_at_entrance()
        self.assertEqual(self.game_state.get_player_info().e_type.lower(), "mage")

    def test_invalid_player_type_rejected(self):
        with self.assertRaises(ValueError):
            self.game_state.create_new_game(15, 15, "goblin")
        self.assertFalse(self.game_state.is_map_created())

    def test_advance_preserves_player(self):
        self.game_state.create_new_game(15, 15, "mage")
        original = self.game_state.get_entity_from_list(1)
        self.advance()
        self.assertIs(self.game_state.get_entity_from_list(1), original)
        self.assert_player_at_entrance()

    def test_new_run_resets_player_id(self):
        self.game_state.create_new_game(15, 15, "warrior")
        self.game_state.create_new_game(15, 15, "mage")
        self.assert_player_at_entrance()
        self.assertEqual(self.game_state.get_player_info().id, 1)

    def test_second_player_rejected_without_mutation(self):
        self.game_state.create_new_game(10, 10)
        before = self.game_state.create_memento(CommandManager())
        with self.assertRaisesRegex(ValueError, "Only one player entity is allowed!"):
            self.game_state.spawn_entity(
                *self.game_state.get_current_floor_info().exit, "mage"
            )
        self.assertEqual(self.game_state.create_memento(CommandManager()), before)

    def test_game_over_health_and_missing_player(self):
        self.assertFalse(self.game_state.is_game_over())
        self.game_state.create_new_game(10, 10)
        self.assertFalse(self.game_state.is_game_over())
        self.game_state.update_single_entity_stat(1, "Health", 0)
        self.assertTrue(self.game_state.is_game_over())
        self.assertEqual(self.game_state.get_available_movement_positions(1), [])
        self.game_state._GameState__entity_list = []
        self.assertTrue(self.game_state.is_game_over())

    def test_dead_player_cannot_advance_or_be_removed(self):
        self.game_state.create_new_game(10, 10)
        self.go_to_exit()
        player = self.game_state.get_entity_from_list(1)
        self.game_state.update_single_entity_stat(1, "Health", 0)
        player.handle_death()
        before = self.game_state.create_memento(CommandManager())
        with self.assertRaisesRegex(ValueError, "Player is dead!"):
            self.game_state.advance_floor()
        self.game_state.remove_defeated_entity(1)
        self.assertEqual(self.game_state.create_memento(CommandManager()), before)

    def test_turn_processing_order(self):
        self.create_test_grid()
        self.create_spawned_entity()
        calls = []
        with patch.object(
            self.game_state,
            "process_ai_for_all_entities",
            side_effect=lambda: calls.append("ai"),
        ), patch.object(
            self.game_state,
            "process_tick_for_all_entities",
            side_effect=lambda: calls.append("tick") or [2, 3],
        ), patch.object(
            self.game_state,
            "remove_defeated_entity",
            side_effect=lambda i: calls.append(i),
        ):
            self.game_state.process_turn()
        self.assertEqual(calls, ["ai", "tick", 2, 3])
        self.assertEqual(self.game_state.get_game_state_info()[0], 2)

    def test_game_over_turn_skips_ai_and_ticks(self):
        self.game_state.create_new_game(10, 10)
        self.game_state.update_single_entity_stat(1, "Health", 0)
        with patch.object(
            self.game_state, "process_ai_for_all_entities"
        ) as ai, patch.object(self.game_state, "process_tick_for_all_entities") as tick:
            self.game_state.process_turn()
        ai.assert_not_called()
        tick.assert_not_called()
        self.assertEqual(self.game_state.get_game_state_info()[0], 2)

    def test_same_name_items_preserve_identity(self):
        self.create_test_grid()
        self.create_spawned_entity()
        a = self.game_state.create_item("ironsword")
        b = self.game_state.create_item("ironsword")
        self.game_state.add_item_to_backpack(1, a)
        self.game_state.add_item_to_backpack(1, b)
        self.assertIs(self.game_state.remove_item_from_backpack(1, b.item_id), b)
        self.assertIs(self.game_state.get_item_from_backpack(1, a.item_id), a)
        self.assertIsNone(self.game_state.get_item_from_backpack(1, b.item_id))
        self.game_state.add_item_to_tile(1, 1, b)
        self.assertIs(self.game_state.remove_item_from_tile(1, 1, b.item_id), b)

    def test_rejected_consumable_operations_preserve_state(self):
        self.create_test_grid()
        self.create_spawned_entity()
        sword = self.game_state.create_item("ironsword")
        self.game_state.add_item_to_backpack(1, sword)
        before = self.game_state.create_memento(CommandManager())
        for item_id, message in [
            (sword.item_id, "Item is not a consumable!"),
            (999, "Item not found in backpack!"),
        ]:
            with self.subTest(item_id=item_id):
                with self.assertRaisesRegex(ValueError, message):
                    self.game_state.use_consumable(1, item_id)
                self.assertEqual(
                    self.game_state.create_memento(CommandManager()), before
                )

    def test_item_counter_restore_modes(self):
        self.create_test_grid()
        first = self.game_state.create_item("ironsword")
        manager = CommandManager()
        saved = self.game_state.create_memento(manager, include_command_history=False)
        self.assertIsNone(saved.command_manager_memento)
        second = self.game_state.create_item("ironsword")
        self.game_state.restore(
            saved, manager, GameStateManager(), restore_command_history=False
        )
        third = self.game_state.create_item("ironsword")
        self.assertGreater(third.item_id, second.item_id)
        self.game_state.restore(saved, manager, GameStateManager())
        self.assertEqual(
            self.game_state.create_item("ironsword").item_id, first.item_id + 1
        )

    def test_movement_positions_boundaries(self):
        self.assertEqual(self.game_state.get_available_movement_positions(1), [])
        self.create_test_grid()
        self.create_spawned_entity("warrior", 0, 0)
        self.game_state.set_game_grid_tile(1, 0, "wall")
        self.game_state.spawn_entity(0, 1, "goblin")
        self.game_state.update_single_entity_stat(1, "Speed", 2)
        positions = self.game_state.get_available_movement_positions(1)
        self.assertEqual(set(positions), {(0, 2), (1, 1)})
        self.assertEqual(len(positions), len(set(positions)))
        self.game_state.update_single_entity_stat(1, "Speed", 0)
        self.assertEqual(self.game_state.get_available_movement_positions(1), [])
        self.assertEqual(self.game_state.get_available_movement_positions(999), [])

    def test_enemy_loot_drop_and_removal(self):
        self.game_state.create_new_game(15, 15)
        enemy = next(e for e in self.game_state.get_all_entities_info() if e.id != 1)
        self.game_state.update_single_entity_stat(enemy.id, "Health", 0)
        self.game_state.get_entity_from_list(enemy.id).handle_death()
        population = self.game_state._GameState__dungeon_population_manager
        with patch.object(
            population, "roll_enemy_loot", return_value=("ironsword", "Rare")
        ) as roll:
            self.game_state.remove_defeated_entity(enemy.id)
        roll.assert_called_once_with(enemy.e_type.lower(), 1)
        self.assertIsNone(self.game_state.get_entity_from_list(enemy.id))
        tile = self.game_state.get_game_tile_info(*enemy.position)
        self.assertNotIn(enemy.id, tile.occupants)
        self.assertEqual(len(tile.item_list), 1)
        self.assertEqual(tile.item_list[0].name.lower(), "ironsword")
        self.assertEqual(tile.item_list[0].rarity, "Rare")


# Run the tests
if __name__ == "__main__":
    unittest.main()

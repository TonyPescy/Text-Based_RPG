"""
Author: Tony Pescatore
Major:  Computer Science
Creation Date: October 26, 2026
Due Date: Multiple Due Dates
Course: CPSC 520
Professor: Dr. Schwesinger
Assignment: Text Based RPG
Filename: test_command.py
Purpose: Tests the Command methods and classes.
"""

# Imports
import unittest
from unittest.mock import MagicMock, Mock, patch
from types import SimpleNamespace
from entities import Entity
from io import StringIO
from commands import (
    Command,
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
    ForceStateCommand,
    SimulateCommand,
)


class TestCommand(unittest.TestCase):

    def setUp(self):
        self.game_state = MagicMock()
        self.game_state.is_map_created.return_value = False

        self.command_manager = MagicMock()
        self.game_state_manager = MagicMock()

        # Shared fixtures for all command tests.
        self.game = self.game_state
        self.manager = self.command_manager
        self.state_manager = self.game_state_manager
        self.entity = MagicMock()
        self.entity.get_entity_state_name.return_value = "Defending"
        self.entity.create_state_manager_memento.return_value = (
            Entity.StateManagerMemento("Defending")
        )
        self.game_state.get_entity_from_list.return_value = self.entity

        self.command = InitCommand(
            self.game_state,
            25,
            25,
            self.command_manager,
            self.game_state_manager,
        )

    def test_command_is_abstract(self):
        with self.assertRaises(TypeError):
            Command()

    def test_move_command_initialization(self):
        test_game_state = MagicMock()
        test_game_state.get_entity_info_from_list.return_value = SimpleNamespace(
            position=(2, 3)
        )

        test_command = MoveCommand(test_game_state, 1, 5, 6)

        self.assertEqual(test_command.get_name(), "Move")

        test_game_state.get_entity_info_from_list.assert_called_once_with(1)

    def test_move_command_invalid_entity(self):
        test_game_state = MagicMock()
        test_game_state.get_entity_info_from_list.return_value = None

        with self.assertRaises(ValueError):
            MoveCommand(test_game_state, 999, 5, 6)

    def test_move_command_execute(self):
        test_game_state = MagicMock()
        test_game_state.get_entity_info_from_list.return_value = SimpleNamespace(
            position=(2, 3)
        )

        test_command = MoveCommand(test_game_state, "1", "5", "6")

        test_command.execute()

        test_game_state.move_entity.assert_called_once_with(1, 5, 6)

    def test_move_command_undo(self):
        test_game_state = MagicMock()
        test_game_state.get_entity_info_from_list.return_value = SimpleNamespace(
            position=(2, 3)
        )

        test_command = MoveCommand(test_game_state, 1, 5, 6)

        test_command.undo()

        test_game_state.move_entity.assert_called_once_with(1, 2, 3)

    # with the destination and then the original position
    def test_move_command_execute_and_undo(self):
        test_game_state = MagicMock()
        test_game_state.get_entity_info_from_list.return_value = SimpleNamespace(
            position=(2, 3)
        )

        test_command = MoveCommand(test_game_state, 1, 5, 6)

        test_command.execute()
        test_command.undo()

        self.assertEqual(
            test_game_state.move_entity.call_args_list,
            [unittest.mock.call(1, 5, 6), unittest.mock.call(1, 2, 3)],
        )

    def test_move_command_redo(self):
        test_game_state = MagicMock()
        test_game_state.get_entity_info_from_list.return_value = SimpleNamespace(
            position=(2, 3)
        )

        test_command = MoveCommand(test_game_state, 1, 5, 6)

        test_command.redo()

        test_game_state.move_entity.assert_called_once_with(1, 5, 6)

    def test_move_command_get_name(self):
        test_game_state = MagicMock()
        test_game_state.get_entity_info_from_list.return_value = SimpleNamespace(
            position=(2, 3)
        )

        test_command = MoveCommand(test_game_state, 1, 5, 6)

        self.assertEqual(test_command.get_name(), "Move")

    def test_spawn_command_initialization(self):
        test_game_state = MagicMock()

        test_command = SpawnCommand(test_game_state, "Warrior", 3, 4)

        self.assertEqual(test_command.get_name(), "Spawn")

    def test_spawn_command_execute(self):
        test_game_state = MagicMock()
        test_game_state.spawn_entity.return_value = 10

        test_command = SpawnCommand(test_game_state, "Warrior", 3, 4)

        test_command.execute()

        test_game_state.spawn_entity.assert_called_once_with(3, 4, "Warrior")

    def test_spawn_command_undo(self):
        test_game_state = MagicMock()
        test_game_state.spawn_entity.return_value = 10

        test_command = SpawnCommand(test_game_state, "Warrior", 3, 4)

        test_command.execute()
        test_command.undo()

        test_game_state.undo_spawn.assert_called_once_with(10)

    def test_spawn_command_undo_before_execute(self):
        test_game_state = MagicMock()

        test_command = SpawnCommand(test_game_state, "Warrior", 3, 4)

        with self.assertRaisesRegex(ValueError, "Entity has not been spawned!"):
            test_command.undo()

        test_game_state.undo_spawn.assert_not_called()

    def test_spawn_command_redo(self):
        test_game_state = MagicMock()
        test_game_state.spawn_entity.return_value = 10

        test_command = SpawnCommand(test_game_state, "Warrior", 3, 4)

        test_command.redo()

        test_game_state.spawn_entity.assert_called_once_with(3, 4, "Warrior")

    def test_spawn_command_get_name(self):
        test_game_state = MagicMock()

        test_command = SpawnCommand(test_game_state, "Warrior", 3, 4)

        self.assertEqual(test_command.get_name(), "Spawn")

    def test_spawn_loot_command_initialization(self):
        test_game_state = MagicMock()
        test_command = SpawnLootCommand(test_game_state, "IronSword", 3, 4)

        self.assertEqual(test_command.get_name(), "Spawn Loot")

    def test_spawn_loot_command_get_name(self):
        test_game_state = MagicMock()
        test_command = SpawnLootCommand(test_game_state, "IronSword", 3, 4)

        self.assertEqual(test_command.get_name(), "Spawn Loot")

    def test_attack_command_initialization(self):
        test_game_state = MagicMock()

        test_command = AttackCommand(test_game_state, "1", "2")

        self.assertEqual(test_command.get_name(), "Attack")
        self.assertIsNone(test_command.get_damage())

    def test_attack_command_execute(self):
        test_game_state = MagicMock()
        test_game_state.attack_entity.return_value = 15

        test_command = AttackCommand(test_game_state, "1", "2")
        test_command.execute()

        test_game_state.attack_entity.assert_called_once_with(1, 2)
        self.assertEqual(test_command.get_damage(), 15)

    def test_attack_command_undo_before_execute(self):
        test_game_state = MagicMock()
        test_command = AttackCommand(test_game_state, 1, 2)

        with self.assertRaisesRegex(ValueError, "Attack has not been executed!"):
            test_command.undo()

        test_game_state.restore_entity_health.assert_not_called()

    def test_attack_command_redo(self):
        test_game_state = MagicMock()
        test_game_state.attack_entity.return_value = 15

        test_command = AttackCommand(test_game_state, 1, 2)
        test_command.execute()

        test_game_state.attack_entity.reset_mock()
        test_command.redo()

        test_game_state.attack_entity.assert_called_once_with(1, 2)

    def test_attack_command_redo_before_execute(self):
        test_game_state = MagicMock()
        test_command = AttackCommand(test_game_state, 1, 2)

        with self.assertRaisesRegex(ValueError, "Attack has not been executed!"):
            test_command.redo()

        test_game_state.attack_entity.assert_not_called()

    def test_attack_command_get_name(self):
        test_game_state = MagicMock()
        test_command = AttackCommand(test_game_state, 1, 2)

        self.assertEqual(test_command.get_name(), "Attack")

    def test_attack_command_get_damage(self):
        test_game_state = MagicMock()
        test_game_state.attack_entity.return_value = 12

        test_command = AttackCommand(test_game_state, 1, 2)
        test_command.execute()

        self.assertEqual(test_command.get_damage(), 12)

    def test_attack_command_undo_before_execute(self):
        game_state = MagicMock()
        command = AttackCommand(game_state, 1, 2)

        with self.assertRaises(ValueError):
            command.undo()

        game_state.get_entity_from_list.assert_not_called()
        game_state.restore_entity_health.assert_not_called()

    def test_cast_spell_command_execute(self):
        test_game_state = MagicMock()
        caster = MagicMock()
        target = MagicMock()

        caster.get_info.return_value.mana = 100
        target.get_info.return_value.health = 70

        test_game_state.get_entity_from_list.side_effect = lambda entity_id: (
            caster if entity_id == 1 else target
        )
        test_game_state.cast_spell.return_value = "Dealt 15 damage to 2!"

        test_command = CastSpellCommand(test_game_state, "1", "2", "Fireball")
        test_command.execute()

        test_game_state.cast_spell.assert_called_once_with(1, 2, "Fireball")
        self.assertEqual(
            test_command.get_spell_result(),
            "Dealt 15 damage to 2!",
        )

    def test_cast_spell_command_undo(self):
        test_game_state = MagicMock()
        caster = MagicMock()
        target = MagicMock()

        caster.get_info.return_value.mana = 100
        target.get_info.return_value.health = 70
        target.get_info.return_value.temp_buffs = ()

        test_game_state.get_entity_from_list.side_effect = lambda entity_id: (
            caster if entity_id == 1 else target
        )
        test_game_state.cast_spell.return_value = "Dealt 15 damage to 2!"

        test_command = CastSpellCommand(test_game_state, 1, 2, "Fireball")
        test_command.execute()
        test_command.undo()

        test_game_state.undo_cast.assert_called_once_with(1, 2, 100, 70)

    def test_cast_spell_command_undo_before_execute(self):
        test_game_state = MagicMock()
        test_command = CastSpellCommand(test_game_state, 1, 2, "Fireball")

        with self.assertRaisesRegex(ValueError, "Spell has not been cast!"):
            test_command.undo()

        test_game_state.get_entity_from_list.assert_not_called()
        test_game_state.undo_cast.assert_not_called()

    def test_cast_spell_command_redo(self):
        test_game_state = MagicMock()
        caster = MagicMock()
        target = MagicMock()

        caster.get_info.return_value.mana = 100
        target.get_info.return_value.health = 70

        test_game_state.get_entity_from_list.side_effect = lambda entity_id: (
            caster if entity_id == 1 else target
        )
        test_game_state.cast_spell.return_value = "Dealt 15 damage to 2!"

        test_command = CastSpellCommand(test_game_state, 1, 2, "Fireball")
        test_command.execute()

        test_game_state.cast_spell.reset_mock()
        test_command.redo()

        test_game_state.cast_spell.assert_called_once_with(1, 2, "Fireball")

    def test_cast_spell_command_redo_before_execute(self):
        test_game_state = MagicMock()
        test_command = CastSpellCommand(test_game_state, 1, 2, "Fireball")

        with self.assertRaisesRegex(ValueError, "Spell has not been cast!"):
            test_command.redo()

        test_game_state.cast_spell.assert_not_called()

    def test_cast_spell_command_get_name(self):
        test_game_state = MagicMock()
        test_command = CastSpellCommand(test_game_state, 1, 2, "Fireball")

        self.assertEqual(test_command.get_name(), "Cast")

    def test_cast_spell_command_get_spell_result(self):
        test_game_state = MagicMock()
        caster = MagicMock()
        target = MagicMock()

        caster.get_info.return_value.mana = 100
        target.get_info.return_value.health = 70

        test_game_state.get_entity_from_list.side_effect = lambda entity_id: (
            caster if entity_id == 1 else target
        )
        test_game_state.cast_spell.return_value = "Dealt 15 damage to 2!"

        test_command = CastSpellCommand(test_game_state, 1, 2, "Fireball")
        test_command.execute()

        self.assertEqual(
            test_command.get_spell_result(),
            "Dealt 15 damage to 2!",
        )

    def test_cast_spell_command_execute_and_undo(self):
        test_game_state = MagicMock()
        caster = MagicMock()
        target = MagicMock()

        caster.get_info.return_value.mana = 80
        target.get_info.return_value.health = 50
        target.get_info.return_value.temp_buffs = ()

        test_game_state.get_entity_from_list.side_effect = lambda entity_id: (
            caster if entity_id == 1 else target
        )
        test_game_state.cast_spell.return_value = "Dealt 15 damage to 2!"

        test_command = CastSpellCommand(test_game_state, 1, 2, "Fireball")
        test_command.execute()
        test_command.undo()

        test_game_state.cast_spell.assert_called_once_with(1, 2, "Fireball")
        test_game_state.undo_cast.assert_called_once_with(1, 2, 80, 50)

    def test_cast_spell_command_undo_without_dead_status(self):
        test_game_state = MagicMock()
        caster = MagicMock()
        target = MagicMock()

        caster.get_info.return_value.mana = 100
        target_info = MagicMock()
        target_info.health = 50
        target_info.temp_buffs = ()
        target.get_info.return_value = target_info

        test_game_state.get_entity_from_list.side_effect = lambda entity_id: (
            caster if entity_id == 1 else target
        )
        test_game_state.cast_spell.return_value = "Dealt 15 damage to 2!"

        test_command = CastSpellCommand(test_game_state, 1, 2, "Fireball")
        test_command.execute()
        test_command.undo()

        target.remove_temp_buffs.assert_not_called()
        test_game_state.undo_cast.assert_called_once_with(1, 2, 100, 50)

    # Success
    def test_set_tile_command_execute(self):
        # Create mock game state
        game_state = MagicMock()

        # Create original tile info
        old_tile = MagicMock()
        old_tile.tile_type = "Floor"
        game_state.get_game_tile_info.return_value = old_tile

        # Set tile as unoccupied
        game_state.is_grid_tile_occupied.return_value = False

        # Create command
        command = SetTileCommand(game_state, 1, 2, "ShallowWater")

        # Execute command
        command.execute()

        # Check original tile was retrieved
        game_state.get_game_tile_info.assert_called_once_with(1, 2)

        # Check new tile was set
        game_state.set_game_grid_tile.assert_called_once_with(1, 2, "ShallowWater")

        # Check entity was not updated
        game_state.update_entity.assert_not_called()

    # Success
    def test_set_tile_command_execute_updates_occupied_tile(self):
        # Create mock game state
        game_state = MagicMock()

        # Create original tile info
        old_tile = MagicMock()
        old_tile.tile_type = "Floor"
        game_state.get_game_tile_info.return_value = old_tile

        # Set tile as occupied
        game_state.is_grid_tile_occupied.return_value = True
        game_state.get_entity_id_from_tile.return_value = 1

        # Create command
        command = SetTileCommand(game_state, 1, 2, "ShallowWater")

        # Execute command
        command.execute()

        # Check tile was set
        game_state.set_game_grid_tile.assert_called_once_with(1, 2, "ShallowWater")

        # Check entity was updated
        game_state.update_entity.assert_called_once_with(1)

    # Success
    def test_set_tile_command_undo(self):
        # Create mock game state
        game_state = MagicMock()

        # Create original tile info
        old_tile = MagicMock()
        old_tile.tile_type = "Floor"
        game_state.get_game_tile_info.return_value = old_tile

        # Set tile as unoccupied
        game_state.is_grid_tile_occupied.return_value = False

        # Create command
        command = SetTileCommand(game_state, 1, 2, "ShallowWater")

        # Execute command
        command.execute()

        # Reset mock call history
        game_state.set_game_grid_tile.reset_mock()

        # Undo command
        command.undo()

        # Check original tile was restored
        game_state.set_game_grid_tile.assert_called_once_with(1, 2, "Floor")

    # Failure
    def test_set_tile_command_undo_before_execute(self):
        # Create mock game state
        game_state = MagicMock()

        # Create command
        command = SetTileCommand(game_state, 1, 2, "ShallowWater")

        # Check undo raises an error
        with self.assertRaisesRegex(ValueError, "Tile has not been set!"):
            command.undo()

        # Check tile was not changed
        game_state.set_game_grid_tile.assert_not_called()

    # Success
    def test_set_tile_command_redo(self):
        # Create mock game state
        game_state = MagicMock()

        # Create original tile info
        old_tile = MagicMock()
        old_tile.tile_type = "Floor"
        game_state.get_game_tile_info.return_value = old_tile

        # Set tile as unoccupied
        game_state.is_grid_tile_occupied.return_value = False

        # Create command
        command = SetTileCommand(game_state, 1, 2, "ShallowWater")

        # Execute command
        command.execute()

        # Undo command
        command.undo()

        # Reset mock call history
        game_state.set_game_grid_tile.reset_mock()

        # Redo command
        command.redo()

        # Check tile was set again
        game_state.set_game_grid_tile.assert_called_once_with(1, 2, "ShallowWater")

    # Failure
    def test_set_tile_command_redo_before_undo(self):
        # Create mock game state
        game_state = MagicMock()

        # Create original tile info
        old_tile = MagicMock()
        old_tile.tile_type = "Floor"
        game_state.get_game_tile_info.return_value = old_tile

        # Set tile as unoccupied
        game_state.is_grid_tile_occupied.return_value = False

        # Create command
        command = SetTileCommand(game_state, 1, 2, "ShallowWater")

        # Execute command
        command.execute()

        # Check redo raises an error
        with self.assertRaisesRegex(ValueError, "Tile has already been set!"):
            command.redo()

    # Success
    def test_set_tile_command_get_name(self):
        # Create mock game state
        game_state = MagicMock()

        # Create command
        command = SetTileCommand(game_state, 1, 2, "ShallowWater")

        # Check command name
        self.assertEqual(command.get_name(), "Set")

    # Success
    def test_set_tile_command_converts_coordinates_to_integers(self):
        # Create mock game state
        game_state = MagicMock()

        # Create command with string coordinates
        command = SetTileCommand(game_state, "1", "2", "ShallowWater")

        # Create original tile info
        old_tile = MagicMock()
        old_tile.tile_type = "Floor"
        game_state.get_game_tile_info.return_value = old_tile

        # Set tile as unoccupied
        game_state.is_grid_tile_occupied.return_value = False

        # Execute command
        command.execute()

        # Check coordinates were converted to integers
        game_state.set_game_grid_tile.assert_called_once_with(1, 2, "ShallowWater")

    # Success

    # Failure

    # Failure

    # Success

    # Success

    # Failure

    # Success

    # Failure

    # Success

    # Success

    # Success

    # Success

    # Success

    # Failure
    def test_give_item_command_undo_before_execute(self):
        # Create mock game state
        game_state = MagicMock()

        # Create command
        command = GiveItemCommand(game_state, 1, "SmallHealthPotion")

        # Check undo raises an error
        with self.assertRaisesRegex(ValueError, "Item has not been given!"):
            command.undo()

        # Check item was not removed from backpack
        game_state.remove_item_from_backpack_based_on_info.assert_not_called()

    # Success

    # Failure

    # Success
    def test_give_item_command_get_name(self):
        # Create mock game state
        game_state = MagicMock()

        # Create command
        command = GiveItemCommand(game_state, 1, "SmallHealthPotion")

        # Check command name
        self.assertEqual(command.get_name(), "Give")

    # Success

    # Failure

    # Success

    # Success

    # Failure

    # Success

    # Failure

    # Success

    # Success

    # Success

    # Success

    # Failure

    # Success

    # Success

    # Failure

    # Success

    # Failure

    # Success

    # Success

    # Success

    # Success

    # Failure

    # Success

    # Failure

    # Success

    # Success

    # Success

    # Success

    # Success

    # Success

    # Failure
    def test_tick_command_undo_before_execute(self):
        # Create GameState
        test_game_state = MagicMock()

        # Create Tick Command
        test_command = TickCommand(
            test_game_state, self.command_manager, self.game_state_manager
        )

        with self.assertRaisesRegex(ValueError, "Tick has not been executed!"):
            test_command.undo()

        test_game_state.restore.assert_not_called()

    # Success

    # Failure
    def test_tick_command_redo_before_undo(self):
        # Create GameState
        test_game_state = MagicMock()

        # Create Memento
        test_game_state.create_memento.return_value = MagicMock()

        # Mock entity updates
        test_game_state.entities_exists.return_value = False

        # Create Tick Command
        test_command = TickCommand(
            test_game_state, self.command_manager, self.game_state_manager
        )

        # Execute Command
        test_command.execute()

        # Reset advance turn call history
        test_game_state.advance_turn.reset_mock()

        with self.assertRaisesRegex(ValueError, "Tick has already been executed!"):
            test_command.redo()

        test_game_state.advance_turn.assert_not_called()

    # Success
    def test_tick_command_get_name(self):
        # Create GameState
        test_game_state = MagicMock()

        # Create Tick Command
        test_command = TickCommand(
            test_game_state, self.command_manager, self.game_state_manager
        )

        self.assertEqual(test_command.get_name(), "Tick")

    # Execute Tests

    # Success
    def test_execute_creates_map_when_map_does_not_exist(self):
        # Execute command
        self.command.execute()

        self.game_state.create_grid.assert_called_once_with(25, 25)

        self.game_state.is_map_created.assert_called_once()

        self.game_state.reset_map.assert_not_called()

    # Success
    def test_execute_resets_existing_map_before_creating_new_map(self):
        # Mock map already exists
        self.game_state.is_map_created.return_value = True

        # Execute command
        self.command.execute()

        self.game_state.reset_map.assert_called_once()

        self.game_state.create_grid.assert_called_once_with(25, 25)

    # Success
    def test_execute_converts_dimensions_to_integers(self):
        # Create command with string dimensions
        command = InitCommand(
            self.game_state, "10", "15", self.command_manager, self.game_state_manager
        )

        # Execute command
        command.execute()

        self.game_state.create_grid.assert_called_once_with(10, 15)

    # Undo Tests

    # Success

    # Failure
    def test_undo_before_execute_raises_error(self):
        with self.assertRaisesRegex(ValueError, "Map has not been initialized!"):
            self.command.undo()

        self.game_state.restore.assert_not_called()

    # Success
    def test_undo_can_only_be_performed_once(self):
        # Execute command
        self.command.execute()

        # Undo command
        self.command.undo()

        # Attempt to undo again
        with self.assertRaisesRegex(ValueError, "Map has not been initialized!"):
            self.command.undo()

        self.game_state.restore.assert_called_once()

    # Redo Tests

    # Success
    def test_redo_after_undo_reinitializes_map(self):
        # Execute command
        self.command.execute()

        # Undo command
        self.command.undo()

        # Reset mock call history
        self.game_state.create_grid.reset_mock()

        # Redo command
        self.command.redo()

        self.game_state.create_grid.assert_called_once_with(25, 25)

    # Failure
    def test_redo_before_undo_raises_error(self):
        # Execute command
        self.command.execute()

        with self.assertRaisesRegex(ValueError, "Map has already been initialized!"):
            self.command.redo()

        self.game_state.create_grid.assert_called_once_with(25, 25)

    # Success
    def test_get_name_returns_init_map(self):
        # Get command name
        name = self.command.get_name()

        self.assertEqual(name, "Init Map")

    # Tests SaveCommand execute saves the current game state
    def test_save_command_execute(self):
        # Create mock GameState
        test_game_state = MagicMock()

        # Create mock GameStateManager
        test_game_state_manager = MagicMock()
        test_command_manager = MagicMock()

        # Create Save Command
        test_command = SaveCommand(
            test_game_state, test_game_state_manager, "test_save", test_command_manager
        )

        # Execute Command
        test_command.execute()

        test_game_state_manager.save_game.assert_called_once_with(
            test_game_state, "test_save", test_command_manager
        )

    # Tests SaveCommand get_name returns the command name
    def test_save_command_get_name(self):
        # Create mock GameState
        test_game_state = MagicMock()

        # Create mock GameStateManager
        test_game_state_manager = MagicMock()
        test_command_manager = MagicMock()

        # Create Save Command
        test_command = SaveCommand(
            test_game_state, test_game_state_manager, "test_save", test_command_manager
        )

        self.assertEqual(test_command.get_name(), "Save")

    # Tests LoadCommand execute loads the saved game state
    def test_load_command_execute(self):
        test_game_state = MagicMock()
        test_game_state_manager = MagicMock()
        test_command_manager = MagicMock()

        test_command = LoadCommand(
            test_game_state,
            test_game_state_manager,
            "test_save.json",
            test_command_manager,
        )

        test_command.execute()

        test_game_state.create_memento.assert_not_called()

        test_game_state_manager.load_game.assert_called_once_with(
            test_game_state, "test_save.json", test_command_manager
        )

    # Tests LoadCommand get_name returns the command name
    def test_load_command_get_name(self):
        # Create mock GameState
        test_game_state = MagicMock()

        # Create mock GameStateManager
        test_game_state_manager = MagicMock()
        test_command_manager = MagicMock()

        # Create Load Command
        test_command = LoadCommand(
            test_game_state,
            test_game_state_manager,
            "test_save.json",
            test_command_manager,
        )

        self.assertEqual(test_command.get_name(), "Load")

    def test_inspect_command_initialization(self):
        test_game_state = MagicMock()

        test_command = InspectCommand(test_game_state, "1")

        self.assertEqual(test_command.get_name(), "Inspect")

        test_game_state.get_entity_info_from_list.assert_not_called()

    def test_inspect_command_invalid_entity(self):
        test_game_state = MagicMock()
        test_game_state.get_entity_info_from_list.return_value = None

        test_command = InspectCommand(test_game_state, 999)

        with self.assertRaises(ValueError):
            test_command.execute()

        test_game_state.get_entity_info_from_list.assert_called_once_with(999)

    def test_inspect_command_undo(self):
        test_game_state = MagicMock()

        test_command = InspectCommand(test_game_state, 1)

        test_command.undo()

        test_game_state.assert_not_called()

    def test_inspect_command_get_name(self):
        test_game_state = MagicMock()
        test_game_state.get_entity_info_from_list.return_value = SimpleNamespace(
            id=1,
            e_type="warrior",
            position=(2, 3),
            health=120,
            max_health=120,
            attack=15,
            defence=10,
            speed=5,
            active_modifiers=(),
        )

        test_command = InspectCommand(test_game_state, 1)

        self.assertEqual(test_command.get_name(), "Inspect")

    def test_inspect_command_not_undoable(self):
        test_game_state = MagicMock()
        test_game_state.get_entity_info_from_list.return_value = SimpleNamespace(
            id=1,
            e_type="warrior",
            position=(2, 3),
            health=120,
            max_health=120,
            attack=15,
            defence=10,
            speed=5,
            active_modifiers=(),
        )

        test_command = InspectCommand(test_game_state, 1)

        self.assertFalse(test_command.is_undoable())

    def test_inventory_command_initialization(self):
        test_game_state = MagicMock()

        test_command = InventoryCommand(test_game_state, "1")

        self.assertEqual(test_command.get_name(), "Inventory")

        test_game_state.get_entity_info_from_list.assert_not_called()

    def test_inventory_command_invalid_entity(self):
        test_game_state = MagicMock()
        test_game_state.get_entity_info_from_list.return_value = None

        test_command = InventoryCommand(test_game_state, 999)

        with self.assertRaisesRegex(ValueError, "Player entity does not exist!"):
            test_command.execute()

        test_game_state.get_entity_info_from_list.assert_called_once_with(999)

    def test_inventory_command_empty_slots(self):
        test_game_state = MagicMock()
        test_game_state.get_entity_info_from_list.return_value = SimpleNamespace(
            health=120, inventory=(None, None, None), backpack=()
        )

        test_command = InventoryCommand(test_game_state, 1)

        with patch.object(Entity, "is_alive_from_info", return_value=True):
            with patch("sys.stdout", new_callable=StringIO) as mock_stdout:
                test_command.execute()

        output = mock_stdout.getvalue()

        self.assertIn("Weapon: None", output)
        self.assertIn("Armor: None", output)
        self.assertIn("Accessory: None", output)
        self.assertIn("Backpack Slots:", output)

        for index in range(Entity.BACKPACK_SIZE):
            self.assertIn(f"{index + 1}. Empty", output)

    def test_inventory_command_undo(self):
        test_game_state = MagicMock()

        test_command = InventoryCommand(test_game_state, 1)

        test_command.undo()

        test_game_state.assert_not_called()

    def test_inventory_command_execute_and_undo(self):
        test_game_state = MagicMock()
        test_game_state.get_entity_info_from_list.return_value = SimpleNamespace(
            health=120, inventory=(None, None, None), backpack=()
        )

        test_command = InventoryCommand(test_game_state, 1)

        with patch.object(Entity, "is_alive_from_info", return_value=True):
            with patch("sys.stdout", new_callable=StringIO):
                test_command.execute()
                test_command.undo()

        test_game_state.get_entity_info_from_list.assert_called_once_with(1)

    def test_inventory_command_get_name(self):
        test_game_state = MagicMock()

        test_command = InventoryCommand(test_game_state, 1)

        self.assertEqual(test_command.get_name(), "Inventory")

    def test_inventory_command_not_undoable(self):
        test_game_state = MagicMock()

        test_command = InventoryCommand(test_game_state, 1)

        self.assertFalse(test_command.is_undoable())

    def test_tile_command_initialization(self):
        test_game_state = MagicMock()

        test_command = TileCommand(test_game_state, "2", "3")

        self.assertEqual(test_command.get_name(), "Tile")

        test_game_state.is_map_created.assert_not_called()

    def test_tile_command_invalid_map(self):
        test_game_state = MagicMock()
        test_game_state.is_map_created.return_value = False

        test_command = TileCommand(test_game_state, 2, 3)

        with self.assertRaisesRegex(ValueError, "Map does not exist!"):
            test_command.execute()

        test_game_state.is_map_created.assert_called_once()

    def test_tile_command_invalid_coordinates(self):
        test_game_state = MagicMock()
        test_game_state.is_map_created.return_value = True

        test_command = TileCommand(test_game_state, "abc", "xyz")

        with patch("commands.command.are_valid_ints", return_value=False):
            with self.assertRaisesRegex(ValueError, "x and y are not valid integers!"):
                test_command.execute()

        test_game_state.is_valid_grid_position.assert_not_called()

    def test_tile_command_out_of_bounds(self):
        test_game_state = MagicMock()
        test_game_state.is_map_created.return_value = True
        test_game_state.is_valid_grid_position.return_value = False

        test_command = TileCommand(test_game_state, "99", "99")

        with patch("commands.command.are_valid_ints", return_value=True):
            with self.assertRaisesRegex(
                ValueError, "x and y exceed current grid bounds!"
            ):
                test_command.execute()

        test_game_state.is_valid_grid_position.assert_called_once_with("99", "99")

    def test_tile_command_missing_tile(self):
        test_game_state = MagicMock()
        test_game_state.is_map_created.return_value = True
        test_game_state.is_valid_grid_position.return_value = True
        test_game_state.get_game_tile_info.return_value = None

        test_command = TileCommand(test_game_state, "2", "3")

        with patch("commands.command.are_valid_ints", return_value=True):
            with self.assertRaisesRegex(ValueError, "No tile exists at this position!"):
                with patch("sys.stdout", new_callable=StringIO):
                    test_command.execute()

        test_game_state.get_game_tile_info.assert_called_once_with(2, 3)

    def test_tile_command_undo(self):
        test_game_state = MagicMock()

        test_command = TileCommand(test_game_state, 2, 3)

        test_command.undo()

        test_game_state.assert_not_called()

    def test_tile_command_get_name(self):
        test_game_state = MagicMock()

        test_command = TileCommand(test_game_state, 2, 3)

        self.assertEqual(test_command.get_name(), "Tile")

    def test_tile_command_not_undoable(self):
        test_game_state = MagicMock()

        test_command = TileCommand(test_game_state, 2, 3)

        self.assertFalse(test_command.is_undoable())

    def test_state_info_command_initialization(self):
        test_game_state = MagicMock()

        test_command = StateInfoCommand(test_game_state)

        self.assertEqual(test_command.get_name(), "State-Info")

        test_game_state.game_state_is_active.assert_not_called()

    def test_state_info_command_inactive_game_state(self):
        test_game_state = MagicMock()
        test_game_state.game_state_is_active.return_value = False

        test_command = StateInfoCommand(test_game_state)

        with self.assertRaisesRegex(ValueError, "Game State is not initialized!"):
            test_command.execute()

        test_game_state.game_state_is_active.assert_called_once()

        test_game_state.get_game_state_info.assert_not_called()

    def test_state_info_command_execute(self):
        test_game_state = MagicMock()
        test_game_state.game_state_is_active.return_value = True
        test_game_state.get_game_state_info.return_value = (5, 3, True)

        test_command = StateInfoCommand(test_game_state)

        with patch("sys.stdout", new_callable=StringIO) as mock_stdout:
            test_command.execute()

        output = mock_stdout.getvalue()

        self.assertIn("ok: turn 5, entities: 3, saved: true", output)

        test_game_state.game_state_is_active.assert_called_once()
        test_game_state.get_game_state_info.assert_called_once()

    def test_state_info_command_unsaved_game_state(self):
        test_game_state = MagicMock()
        test_game_state.game_state_is_active.return_value = True
        test_game_state.get_game_state_info.return_value = (2, 4, False)

        test_command = StateInfoCommand(test_game_state)

        with patch("sys.stdout", new_callable=StringIO) as mock_stdout:
            test_command.execute()

        output = mock_stdout.getvalue()

        self.assertIn("ok: turn 2, entities: 4, saved: false", output)

    def test_state_info_command_invalid_game_state_info(self):
        test_game_state = MagicMock()
        test_game_state.game_state_is_active.return_value = True
        test_game_state.get_game_state_info.side_effect = ValueError("Invalid state!")

        test_command = StateInfoCommand(test_game_state)

        with self.assertRaisesRegex(ValueError, "Invalid state!"):
            test_command.execute()

    def test_state_info_command_undo(self):
        test_game_state = MagicMock()

        test_command = StateInfoCommand(test_game_state)

        test_command.undo()

        test_game_state.assert_not_called()

    def test_state_info_command_execute_and_undo(self):
        test_game_state = MagicMock()
        test_game_state.game_state_is_active.return_value = True
        test_game_state.get_game_state_info.return_value = (5, 3, True)

        test_command = StateInfoCommand(test_game_state)

        with patch("sys.stdout", new_callable=StringIO):
            test_command.execute()
            test_command.undo()

        test_game_state.game_state_is_active.assert_called_once()
        test_game_state.get_game_state_info.assert_called_once()

    def test_state_info_command_redo(self):
        test_game_state = MagicMock()
        test_game_state.game_state_is_active.return_value = True
        test_game_state.get_game_state_info.return_value = (5, 3, True)

        test_command = StateInfoCommand(test_game_state)

        with patch("sys.stdout", new_callable=StringIO) as mock_stdout:
            test_command.redo()

        output = mock_stdout.getvalue()

        self.assertIn("ok: turn 5, entities: 3, saved: true", output)

        test_game_state.game_state_is_active.assert_called_once()
        test_game_state.get_game_state_info.assert_called_once()

    def test_state_info_command_get_name(self):
        test_game_state = MagicMock()

        test_command = StateInfoCommand(test_game_state)

        self.assertEqual(test_command.get_name(), "State-Info")

    def test_state_info_command_not_undoable(self):
        test_game_state = MagicMock()

        test_command = StateInfoCommand(test_game_state)

        self.assertFalse(test_command.is_undoable())

    def test_history_command_initialization(self):
        test_command_manager = MagicMock()

        test_command = HistoryCommand(test_command_manager)

        self.assertEqual(test_command.get_name(), "History")
        test_command_manager.get_history_info.assert_not_called()

    def test_history_command_execute(self):
        test_command_manager = MagicMock()
        test_command_manager.get_history_info.return_value = (3, 2)

        test_command = HistoryCommand(test_command_manager)

        with patch("sys.stdout", new_callable=StringIO) as mock_stdout:
            test_command.execute()

        output = mock_stdout.getvalue()

        self.assertEqual(output, "ok: undo_stack: 3, redo_stack: 2\n")
        test_command_manager.get_history_info.assert_called_once()

    def test_history_command_empty_history(self):
        test_command_manager = MagicMock()
        test_command_manager.get_history_info.return_value = (0, 0)

        test_command = HistoryCommand(test_command_manager)

        with patch("sys.stdout", new_callable=StringIO) as mock_stdout:
            test_command.execute()

        output = mock_stdout.getvalue()

        self.assertEqual(output, "ok: undo_stack: 0, redo_stack: 0\n")

    def test_history_command_undo(self):
        test_command_manager = MagicMock()
        test_command = HistoryCommand(test_command_manager)

        test_command.undo()

        test_command_manager.get_history_info.assert_not_called()

    def test_history_command_redo(self):
        test_command_manager = MagicMock()
        test_command_manager.get_history_info.return_value = (2, 1)

        test_command = HistoryCommand(test_command_manager)

        with patch("sys.stdout", new_callable=StringIO) as mock_stdout:
            test_command.redo()

        output = mock_stdout.getvalue()

        self.assertEqual(output, "ok: undo_stack: 2, redo_stack: 1\n")
        test_command_manager.get_history_info.assert_called_once()

    def test_history_command_get_name(self):
        test_command = HistoryCommand(MagicMock())

        self.assertEqual(test_command.get_name(), "History")

    def test_history_command_is_not_undoable(self):
        test_command = HistoryCommand(MagicMock())

        self.assertFalse(test_command.is_undoable())

    def test_undo_command_initialization(self):
        test_command_manager = MagicMock()

        test_command = UndoCommand(test_command_manager)

        self.assertEqual(test_command.get_name(), "Undo")
        test_command_manager.undo_last_command.assert_not_called()

    def test_undo_command_execute(self):
        test_command_manager = MagicMock()
        test_command = MagicMock()
        test_command.get_name.return_value = "Move"

        test_command_manager.undo_last_command.return_value = (True, test_command)

        undo_command = UndoCommand(test_command_manager)

        with patch("sys.stdout", new_callable=StringIO) as mock_stdout:
            undo_command.execute()

        output = mock_stdout.getvalue()

        self.assertEqual(output, "ok: undone Move!\n")
        test_command_manager.undo_last_command.assert_called_once()
        test_command.get_name.assert_called_once()

    def test_undo_command_empty_history(self):
        test_command_manager = MagicMock()
        test_command_manager.undo_last_command.return_value = (False, None)

        undo_command = UndoCommand(test_command_manager)

        with patch("sys.stdout", new_callable=StringIO) as mock_stdout:
            undo_command.execute()

        output = mock_stdout.getvalue()

        self.assertEqual(output, "error: undo_failed - No commands to undo!\n")
        test_command_manager.undo_last_command.assert_called_once()

    def test_undo_command_undo(self):
        test_command_manager = MagicMock()

        undo_command = UndoCommand(test_command_manager)

        undo_command.undo()

        test_command_manager.undo_last_command.assert_not_called()

    def test_undo_command_redo(self):
        test_command_manager = MagicMock()
        test_command = MagicMock()
        test_command.get_name.return_value = "Move"

        test_command_manager.undo_last_command.return_value = (True, test_command)

        undo_command = UndoCommand(test_command_manager)

        with patch("sys.stdout", new_callable=StringIO) as mock_stdout:
            undo_command.redo()

        output = mock_stdout.getvalue()

        self.assertEqual(output, "ok: undone Move!\n")
        test_command_manager.undo_last_command.assert_called_once()

    def test_undo_command_get_name(self):
        test_command_manager = MagicMock()

        undo_command = UndoCommand(test_command_manager)

        self.assertEqual(undo_command.get_name(), "Undo")

    def test_undo_command_not_undoable(self):
        test_command_manager = MagicMock()

        undo_command = UndoCommand(test_command_manager)

        self.assertFalse(undo_command.is_undoable())

    def test_redo_command_initialization(self):
        test_command_manager = MagicMock()

        test_command = RedoCommand(test_command_manager)

        self.assertEqual(test_command.get_name(), "Redo")
        test_command_manager.redo_last_command.assert_not_called()

    def test_redo_command_execute(self):
        test_command_manager = MagicMock()
        test_command = MagicMock()
        test_command.get_name.return_value = "Move"

        test_command_manager.redo_last_command.return_value = (True, test_command)

        redo_command = RedoCommand(test_command_manager)

        with patch("sys.stdout", new_callable=StringIO) as mock_stdout:
            redo_command.execute()

        output = mock_stdout.getvalue()

        self.assertEqual(output, "ok: redone Move!\n")
        test_command_manager.redo_last_command.assert_called_once()
        test_command.get_name.assert_called_once()

    def test_redo_command_empty_history(self):
        test_command_manager = MagicMock()
        test_command_manager.redo_last_command.return_value = (False, None)

        redo_command = RedoCommand(test_command_manager)

        with patch("sys.stdout", new_callable=StringIO) as mock_stdout:
            redo_command.execute()

        output = mock_stdout.getvalue()

        self.assertEqual(output, "error: redo_failed - No commands to redo!\n")
        test_command_manager.redo_last_command.assert_called_once()

    def test_redo_command_undo(self):
        test_command_manager = MagicMock()

        redo_command = RedoCommand(test_command_manager)

        redo_command.undo()

        test_command_manager.redo_last_command.assert_not_called()

    def test_redo_command_redo(self):
        test_command_manager = MagicMock()
        test_command = MagicMock()
        test_command.get_name.return_value = "Move"

        test_command_manager.redo_last_command.return_value = (True, test_command)

        redo_command = RedoCommand(test_command_manager)

        with patch("sys.stdout", new_callable=StringIO) as mock_stdout:
            redo_command.redo()

        output = mock_stdout.getvalue()

        self.assertEqual(output, "ok: redone Move!\n")
        test_command_manager.redo_last_command.assert_called_once()

    def test_redo_command_get_name(self):
        test_command_manager = MagicMock()

        redo_command = RedoCommand(test_command_manager)

        self.assertEqual(redo_command.get_name(), "Redo")

    def test_redo_command_not_undoable(self):
        test_command_manager = MagicMock()

        redo_command = RedoCommand(test_command_manager)

        self.assertFalse(redo_command.is_undoable())

    def test_move_command_memento(self):
        game_state = Mock()
        game_state.get_entity_info_from_list.return_value = SimpleNamespace(
            position=(1, 2)
        )

        command = MoveCommand(game_state, 1, 4, 5)

        memento = command.create_memento()

        new_command = MoveCommand.__new__(MoveCommand)
        new_command.restore(memento, game_state)

        restored = new_command.create_memento()

        self.assertEqual(memento.command_type, restored.command_type)
        self.assertEqual(memento.data, restored.data)
        self.assertEqual(restored.data["entity_id"], 1)
        self.assertEqual(restored.data["x"], 4)
        self.assertEqual(restored.data["y"], 5)
        self.assertEqual(restored.data["old_x"], 1)
        self.assertEqual(restored.data["old_y"], 2)

    # Params: None
    def test_spawn_command_memento(self):
        game_state = Mock()
        game_state.spawn_entity.return_value = 10

        command = SpawnCommand(game_state, "Warrior", 2, 3)
        command.execute()

        memento = command.create_memento()

        new_command = SpawnCommand.__new__(SpawnCommand)
        new_command.restore(memento, game_state)

        restored = new_command.create_memento()

        self.assertEqual(memento.data, restored.data)
        self.assertEqual(restored.data["entity_type"], "Warrior")
        self.assertEqual(restored.data["x"], 2)
        self.assertEqual(restored.data["y"], 3)
        self.assertEqual(restored.data["entity_id"], 10)

    # Params: None
    def test_spawn_loot_command_memento(self):
        game_state = Mock()

        command = SpawnLootCommand(game_state, "Potion", 3, 4)
        memento = command.create_memento()

        new_command = SpawnLootCommand.__new__(SpawnLootCommand)
        new_command.restore(memento, game_state)

        restored = new_command.create_memento()

        self.assertEqual(memento.data, restored.data)
        self.assertEqual(restored.data["item_name"], "Potion")
        self.assertEqual(restored.data["x"], 3)
        self.assertEqual(restored.data["y"], 4)

    # Params: None

    # Params: None

    # Params: None
    def test_set_tile_command_memento(self):
        game_state = Mock()

        command = SetTileCommand(game_state, 2, 3, "wall")

        command._SetTileCommand__old_tile = SimpleNamespace(tile_type="floor")
        command._SetTileCommand__executed = True

        memento = command.create_memento()

        new_command = SetTileCommand.__new__(SetTileCommand)
        new_command.restore(memento, game_state)

        restored = new_command.create_memento()

        self.assertEqual(memento.data, restored.data)
        self.assertEqual(restored.data["old_tile_type"], "floor")
        self.assertEqual(restored.data["tile_type"], "wall")
        self.assertTrue(restored.data["executed"])

    # Params: None

    # Params: None
    def test_give_item_command_memento(self):
        game_state = Mock()

        command = GiveItemCommand(game_state, 1, "Potion")
        command._GiveItemCommand__executed = True

        memento = command.create_memento()

        new_command = GiveItemCommand.__new__(GiveItemCommand)
        new_command.restore(memento, game_state)

        restored = new_command.create_memento()

        self.assertEqual(memento.data, restored.data)
        self.assertEqual(restored.data["entity_id"], 1)
        self.assertEqual(restored.data["item_name"], "Potion")
        self.assertTrue(restored.data["executed"])

    # Params: None

    # Params: None

    # Params: None

    # Params: None

    # Params: None

    # Params: None
    def test_save_command_memento(self):
        game_state = Mock()
        game_state_manager = Mock()
        command_manager = MagicMock()

        command = SaveCommand(
            game_state, game_state_manager, "save1.json", command_manager
        )
        command.execute()

        memento = command.create_memento()

        new_command = SaveCommand.__new__(SaveCommand)
        new_command.restore(
            memento, game_state, game_state_manager, self.game_state_manager
        )

        restored = new_command.create_memento()

        self.assertEqual(memento.data, restored.data)
        self.assertEqual(restored.data["filename"], "save1.json")
        self.assertTrue(restored.data["executed"])

    # Tests LoadCommand Memento round-trip
    def test_load_command_memento(self):
        game_state = Mock()
        game_state_manager = Mock()
        command_manager = MagicMock()

        command = LoadCommand(
            game_state, game_state_manager, "save1.json", command_manager
        )
        command.execute()

        memento = command.create_memento()

        new_command = LoadCommand.__new__(LoadCommand)
        new_command.restore(memento, game_state, game_state_manager, command_manager)

        restored = new_command.create_memento()

        self.assertEqual(memento.data, restored.data)
        self.assertEqual(restored.data["filename"], "save1.json")
        self.assertIsNone(restored.data["memento"])
        game_state.create_memento.assert_not_called()

    def test_state_command_execute(self):
        game_state = MagicMock()
        entity = MagicMock()

        entity.get_entity_state_name.return_value = "Defending"
        game_state.get_entity_from_list.return_value = entity

        command = StateCommand(game_state, 1)

        with patch("sys.stdout", new_callable=StringIO) as mock_stdout:
            command.execute()

        game_state.get_entity_from_list.assert_called_once_with(1)
        entity.get_entity_state_name.assert_called_once()
        self.assertEqual(
            mock_stdout.getvalue().strip(), "ok: entity 1 state: Defending!"
        )

    def test_state_command_all_states(self):
        for state_name in ("Defending", "Attacking", "Fleeing"):
            with self.subTest(state=state_name):
                game_state = MagicMock()
                entity = MagicMock()

                entity.get_entity_state_name.return_value = state_name
                game_state.get_entity_from_list.return_value = entity

                command = StateCommand(game_state, 2)

                with patch("sys.stdout", new_callable=StringIO) as output:
                    command.execute()

                self.assertEqual(
                    output.getvalue().strip(), f"ok: entity 2 state: {state_name}!"
                )

    def test_state_command_invalid_entity(self):
        game_state = MagicMock()
        game_state.get_entity_from_list.return_value = None

        command = StateCommand(game_state, 999)

        with self.assertRaisesRegex(ValueError, "Entity does not exist!"):
            command.execute()

    def test_state_command_no_behavioral_state(self):
        game_state = MagicMock()
        entity = MagicMock()

        entity.get_entity_state_name.return_value = None
        game_state.get_entity_from_list.return_value = entity

        command = StateCommand(game_state, 1)

        with self.assertRaisesRegex(
            ValueError, "Entity does not have a behavioral state"
        ):
            command.execute()

    def test_state_command_redo(self):
        game_state = MagicMock()
        entity = MagicMock()

        entity.get_entity_state_name.return_value = "Attacking"
        game_state.get_entity_from_list.return_value = entity

        command = StateCommand(game_state, 1)

        with patch("sys.stdout", new_callable=StringIO) as output:
            command.redo()

        self.assertEqual(output.getvalue().strip(), "ok: entity 1 state: Attacking!")

    def test_state_command_undo(self):
        game_state = MagicMock()

        command = StateCommand(game_state, 1)
        command.undo()

        game_state.assert_not_called()

    def test_state_command_get_name(self):
        command = StateCommand(MagicMock(), 1)

        self.assertEqual(command.get_name(), "State")

    def test_state_command_is_undoable(self):
        command = StateCommand(MagicMock(), 1)

        self.assertFalse(command.is_undoable())

    def test_state_command_string_entity_id(self):
        game_state = MagicMock()
        entity = MagicMock()

        entity.get_entity_state_name.return_value = "Defending"
        game_state.get_entity_from_list.return_value = entity

        command = StateCommand(game_state, "5")

        with patch("sys.stdout", new_callable=StringIO):
            command.execute()

        game_state.get_entity_from_list.assert_called_once_with(5)

    def test_force_state_command_invalid_entity(self):
        game_state = MagicMock()
        game_state.get_entity_from_list.return_value = None

        command = ForceStateCommand(game_state, 999, "Fleeing")

        with self.assertRaisesRegex(ValueError, "Entity does not exist!"):
            command.execute()

        game_state.mark_as_unsaved.assert_not_called()

    def test_force_state_command_no_behavioral_state(self):
        game_state = MagicMock()
        entity = MagicMock()

        entity.get_entity_state_name.return_value = None
        game_state.get_entity_from_list.return_value = entity

        command = ForceStateCommand(game_state, 1, "Attacking")

        with self.assertRaisesRegex(
            ValueError, "Entity does not have a behavioral state!"
        ):
            command.execute()

        entity.transition_entity_state.assert_not_called()
        game_state.mark_as_unsaved.assert_not_called()

    def test_force_state_command_undo_before_execute(self):
        game_state = MagicMock()
        command = ForceStateCommand(game_state, 1, "Attacking")

        with self.assertRaisesRegex(ValueError, "State has not been forced!"):
            command.undo()

        game_state.get_entity_from_list.assert_not_called()

    def test_force_state_command_undo_missing_entity(self):
        game_state = MagicMock()
        entity = MagicMock()

        entity.get_entity_state_name.return_value = "Defending"
        entity.create_state_manager_memento.return_value = Entity.StateManagerMemento(
            "Defending"
        )
        game_state.get_entity_from_list.return_value = entity

        command = ForceStateCommand(game_state, 1, "Attacking")

        with patch("sys.stdout", new_callable=StringIO):
            command.execute()

        game_state.get_entity_from_list.return_value = None

        with self.assertRaisesRegex(ValueError, "Entity does not exist!"):
            command.undo()

    def test_force_state_command_redo_before_undo(self):
        game_state = MagicMock()
        entity = MagicMock()

        entity.get_entity_state_name.return_value = "Defending"
        entity.create_state_manager_memento.return_value = Entity.StateManagerMemento(
            "Defending"
        )
        game_state.get_entity_from_list.return_value = entity

        command = ForceStateCommand(game_state, 1, "Attacking")

        with patch("sys.stdout", new_callable=StringIO):
            command.execute()

        with self.assertRaisesRegex(ValueError, "State has already been forced!"):
            command.redo()

    def test_force_state_command_get_name(self):
        command = ForceStateCommand(MagicMock(), 1, "Fleeing")

        self.assertEqual(command.get_name(), "Force State")

    def test_force_state_command_create_memento(self):
        game_state = MagicMock()
        entity = MagicMock()

        entity.get_entity_state_name.return_value = "Defending"
        entity.create_state_manager_memento.return_value = Entity.StateManagerMemento(
            "Defending"
        )
        game_state.get_entity_from_list.return_value = entity

        command = ForceStateCommand(game_state, 1, "Attacking")

        with patch("sys.stdout", new_callable=StringIO):
            command.execute()

        memento = command.create_memento()

        self.assertIsInstance(memento, Command.Memento)
        self.assertEqual(memento.command_type, "ForceStateCommand")
        self.assertEqual(memento.data["entity_id"], 1)
        self.assertEqual(memento.data["state_name"], "Attacking")
        self.assertEqual(memento.data["old_state"], "Defending")
        self.assertTrue(memento.data["executed"])

    def test_force_state_command_memento_before_execute(self):
        command = ForceStateCommand(MagicMock(), 1, "Fleeing")

        memento = command.create_memento()

        self.assertIsNone(memento.data["old_state"])
        self.assertFalse(memento.data["executed"])

    def test_force_state_command_restore(self):
        game_state = MagicMock()
        original = ForceStateCommand(game_state, 2, "Fleeing")

        memento = original.create_memento()
        restored = ForceStateCommand.__new__(ForceStateCommand)

        restored.restore(memento, game_state)

        self.assertEqual(restored.get_name(), "Force State")
        self.assertEqual(restored.create_memento().data, memento.data)

    def test_force_state_command_restore_invalid_memento(self):
        command = ForceStateCommand(MagicMock(), 1, "Attacking")

        with self.assertRaises(TypeError):
            command.restore("invalid", MagicMock())

    def test_force_state_command_restore_wrong_type(self):
        command = ForceStateCommand(MagicMock(), 1, "Attacking")

        memento = Command.Memento(command_type="SimulateCommand", data={})

        with self.assertRaisesRegex(
            ValueError, "Incorrect Force State Command memento!"
        ):
            command.restore(memento, MagicMock())

    def test_simulate_command_results(self):
        for result in ("Attack", "Move", "Defend", "Flee"):
            with self.subTest(result=result):
                game_state = MagicMock()
                entity = MagicMock()

                entity.get_entity_state_name.return_value = "Defending"
                entity.update_entity_state.return_value = result
                game_state.get_entity_from_list.return_value = entity

                command = SimulateCommand(game_state, 1, MagicMock(), MagicMock())

                with patch("sys.stdout", new_callable=StringIO) as output:
                    command.execute()

                self.assertEqual(
                    output.getvalue().strip(), f"ok: simulated for 1 command: {result}!"
                )

    def test_simulate_command_invalid_entity(self):
        game_state = MagicMock()
        game_state.get_entity_from_list.return_value = None

        command = SimulateCommand(game_state, 999, MagicMock(), MagicMock())

        with self.assertRaisesRegex(ValueError, "Entity does not exist!"):
            command.execute()

        game_state.create_memento.assert_not_called()

    def test_simulate_command_no_behavioral_state(self):
        game_state = MagicMock()
        entity = MagicMock()

        entity.get_entity_state_name.return_value = None
        game_state.get_entity_from_list.return_value = entity

        command = SimulateCommand(game_state, 1, MagicMock(), MagicMock())

        with self.assertRaisesRegex(
            ValueError, "Entity does not have a behavioral state!"
        ):
            command.execute()

        entity.update_entity_state.assert_not_called()
        game_state.create_memento.assert_not_called()

    def test_simulate_command_undo_before_execute(self):
        game_state = MagicMock()

        command = SimulateCommand(game_state, 1, MagicMock(), MagicMock())

        with self.assertRaisesRegex(ValueError, "Simulation has not been executed!"):
            command.undo()

        game_state.restore.assert_not_called()

    def test_simulate_command_redo(self):
        game_state = MagicMock()
        entity = MagicMock()

        entity.get_entity_state_name.return_value = "Defending"
        entity.update_entity_state.return_value = "Move"
        game_state.get_entity_from_list.return_value = entity

        command = SimulateCommand(game_state, 1, MagicMock(), MagicMock())

        with patch("sys.stdout", new_callable=StringIO):
            command.execute()

        command.undo()

        with patch("sys.stdout", new_callable=StringIO):
            command.redo()

        self.assertEqual(entity.update_entity_state.call_count, 2)

    def test_simulate_command_redo_before_undo(self):
        game_state = MagicMock()
        entity = MagicMock()

        entity.get_entity_state_name.return_value = "Defending"
        game_state.get_entity_from_list.return_value = entity

        command = SimulateCommand(game_state, 1, MagicMock(), MagicMock())

        with patch("sys.stdout", new_callable=StringIO):
            command.execute()

        with self.assertRaisesRegex(
            ValueError, "Simulation has already been executed!"
        ):
            command.redo()

    def test_simulate_command_get_name(self):
        command = SimulateCommand(MagicMock(), 1, MagicMock(), MagicMock())

        self.assertEqual(command.get_name(), "Simulate")

    def test_simulate_command_create_memento(self):
        game_state = MagicMock()
        entity = MagicMock()

        old_state = {"turn": 5}
        game_state.create_memento.return_value = old_state
        game_state.get_entity_from_list.return_value = entity
        entity.get_entity_state_name.return_value = "Attacking"
        entity.update_entity_state.return_value = "Attack"

        command = SimulateCommand(game_state, 1, MagicMock(), MagicMock())

        with patch("sys.stdout", new_callable=StringIO):
            command.execute()

        memento = command.create_memento()

        self.assertIsInstance(memento, Command.Memento)
        self.assertEqual(memento.command_type, "SimulateCommand")
        self.assertEqual(memento.data["entity_id"], 1)
        self.assertEqual(memento.data["old_state"], old_state)
        self.assertTrue(memento.data["executed"])

    def test_simulate_command_memento_before_execute(self):
        command = SimulateCommand(MagicMock(), 1, MagicMock(), MagicMock())

        memento = command.create_memento()

        self.assertIsNone(memento.data["old_state"])
        self.assertFalse(memento.data["executed"])

    def test_simulate_command_restore(self):
        game_state = MagicMock()
        command_manager = MagicMock()
        game_state_manager = MagicMock()

        original = SimulateCommand(game_state, 1, command_manager, game_state_manager)

        memento = original.create_memento()

        restored = SimulateCommand.__new__(SimulateCommand)
        restored.restore(memento, game_state, game_state_manager, command_manager)

        self.assertEqual(restored.get_name(), "Simulate")
        self.assertEqual(restored.create_memento().data, memento.data)

    def test_simulate_command_restore_invalid_memento(self):
        command = SimulateCommand(MagicMock(), 1, MagicMock(), MagicMock())

        with self.assertRaises(TypeError):
            command.restore("invalid", MagicMock())

    def test_simulate_command_restore_wrong_type(self):
        command = SimulateCommand(MagicMock(), 1, MagicMock(), MagicMock())

        memento = Command.Memento(command_type="ForceStateCommand", data={})

        with self.assertRaisesRegex(ValueError, "Incorrect Simulate Command memento!"):
            command.restore(memento, MagicMock())

    def test_simulate_command_string_entity_id(self):
        game_state = MagicMock()
        entity = MagicMock()

        entity.get_entity_state_name.return_value = "Defending"
        game_state.get_entity_from_list.return_value = entity

        command = SimulateCommand(game_state, "5", MagicMock(), MagicMock())

        with patch("sys.stdout", new_callable=StringIO):
            command.execute()

        game_state.get_entity_from_list.assert_called_once_with(5)

    def force(self, state="Raging"):
        return ForceStateCommand(self.game, 1, state)

    def simulate(self):
        return SimulateCommand(self.game, 1, self.manager, self.state_manager)

    def test_force_redo_preserves_first_state_snapshot(self):
        command = self.force()
        command.execute()
        command.undo()
        self.entity.create_state_manager_memento.return_value = SimpleNamespace(
            state_name="Attacking"
        )
        command.redo()
        self.assertEqual(self.entity.create_state_manager_memento.call_count, 1)
        self.assertEqual(command.create_memento().data["old_state"], "Defending")

    def test_force_transition_failure_does_not_mark_unsaved(self):
        self.entity.transition_entity_state.side_effect = ValueError("Blocked")
        with self.assertRaisesRegex(ValueError, "Blocked"):
            self.force().execute()
        self.game.mark_as_unsaved.assert_not_called()

    def test_simulate_redo_after_undo(self):
        snapshot = SimpleNamespace(turn_number=3)
        self.game.create_memento.return_value = snapshot
        command = self.simulate()
        command.execute()
        command.undo()
        command.redo()
        self.assertEqual(self.entity.update_entity_state.call_count, 2)
        self.assertTrue(command.create_memento().data["executed"])

    def test_simulate_undo_without_execution_rejected(self):
        with self.assertRaises(ValueError):
            self.simulate().undo()
        self.game.restore.assert_not_called()

    def test_simulate_redo_without_undo_rejected(self):
        command = self.simulate()
        command.execute()
        with self.assertRaises(ValueError):
            command.redo()
        self.assertEqual(self.entity.update_entity_state.call_count, 1)


import unittest
from unittest.mock import MagicMock, call
from commands.command import PlayerTurnCommand, Command


class TestPlayerTurnCommand(unittest.TestCase):
    def setUp(self):
        self.game = MagicMock()
        self.manager = MagicMock()
        self.storage = MagicMock()
        self.action = MagicMock()
        self.action.get_name.return_value = "Move"
        self.game.is_game_over.return_value = False
        self.game.create_memento.side_effect = ["before", "after"]

    def make_command(self, action=None):
        return PlayerTurnCommand(self.game, self.manager, self.storage, action)

    def assert_restored(self, snapshot):
        self.game.restore.assert_called_with(
            snapshot, self.manager, self.storage, restore_command_history=False
        )

    def test_wait(self):
        command = self.make_command()
        self.assertEqual(command.get_name(), "Wait")
        command.execute()
        self.game.process_turn.assert_called_once_with()
        self.assertEqual(
            self.game.create_memento.call_args_list,
            [call(self.manager, include_command_history=False)] * 2,
        )

    def test_action_order(self):
        trace = MagicMock()
        trace.attach_mock(self.game, "game")
        trace.attach_mock(self.action, "action")
        command = self.make_command(self.action)
        trace.reset_mock()
        command.execute()
        self.assertEqual(
            trace.mock_calls,
            [
                call.game.is_game_over(),
                call.game.create_memento(self.manager, include_command_history=False),
                call.action.execute(),
                call.game.process_turn(),
                call.game.create_memento(self.manager, include_command_history=False),
            ],
        )

    def test_undo_redo_no_reexecution(self):
        command = self.make_command(self.action)
        command.execute()
        for _ in range(3):
            command.undo()
            self.assert_restored("before")
            command.redo()
            self.assert_restored("after")
        self.action.execute.assert_called_once_with()
        self.game.process_turn.assert_called_once_with()

    def test_game_over(self):
        self.game.is_game_over.return_value = True
        with self.assertRaisesRegex(ValueError, "Game is over!"):
            self.make_command(self.action).execute()
        self.game.create_memento.assert_not_called()
        self.action.execute.assert_not_called()
        self.game.process_turn.assert_not_called()

    def test_failed_action_rollback(self):
        self.action.execute.side_effect = RuntimeError("action failed")
        command = self.make_command(self.action)
        with self.assertRaisesRegex(RuntimeError, "action failed"):
            command.execute()
        self.assert_restored("before")
        self.game.process_turn.assert_not_called()
        self.assertFalse(command.create_memento().data["executed"])

    def test_failed_turn_rollback(self):
        self.game.process_turn.side_effect = RuntimeError("turn failed")
        command = self.make_command(self.action)
        with self.assertRaisesRegex(RuntimeError, "turn failed"):
            command.execute()
        self.assert_restored("before")
        self.assertFalse(command.create_memento().data["executed"])

    def test_failed_final_snapshot_rollback(self):
        self.game.create_memento.side_effect = [
            "before",
            RuntimeError("snapshot failed"),
        ]
        command = self.make_command(self.action)
        with self.assertRaisesRegex(RuntimeError, "snapshot failed"):
            command.execute()
        self.assert_restored("before")
        self.assertFalse(command.create_memento().data["executed"])

    def test_invalid_lifecycle(self):
        command = self.make_command()
        for method in (command.undo, command.redo):
            with self.assertRaisesRegex(
                ValueError, "Player turn has not been executed!"
            ):
                method()
        command.execute()
        for method in (command.execute, command.redo):
            with self.assertRaisesRegex(
                ValueError, "Player turn has already been executed!"
            ):
                method()
        command.undo()
        with self.assertRaisesRegex(ValueError, "Player turn has not been executed!"):
            command.undo()

    def test_memento_round_trip(self):
        command = self.make_command(self.action)
        command.execute()
        restored = self.make_command()
        restored.restore(
            command.create_memento(), self.game, self.storage, self.manager
        )
        self.assertEqual(restored.get_name(), "Move")
        restored.undo()
        self.assert_restored("before")
        restored.redo()
        self.assert_restored("after")
        self.action.execute.assert_called_once_with()

    def test_invalid_memento(self):
        with self.assertRaisesRegex(ValueError, "Invalid PlayerTurnCommand memento!"):
            self.make_command().restore(Command.Memento("MoveCommand", {}), self.game)

    def test_serialized_snapshots(self):
        self.storage.data_to_memento.side_effect = ["before", "after"]
        command = self.make_command()
        command.restore(
            Command.Memento(
                "PlayerTurnCommand",
                {
                    "name": "Wait",
                    "executed": True,
                    "old_state": {"a": 1},
                    "new_state": {"a": 2},
                },
            ),
            self.game,
            self.storage,
            self.manager,
        )
        self.assertEqual(
            self.storage.data_to_memento.call_args_list,
            [call({"a": 1}), call({"a": 2})],
        )
        command.undo()
        self.assert_restored("before")
        command.redo()
        self.assert_restored("after")


from contextlib import redirect_stdout
from game.game_state import GameState
from game.game_state_manager import GameStateManager
from commands.command_manager import CommandManager, create_command_from_memento
from commands.command import MapCommand, DisplayUICommand


class TestCommandIntegration(unittest.TestCase):
    def setUp(self):
        self.game = GameState()
        self.game.create_grid(7, 7)
        self.game.spawn_entity(2, 2, "Mage")
        self.game.spawn_entity(3, 2, "Goblin")
        self.manager = CommandManager()
        self.storage = GameStateManager()
        self.addCleanup(self.output.stop)
        self.output.start()

    @property
    def output(self):
        if not hasattr(self, "_output"):
            self._output = patch("sys.stdout", new_callable=StringIO)
        return self._output

    def info(self, entity_id=1):
        return self.game.get_entity_info_from_list(entity_id)

    def item(self, name="IronSword", backpack=True):
        item = self.game.create_item(name, "Rare")
        if backpack:
            self.game.add_item_to_backpack(1, item)
        else:
            self.game.add_item_to_tile(2, 2, item)
        return item

    def tile_ids(self):
        return [i.item_id for i in self.game.get_game_tile_info(2, 2).item_list]

    def backpack_ids(self):
        return [i.item_id for i in self.info().backpack]

    def snapshot(self):
        return self.game.create_memento(self.manager, include_command_history=False)

    def restored(self, command):
        m = command.create_memento()
        other = create_command_from_memento(m, self.game, self.storage, self.manager)
        self.assertEqual(other.create_memento(), m)
        return other

    def test_pickup_drop_identity_and_roundtrip(self):
        a = self.item(backpack=False)
        b = self.item(backpack=False)
        pickup = PickupCommand(self.game, "1", str(b.item_id))
        pickup.execute()
        self.assertEqual(self.tile_ids(), [a.item_id])
        self.assertIs(self.game.get_item_from_backpack(1, b.item_id), b)
        pickup = self.restored(pickup)
        pickup.undo()
        self.assertCountEqual(self.tile_ids(), [a.item_id, b.item_id])
        pickup.redo()
        drop = DropItemCommand(self.game, "1", str(b.item_id))
        drop.execute()
        self.assertCountEqual(self.tile_ids(), [a.item_id, b.item_id])
        drop = self.restored(drop)
        drop.undo()
        self.assertIs(self.game.get_item_from_backpack(1, b.item_id), b)
        drop.redo()
        self.assertNotIn(b.item_id, self.backpack_ids())

    def test_missing_items_and_undo_before_execute(self):
        for cmd in (
            PickupCommand(self.game, 1, 999),
            DropItemCommand(self.game, 1, 999),
            SwapItemCommand(self.game, 1, "Weapon", 999),
            UseItemCommand(self.game, 1, 999, self.manager, self.storage),
        ):
            with self.subTest(command=cmd.get_name()):
                before = self.snapshot()
                with self.assertRaises(ValueError):
                    cmd.undo()
                with self.assertRaises(ValueError):
                    cmd.execute()
                self.assertEqual(self.snapshot(), before)

    def test_pickup_full_backpack(self):
        for _ in range(5):
            self.item()
        item = self.item(backpack=False)
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, "Backpack is full!"):
            PickupCommand(self.game, 1, item.item_id).execute()
        self.assertEqual(self.snapshot(), before)

    def test_pickup_transfer_failure(self):
        item = self.item(backpack=False)
        cmd = PickupCommand(self.game, 1, item.item_id)
        with patch.object(
            self.game, "add_item_to_backpack", side_effect=RuntimeError("transfer")
        ):
            with self.assertRaisesRegex(RuntimeError, "transfer"):
                cmd.execute()
        self.assertIn(item.item_id, self.tile_ids())
        self.assertNotIn(item.item_id, self.backpack_ids())
        self.assertFalse(cmd.create_memento().data["executed"])

    def test_drop_transfer_failure(self):
        item = self.item()
        cmd = DropItemCommand(self.game, 1, item.item_id)
        with patch.object(
            self.game, "add_item_to_tile", side_effect=RuntimeError("transfer")
        ):
            with self.assertRaisesRegex(RuntimeError, "transfer"):
                cmd.execute()
        self.assertIs(self.game.get_item_from_backpack(1, item.item_id), item)
        self.assertFalse(cmd.create_memento().data["executed"])

    def test_spawn_loot_and_give_preserve_rolls(self):
        for cmd, ids in (
            (SpawnLootCommand(self.game, "IronSword", 2, 2, "Rare"), self.tile_ids),
            (GiveItemCommand(self.game, "1", "IronSword", "Rare"), self.backpack_ids),
        ):
            with self.subTest(command=cmd.get_name()):
                cmd.execute()
                m = cmd.create_memento()
                item_id = m.data["item_id"]
                self.assertIn(item_id, ids())
                with self.assertRaises(ValueError):
                    cmd.execute()
                cmd = self.restored(cmd)
                cmd.undo()
                self.assertNotIn(item_id, ids())
                with self.assertRaises(ValueError):
                    cmd.undo()
                with patch.object(
                    self.game, "create_item", side_effect=AssertionError("reroll")
                ):
                    cmd.redo()
                self.assertIn(item_id, ids())
                self.assertEqual(cmd.create_memento(), m)

    def test_swap_roundtrip(self):
        a = self.item()
        b = self.item()
        first = SwapItemCommand(self.game, 1, "Weapon", a.item_id)
        first.execute()
        cmd = SwapItemCommand(self.game, "1", "Weapon", str(b.item_id))
        cmd.execute()
        self.assertEqual(self.info().inventory[0].item_id, b.item_id)
        self.assertIn(a.item_id, self.backpack_ids())
        cmd = self.restored(cmd)
        cmd.undo()
        self.assertEqual(self.info().inventory[0].item_id, a.item_id)
        self.assertIn(b.item_id, self.backpack_ids())
        cmd.redo()
        self.assertEqual(self.info().inventory[0].item_id, b.item_id)

    def test_swap_empty_slot_undo(self):
        item = self.item()
        cmd = SwapItemCommand(self.game, 1, "Weapon", item.item_id)
        cmd.execute()
        cmd.undo()
        self.assertEqual(self.info().inventory[0].item_id, 0)
        self.assertIn(item.item_id, self.backpack_ids())

    def test_swap_rejects_wrong_slot_and_consumable(self):
        for name, slot in [("IronSword", "Armor"), ("SmallHealthPotion", "Weapon")]:
            item = self.item(name)
            before = self.snapshot()
            with self.assertRaises(ValueError):
                SwapItemCommand(self.game, 1, slot, item.item_id).execute()
            self.assertEqual(self.snapshot(), before)

    def test_use_consumable_roundtrip(self):
        item = self.item("SmallHealthPotion")
        self.game.get_entity_from_list(1).update_single_stat("Health", 1)
        cmd = UseItemCommand(
            self.game, "1", str(item.item_id), self.manager, self.storage
        )
        cmd.execute()
        healed = self.info().health
        self.assertGreater(healed, 1)
        self.assertNotIn(item.item_id, self.backpack_ids())
        cmd = self.restored(cmd)
        cmd.undo()
        self.assertEqual(self.info().health, 1)
        self.assertIn(item.item_id, self.backpack_ids())
        cmd.redo()
        self.assertEqual(self.info().health, healed)

    def test_use_weapon_rejected(self):
        item = self.item()
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, "Item is not a consumable!"):
            UseItemCommand(
                self.game, 1, item.item_id, self.manager, self.storage
            ).execute()
        self.assertEqual(self.snapshot(), before)

    def test_attack_undo_lethal_and_nonlethal(self):
        for health in (1, self.info(2).max_health):
            target = self.game.get_entity_from_list(2)
            target.update_single_stat("Health", health)
            before = target.get_info()
            cmd = AttackCommand(self.game, 1, 2)
            cmd.execute()
            self.assertLess(self.info(2).health, health)
            cmd = self.restored(cmd)
            cmd.undo()
            self.assertEqual(self.info(2), before)
            cmd.redo()
            cmd.undo()
            self.assertEqual(self.info(2), before)

    def test_cast_undo_all_spells(self):
        for spell in ("Fireball", "Frostbolt", "Heal"):
            with self.subTest(spell=spell):
                target = self.game.get_entity_from_list(2)
                target.update_single_stat("Health", 10)
                before = self.info(2)
                mana = self.info().mana
                cmd = CastSpellCommand(self.game, 1, 2, spell)
                cmd.execute()
                self.assertLess(self.info().mana, mana)
                cmd = self.restored(cmd)
                cmd.undo()
                self.assertEqual(self.info(2), before)
                self.assertEqual(self.info().mana, mana)
                cmd.redo()
                cmd.undo()
                self.assertEqual(self.info(2), before)

    def test_tick_snapshot_redo(self):
        cmd = TickCommand(self.game, self.manager, self.storage)
        before = self.snapshot()
        cmd.execute()
        after = self.snapshot()
        self.assertNotEqual(before.turn_number, after.turn_number)
        cmd = self.restored(cmd)
        cmd.undo()
        self.assertEqual(self.snapshot().turn_number, before.turn_number)
        with patch.object(
            self.game, "process_turn", side_effect=AssertionError("rerun")
        ):
            cmd.redo()
        self.assertEqual(self.snapshot().entity_mementos, after.entity_mementos)
        self.assertEqual(self.snapshot().turn_number, after.turn_number)

    def test_init_snapshot(self):
        cmd = InitCommand(self.game, 5, 6, self.manager, self.storage)
        before = self.snapshot()
        cmd.execute()
        self.assertEqual(self.game.get_grid_dimensions(), (5, 6))
        cmd = self.restored(cmd)
        cmd.undo()
        self.assertEqual(self.snapshot().entity_mementos, before.entity_mementos)
        cmd.redo()
        self.assertEqual(self.game.get_grid_dimensions(), (5, 6))

    def test_force_state_polymorphic(self):
        self.game.spawn_entity(4, 4, "Ogre")
        for entity_id, state in [(2, "Attacking"), (3, "Raging")]:
            cmd = ForceStateCommand(self.game, entity_id, state)
            cmd.execute()
            self.assertEqual(
                self.game.get_entity_from_list(entity_id).get_entity_state_name(), state
            )
            cmd = self.restored(cmd)
            cmd.undo()
            self.assertEqual(
                self.game.get_entity_from_list(entity_id).get_entity_state_name(),
                "Defending",
            )
            cmd.redo()
            self.assertEqual(
                self.game.get_entity_from_list(entity_id).get_entity_state_name(), state
            )
        with self.assertRaises(ValueError):
            ForceStateCommand(self.game, 3, "Fleeing").execute()

    def test_simulate_roundtrip_and_failure(self):
        cmd = SimulateCommand(self.game, 2, self.manager, self.storage)
        before = self.snapshot()
        cmd.execute()
        cmd = self.restored(cmd)
        cmd.undo()
        self.assertEqual(self.snapshot().entity_mementos, before.entity_mementos)
        cmd.redo()
        cmd.undo()
        enemy = self.game.get_entity_from_list(2)
        with patch.object(enemy, "update_entity_state", side_effect=RuntimeError("AI")):
            with self.assertRaisesRegex(RuntimeError, "AI"):
                cmd.execute()
        self.assertEqual(self.snapshot().entity_mementos, before.entity_mementos)

    def test_save_load_nonundoable(self):
        for cls, method in [(SaveCommand, "save_game"), (LoadCommand, "load_game")]:
            storage = MagicMock()
            cmd = cls(self.game, storage, "test", self.manager)
            self.assertFalse(cmd.is_undoable())
            cmd.undo()
            cmd.redo()
            getattr(storage, method).assert_not_called()
            cmd.execute()
            cmd.undo()
            cmd.redo()
            getattr(storage, method).assert_called_once_with(
                self.game, "test", self.manager
            )
            storage.delete_save.assert_not_called()

    def test_save_load_failure(self):
        for cls, method in [(SaveCommand, "save_game"), (LoadCommand, "load_game")]:
            storage = MagicMock()
            getattr(storage, method).side_effect = OSError("disk")
            cmd = cls(self.game, storage, "test", self.manager)
            with self.assertRaisesRegex(OSError, "disk"):
                cmd.execute()
            self.assertFalse(cmd.create_memento().data["executed"])

    def test_inspect_inventory_tile_output(self):
        item = self.item()
        self.item(backpack=False)
        for cmd, expected in [
            (InspectCommand(self.game, 1), "Mana:"),
            (InventoryCommand(self.game, 1), f"[{item.item_id}] Rare"),
            (TileCommand(self.game, 2, 2), "Items:"),
        ]:
            with self.subTest(command=cmd.get_name()):
                before = self.snapshot()
                with patch("sys.stdout", new_callable=StringIO) as out:
                    cmd.execute()
                    cmd.undo()
                    cmd.redo()
                self.assertEqual(out.getvalue().count(expected), 2)
                self.assertFalse(cmd.is_undoable())
                self.assertEqual(self.snapshot(), before)

    def test_map_and_ui_delegation(self):
        for cls, renderer, method, name in [
            (MapCommand, "DungeonMapRenderer", "render_map", "Map"),
            (DisplayUICommand, "DungeonUI", "render_ui", "Display UI"),
        ]:
            with patch("commands.command." + renderer) as factory:
                render = getattr(factory.return_value, method)
                render.return_value = "rendered"
                cmd = cls(self.game)
                self.assertEqual(cmd.get_name(), name)
                self.assertFalse(cmd.is_undoable())
                with patch("sys.stdout", new_callable=StringIO) as out:
                    cmd.execute()
                    cmd.undo()
                    cmd.redo()
                self.assertEqual(out.getvalue(), "rendered\nrendered\n")
                self.assertEqual(render.call_args_list, [call(self.game)] * 2)

    def test_real_player_turn_rollback(self):
        before = self.snapshot()
        action = MagicMock()

        def fail():
            self.game.move_entity(1, 1, 2)
            raise RuntimeError("action")

        action.execute.side_effect = fail
        cmd = PlayerTurnCommand(self.game, self.manager, self.storage, action)
        with self.assertRaisesRegex(RuntimeError, "action"):
            cmd.execute()
        self.assertEqual(self.snapshot().entity_mementos, before.entity_mementos)
        self.assertEqual(self.snapshot().grid_memento, before.grid_memento)
        self.assertEqual(self.snapshot().turn_number, before.turn_number)


if __name__ == "__main__":
    unittest.main()

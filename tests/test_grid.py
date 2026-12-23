"""
Author: Tony Pescatore
Major:  Computer Science
Creation Date: September 21, 2026
Due Date: Multiple Due Dates
Course: CPSC 520
Professor: Dr. Schwesinger
Assignment: Text Based RPG
Filename: test_grid.py
Purpose: Utilizes unittest to test all of the classes and methods in grid.py file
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

# imports
import unittest
from dataclasses import replace
from collections import deque
from random import Random
from unittest.mock import patch
from grids import Grid, Tile
from equipment import equipment


class TestGrid(unittest.TestCase):

    def setUp(self):
        self.next_item_id = 1

    def create_item(self, name, **kwargs):
        item = equipment.create_equipment(name, self.next_item_id, **kwargs)
        self.next_item_id += 1
        return item

    # Create Test Grid
    # Params: width/height - int - grid dimensions
    # Returns: Grid
    def create_test_grid(self, width=25, height=25):
        return Grid(width, height)

    # Reset Tile Item List
    # Params:   test_grid - Grid - current grid
    #           x/y - ints - grid position
    # Returns: None
    def reset_tile_item_list(self, test_grid, x=0, y=0):
        test_grid.clear_tile_item_list(x, y)

    # Add Test Item
    # Params:   test_grid - Grid - current grid
    #           x/y - ints - grid position
    #           item_name - string - item name
    # Returns: None
    def add_test_item(self, test_grid, x, y, item_name):
        test_grid.add_item_to_tile_item_list(x, y, self.create_item(item_name))

    # Get Test Tile Item
    # Gets item name from tile
    # Params:   test_grid - Grid - current grid
    #           x/y - ints - grid position
    #           item_index - int - item index
    # Returns: Item name present at position on grid
    def get_test_tile_item(self, test_grid, x=0, y=0, item_index=0):
        tile_info = test_grid.get_tile_info(x, y)
        return tile_info.item_list[item_index].name

    # Assert Tile Defaults
    # Asserts common tile default stats
    # Params:   tile - Tile - current tile
    #           tile_type - string - current tiles type
    #           passable - bool - true if passable, false otherwise
    #           modifiers - dict - modifiers on tile
    # Returns: None
    def assert_tile_defaults(self, tile, tile_type, passable, modifiers):
        tile_info = tile.get_info()

        self.assertEqual(tile_info.tile_type, tile_type)
        self.assertEqual(tile_info.passable, passable)
        self.assertEqual(tile_info.occupants, ())
        self.assertDictEqual(dict(tile_info.modifiers), modifiers)
        self.assertEqual(tile_info.item_list, ())

    # test grid proper grid init
    def test_correct_grid_init_at_lower_bound(self):
        # Create grid
        test_grid = self.create_test_grid(5, 5)
        grid_info = test_grid.get_info()

        self.assertEqual(grid_info.width, 5)
        self.assertEqual(grid_info.height, 5)
        self.assertEqual(grid_info.grid[0][0].get_info().tile_type, "Floor")

    # test grid with too small init
    def test_grid_init_below_lower_bounds(self):
        # Create grid
        test_grid = Grid(1, 1)
        grid_info = test_grid.get_info()

        self.assertEqual(grid_info.width, 1)
        self.assertEqual(grid_info.height, 1)
        self.assertEqual(grid_info.grid, [])

    # test grid with too large init
    def test_grid_init_above_bounds(self):
        # Create grid
        test_grid = Grid(51, 51)
        grid_info = test_grid.get_info()

        self.assertEqual(grid_info.width, 51)
        self.assertEqual(grid_info.height, 51)
        self.assertEqual(grid_info.grid, [])

    # test grid proper grid init
    def test_correct_grid_init_at_higher_bound(self):
        # Create grid
        test_grid = Grid(50, 50)
        grid_info = test_grid.get_info()

        self.assertEqual(grid_info.width, 50)
        self.assertEqual(grid_info.height, 50)
        self.assertEqual(grid_info.grid[0][0].get_info().tile_type, "Floor")

    # test is_occupied success
    def test_is_occupied_success_with_occupant(self):
        # create grid
        test_grid = self.create_test_grid()
        # Add occupant
        test_grid.occupy(0, 0, 1)

        self.assertEqual(test_grid.is_occupied(0, 0), True)

    # test is_occupied x/y int fail
    def test_is_occupied_not_ints_provided(self):
        # create grid
        test_grid = self.create_test_grid()
        # Add occupant
        test_grid.occupy(0, 0, 1)

        self.assertEqual(test_grid.is_occupied(0, "sev"), None)

    # test is_occupied success without occupants
    def test_is_occupied_success_without_occupant(self):
        # create grid
        test_grid = self.create_test_grid()

        self.assertEqual(test_grid.is_occupied(0, 0), False)

    # test occupy success
    def test_occupy_success(self):
        # create grid
        test_grid = self.create_test_grid()
        # add occupant
        test_grid.occupy(0, 0, 0)

        self.assertEqual(test_grid.get_tile_info(0, 0).occupants, (0,))

    # test clear occupant (only 1) from grid position
    def test_clear_occupant_success(self):
        # create grid
        test_grid = self.create_test_grid()
        # add occupant
        test_grid.occupy(0, 0, 0)
        # Clear occupant
        test_grid.clear_occupant(0, 0, 0)

        self.assertEqual(test_grid.get_tile_info(0, 0).occupants, ())

    # test clear occupant (3) from grid position
    def test_clear_occupant_success_with_occupants(self):
        # create grid
        test_grid = self.create_test_grid()
        # add occupants
        test_grid.occupy(0, 0, 0)
        test_grid.occupy(0, 0, 1)
        test_grid.occupy(0, 0, 2)
        # Clear occupant
        test_grid.clear_occupant(0, 0, 1)

        self.assertEqual(test_grid.get_tile_info(0, 0).occupants, (0, 2))

    # test clear occupant (3) from grid position
    def test_clear_occupant_without_occupants(self):
        # create grid
        test_grid = self.create_test_grid()
        # Clear occupant
        test_grid.clear_occupant(0, 0, 1)

        self.assertEqual(test_grid.get_tile_info(0, 0).occupants, ())

    # test if tile on grid is passable - true due to floor at 0, 0
    def test_is_passable_true(self):
        # create grid
        test_grid = self.create_test_grid()

        self.assertEqual(test_grid.is_passable(0, 0), True)

    # test if tile on grid is passable - false due to wall at 0, 0
    def test_is_passable_false(self):
        # create grid
        test_grid = self.create_test_grid()
        # Set tile to wall
        test_grid.set_tile(0, 0, "wall")

        self.assertEqual(test_grid.is_passable(0, 0), False)

    # test to get stats of grid position
    def test_get_stats(self):
        # create grid
        test_grid = self.create_test_grid()
        # Add occupants
        test_grid.occupy(0, 0, 0)
        test_grid.occupy(0, 0, 1)
        test_grid.occupy(0, 0, 2)
        test_grid.occupy(0, 0, 3)
        test_grid.occupy(0, 0, 5)
        test_grid.occupy(0, 0, 4)
        test_grid.occupy(0, 0, 7)
        # Clear occupant
        test_grid.clear_occupant(0, 0, 1)
        # Get tile information
        tile_info = test_grid.get_tile_info(0, 0)

        self.assertEqual(tile_info.tile_type, "Floor")
        self.assertEqual(tile_info.passable, True)
        self.assertEqual(tile_info.occupants, (0, 2, 3, 5, 4, 7))

    # test to see if ints provided are within bounds - ints are within bounds
    def test_are_ints_within_bounds_true(self):
        self.assertEqual(Grid.within_bounds(25, 25), True)

    # test to see if ints provided are within bounds - ints are lower
    def test_are_ints_within_bounds_false_lower(self):
        self.assertEqual(Grid.within_bounds(4, 4), False)

    # test to see if ints provided are within bounds - ints are higher
    def test_are_ints_within_bounds_false_higher(self):
        self.assertEqual(Grid.within_bounds(51, 51), False)

    # test to see if ints provided are within bounds - ints are on lower boundary
    def test_are_ints_within_bounds_true_lower_boundary(self):
        self.assertEqual(Grid.within_bounds(5, 5), True)

    # test to see if ints provided are within bounds - ints are on higher boundary
    def test_are_ints_within_bounds_true_higher_boundary(self):
        self.assertEqual(Grid.within_bounds(50, 50), True)

    # test to see if ints provided are within grid bounds - ints are higher
    def test_valid_grid_position_false_higher(self):
        temp_grid = self.create_test_grid()

        self.assertEqual(
            Grid.is_valid_grid_position(temp_grid.get_info(), 25, 25),
            False,
        )

    # test to see if ints provided are within grid bounds - ints are on lower boundary
    def test_valid_grid_posiiton_true_lower_boundary(self):
        temp_grid = self.create_test_grid()

        self.assertEqual(
            Grid.is_valid_grid_position(temp_grid.get_info(), 0, 0),
            True,
        )

    # test to see if ints provided are within bounds - ints are on higher boundary
    def test_valid_grid_positions_true_higher_boundary(self):
        temp_grid = self.create_test_grid()

        self.assertEqual(
            Grid.is_valid_grid_position(temp_grid.get_info(), 24, 24),
            True,
        )

    # test to see if ints provided are within grid bounds - ints are lower
    def test_valid_grid_positions_false_lower(self):
        temp_grid = self.create_test_grid()

        self.assertEqual(
            Grid.is_valid_grid_position(temp_grid.get_info(), -1, -1),
            False,
        )

    # test to see if ints provided are within grid bounds - ints are valid
    def test_valid_grid_positions_true(self):
        temp_grid = self.create_test_grid()

        self.assertEqual(
            Grid.is_valid_grid_position(temp_grid.get_info(), 15, 15),
            True,
        )

    # Test set_tile success
    def test_set_tile_success(self):
        # create grid with entities and set tile
        temp_grid = self.create_test_grid()
        temp_grid.occupy(0, 0, 1)
        temp_grid.occupy(0, 0, 2)
        temp_grid.occupy(0, 0, 0)
        temp_grid.set_tile(0, 0, "shallowwater")
        tile_info = temp_grid.get_tile_info(0, 0)

        self.assertEqual(tile_info.tile_type, "ShallowWater")
        self.assertEqual(tile_info.passable, True)
        self.assertEqual(tile_info.occupants, (1, 2, 0))

    # test spawn entity
    def test_spawn_entity_success(self):
        # create grid
        temp_grid = self.create_test_grid()
        # Spawn entity directly on the grid
        # GameState is responsible for storing entities in its entity list
        temp_entity = temp_grid.spawn_entity(0, 0, "warrior", 1)
        # Get entity information
        entity_info = temp_entity.get_info()

        # check values
        self.assertEqual(entity_info.position, (0, 0))
        self.assertEqual(entity_info.id, 1)
        self.assertEqual(temp_grid.get_tile_info(0, 0).occupants, (1,))

    # Tests for Tile initialization
    def test_tile_init(self):
        tile = Tile(
            "floor",
            True,
            [],
            {"Speed": "-2"},
        )
        tile_info = tile.get_info()

        self.assertEqual(tile_info.tile_type, "floor")
        self.assertEqual(tile_info.passable, True)
        self.assertEqual(tile_info.occupants, ())
        self.assertDictEqual(dict(tile_info.modifiers), {"Speed": "-2"})

    # Tests for Tile initialization with no modifiers
    def test_tile_init_no_modifiers(self):
        tile = Tile(
            "floor",
            True,
            [],
        )
        tile_info = tile.get_info()

        self.assertEqual(tile_info.tile_type, "floor")
        self.assertEqual(tile_info.passable, True)
        self.assertEqual(tile_info.occupants, ())
        self.assertDictEqual(dict(tile_info.modifiers), {})

    # Tests for is_valid_tile with valid floor tile
    def test_is_valid_tile_floor(self):
        self.assertEqual(Tile.is_valid_tile("floor"), True)

    # Tests for is_valid_tile with valid wall tile
    def test_is_valid_tile_wall(self):
        self.assertEqual(Tile.is_valid_tile("wall"), True)

    # Tests for is_valid_tile with valid shallow water tile
    def test_is_valid_tile_shallow_water(self):
        self.assertEqual(Tile.is_valid_tile("shallowwater"), True)

    # Tests for create_tile with floor
    def test_create_tile_floor(self):
        tile = Tile.create_tile("floor")

        self.assert_tile_defaults(tile, "Floor", True, {})

    # Tests for create_tile with wall
    def test_create_tile_wall(self):
        tile = Tile.create_tile("wall")

        self.assert_tile_defaults(tile, "Wall", False, {})

    # Tests for create_tile with shallow water
    def test_create_tile_shallow_water(self):
        tile = Tile.create_tile("shallowwater")

        self.assert_tile_defaults(
            tile,
            "ShallowWater",
            True,
            {"Speed": "-2"},
        )

    # Tests for create_tile with forest
    def test_create_tile_forest(self):
        tile = Tile.create_tile("forest")

        self.assert_tile_defaults(
            tile,
            "Forest",
            True,
            {"Defence": "+5", "Speed": "-2"},
        )

    # Tests for create_tile with invalid tile type
    def test_create_tile_invalid(self):
        tile = Tile.create_tile("invalid")
        self.assertEqual(tile, None)

    # Test adding an item to a tile item list
    def test_add_item_to_tile_item_list(self):
        temp_grid = self.create_test_grid(5, 5)
        # reset
        self.reset_tile_item_list(temp_grid, 0, 0)
        # Add item
        temp_grid.add_item_to_tile_item_list(0, 0, self.create_item("ironsword"))

        # Check item was added
        self.assertEqual(
            tuple(item.name for item in temp_grid.get_tile_info(0, 0).item_list),
            ("IronSword",),
        )

    # Test adding multiple items to a tile item list
    def test_add_multiple_items_to_tile_item_list(self):
        temp_grid = self.create_test_grid(5, 5)
        # reset
        self.reset_tile_item_list(temp_grid, 0, 0)
        # Add items
        temp_grid.add_item_to_tile_item_list(0, 0, self.create_item("ironsword"))
        temp_grid.add_item_to_tile_item_list(0, 0, self.create_item("curseddagger"))

        # Check items
        self.assertEqual(
            tuple(item.name for item in temp_grid.get_tile_info(0, 0).item_list),
            ("IronSword", "CursedDagger"),
        )

    # Test adding an item to a different tile
    def test_add_item_to_different_tile(self):
        temp_grid = self.create_test_grid(5, 5)
        # reset
        self.reset_tile_item_list(temp_grid, 0, 0)
        self.reset_tile_item_list(temp_grid, 2, 3)
        # Add item to first tile
        temp_grid.add_item_to_tile_item_list(0, 0, self.create_item("ironsword"))
        # Add item to second tile
        temp_grid.add_item_to_tile_item_list(2, 3, self.create_item("magestaff"))

        # Check first tile
        self.assertEqual(
            tuple(item.name for item in temp_grid.get_tile_info(0, 0).item_list),
            ("IronSword",),
        )

        # Check second tile
        self.assertEqual(
            tuple(item.name for item in temp_grid.get_tile_info(2, 3).item_list),
            ("MageStaff",),
        )

    # Test removing an item from a tile item list
    def test_remove_item_from_tile_item_list(self):
        temp_grid = self.create_test_grid(5, 5)
        # reset
        self.reset_tile_item_list(temp_grid, 0, 0)
        # Add item
        temp_grid.add_item_to_tile_item_list(0, 0, self.create_item("ironsword"))
        # Remove item
        temp_grid.remove_item_from_tile_item_list(0, 0, 1)

        # Check item was removed
        self.assertEqual(temp_grid.get_tile_info(0, 0).item_list, ())

    # Test removing one item while another remains
    def test_remove_item_from_tile_item_list_with_multiple_items(self):
        temp_grid = self.create_test_grid(5, 5)
        # reset
        self.reset_tile_item_list(temp_grid, 0, 0)
        # Add items
        temp_grid.add_item_to_tile_item_list(0, 0, self.create_item("ironsword"))
        temp_grid.add_item_to_tile_item_list(0, 0, self.create_item("curseddagger"))
        # Remove one item
        temp_grid.remove_item_from_tile_item_list(0, 0, 1)

        # Check remaining item
        self.assertEqual(
            tuple(item.name for item in temp_grid.get_tile_info(0, 0).item_list),
            ("CursedDagger",),
        )

    # Test removing an item using a numeric string ID
    def test_remove_item_numeric_string_id(self):
        temp_grid = self.create_test_grid(5, 5)
        # reset
        self.reset_tile_item_list(temp_grid, 0, 0)
        # Add item
        temp_grid.add_item_to_tile_item_list(0, 0, self.create_item("ironsword"))
        # Remove item using a numeric string ID
        temp_grid.remove_item_from_tile_item_list(0, 0, "1")

        # Check item was removed
        self.assertEqual(temp_grid.get_tile_info(0, 0).item_list, ())

    # Test removing an item that does not exist
    def test_remove_nonexistent_item_from_tile_item_list(self):
        temp_grid = self.create_test_grid(5, 5)
        # reset
        self.reset_tile_item_list(temp_grid, 0, 0)
        # Add item
        temp_grid.add_item_to_tile_item_list(0, 0, self.create_item("ironsword"))
        # Try removing different item
        temp_grid.remove_item_from_tile_item_list(0, 0, 999)

        # Original item should remain
        self.assertEqual(
            tuple(item.name for item in temp_grid.get_tile_info(0, 0).item_list),
            ("IronSword",),
        )

    # Test setting a tile item list
    def test_set_tile_item_list(self):
        temp_grid = self.create_test_grid(5, 5)
        # reset
        self.reset_tile_item_list(temp_grid, 0, 0)
        item_list = [
            self.create_item("ironsword"),
            self.create_item("magestaff"),
        ]

        temp_grid.set_tile_item_list(0, 0, item_list)

        # Check item list
        self.assertEqual(
            tuple(item.name for item in temp_grid.get_tile_info(0, 0).item_list),
            ("IronSword", "MageStaff"),
        )

    # Test clearing a tile item list
    def test_clear_tile_item_list(self):
        temp_grid = self.create_test_grid(5, 5)
        # reset
        self.reset_tile_item_list(temp_grid, 0, 0)
        # Add items
        temp_grid.add_item_to_tile_item_list(0, 0, self.create_item("ironsword"))
        temp_grid.add_item_to_tile_item_list(0, 0, self.create_item("magestaff"))
        # Clear list
        temp_grid.clear_tile_item_list(0, 0)

        # Check list is empty
        self.assertEqual(temp_grid.get_tile_info(0, 0).item_list, ())

    # Test is_within_range - target is same position
    def test_is_within_range_same_position(self):
        # Create grid
        test_grid = self.create_test_grid()
        # Check if target is current position
        result = test_grid.is_within_range([5, 5], [5, 5], 0)

        self.assertEqual(result, True)

    # Test is_within_range - target is one tile away
    def test_is_within_range_one_tile(self):
        # Create grid
        test_grid = self.create_test_grid()
        # Check if target is within range
        result = test_grid.is_within_range([5, 5], [6, 5], 1)

        self.assertEqual(result, True)

    # Test is_within_range - target is exactly at range
    def test_is_within_range_exact_range(self):
        # Create grid
        test_grid = self.create_test_grid()
        # Check if target is exactly three tiles away
        result = test_grid.is_within_range([5, 5], [8, 5], 3)

        self.assertEqual(result, True)

    # Test is_within_range - target is outside range
    def test_is_within_range_outside_range(self):
        # Create grid
        test_grid = self.create_test_grid()
        # Check if target is farther than the provided range
        result = test_grid.is_within_range([5, 5], [8, 5], 2)

        self.assertEqual(result, False)

    # Test is_within_range - target is diagonal
    def test_is_within_range_diagonal(self):
        # Create grid
        test_grid = self.create_test_grid()
        # Manhattan distance from (5, 5) to (7, 7) is 4
        result = test_grid.is_within_range([5, 5], [7, 7], 4)

        self.assertEqual(result, True)

    # Test is_within_range - diagonal target outside range
    def test_is_within_range_diagonal_outside_range(self):
        # Create grid
        test_grid = self.create_test_grid()
        # Manhattan distance from (5, 5) to (7, 7) is 4
        result = test_grid.is_within_range([5, 5], [7, 7], 3)

        self.assertEqual(result, False)

    # Test is_within_range - zero range to another position
    def test_is_within_range_zero_range(self):
        # Create grid
        test_grid = self.create_test_grid()
        # Check if another position is reachable with zero range
        result = test_grid.is_within_range([5, 5], [6, 5], 0)

        self.assertEqual(result, False)

    # Test is_within_range - shallow water is passable
    def test_is_within_range_shallow_water(self):
        # Create grid
        test_grid = self.create_test_grid()
        # Set target tile to shallow water
        test_grid.set_tile(6, 5, "shallowwater")
        # Check if shallow water can be reached
        result = test_grid.is_within_range([5, 5], [6, 5], 1)

        self.assertEqual(result, True)

    # Test is_within_range - wall blocks direct path
    def test_is_within_range_wall_blocks_path(self):
        # Create grid
        test_grid = self.create_test_grid()
        # Set wall between starting position and target
        test_grid.set_tile(6, 5, "wall")
        # Target requires going around the wall
        # Shortest path is 4 tiles
        result = test_grid.is_within_range([5, 5], [7, 5], 3)

        self.assertEqual(result, False)

    # Test is_within_range - path around wall is within range
    def test_is_within_range_path_around_wall(self):
        # Create grid
        test_grid = self.create_test_grid()
        # Set wall between starting position and target
        test_grid.set_tile(6, 5, "wall")
        # Target can be reached by going around the wall
        # Shortest path is 4 tiles
        result = test_grid.is_within_range([5, 5], [7, 5], 4)

        self.assertEqual(result, True)

    # Test is_within_range - target is an impassable wall
    def test_is_within_range_target_is_wall(self):
        # Create grid
        test_grid = self.create_test_grid()
        # Set target tile to wall
        test_grid.set_tile(6, 5, "wall")
        # Check if wall can be reached
        result = test_grid.is_within_range([5, 5], [6, 5], 1)

        self.assertEqual(result, False)

    # Test is_within_range - target at lower grid boundary
    def test_is_within_range_lower_boundary(self):
        # Create grid
        test_grid = self.create_test_grid()
        # Check if target at (0, 1) is within range
        result = test_grid.is_within_range([1, 1], [0, 1], 1)

        self.assertEqual(result, True)

    # Test is_within_range - target outside grid
    def test_is_within_range_outside_grid(self):
        # Create grid
        test_grid = self.create_test_grid()
        # Check if target outside grid can be reached
        result = test_grid.is_within_range([1, 1], [-1, 1], 2)

        self.assertEqual(result, False)

    # Test is_within_range - string coordinates
    def test_is_within_range_string_coordinates(self):
        # Create grid
        test_grid = self.create_test_grid()
        # Check if string coordinates are converted to integers
        result = test_grid.is_within_range(["5", "5"], ["6", "5"], 1)

        self.assertEqual(result, True)

    # Test manhattan_distance_calculator - horizontal distance
    def test_manhattan_distance_horizontal(self):
        # Check horizontal distance
        result = Grid.manhattan_distance_calculator(8, 5, 5, 5)

        self.assertEqual(result, 3)

    # Test manhattan_distance_calculator - vertical distance
    def test_manhattan_distance_vertical(self):
        # Check vertical distance
        result = Grid.manhattan_distance_calculator(5, 5, 9, 5)

        self.assertEqual(result, 4)

    # Test manhattan_distance_calculator - diagonal distance
    def test_manhattan_distance_diagonal(self):
        # Check diagonal distance
        result = Grid.manhattan_distance_calculator(7, 5, 8, 5)

        self.assertEqual(result, 5)

    # Test manhattan_distance_calculator - same position
    def test_manhattan_distance_same_position(self):
        # Check distance from position to itself
        result = Grid.manhattan_distance_calculator(5, 5, 5, 5)

        self.assertEqual(result, 0)

    # Test manhattan_distance_calculator - negative coordinates
    def test_manhattan_distance_negative_coordinates(self):
        # Check distance using negative coordinates
        result = Grid.manhattan_distance_calculator(2, -2, 3, -1)

        self.assertEqual(result, 8)

    # Test manhattan_distance_calculator - string coordinates
    def test_manhattan_distance_string_coordinates(self):
        # Check distance using string coordinates
        result = Grid.manhattan_distance_calculator("8", "5", "7", "5")

        self.assertEqual(result, 5)

    # Test get_neighbors - all four directions
    def test_get_neighbors_all_directions(self):
        # Create grid
        test_grid = self.create_test_grid()
        # Get neighbors of center position
        result = test_grid.get_neighbors([5, 5])

        # Expected neighboring positions
        expected_neighbors = [
            [5, 4],
            [5, 6],
            [4, 5],
            [6, 5],
        ]

        # Check neighbors
        self.assertCountEqual(result, expected_neighbors)

    # Test get_neighbors - lower left corner
    def test_get_neighbors_lower_left_corner(self):
        # Create grid
        test_grid = self.create_test_grid()
        # Get neighbors of lower left corner
        result = test_grid.get_neighbors([0, 0])

        # Expected valid neighbors
        expected_neighbors = [
            [0, 1],
            [1, 0],
        ]

        # Check neighbors
        self.assertCountEqual(result, expected_neighbors)

    # Test get_neighbors - upper right corner
    def test_get_neighbors_upper_right_corner(self):
        # Create grid
        test_grid = self.create_test_grid()
        # Get neighbors of upper right corner
        result = test_grid.get_neighbors([24, 24])

        # Expected valid neighbors
        expected_neighbors = [
            [24, 23],
            [23, 24],
        ]

        # Check neighbors
        self.assertCountEqual(result, expected_neighbors)

    # Test get_neighbors - wall is excluded
    def test_get_neighbors_wall_excluded(self):
        # Create grid
        test_grid = self.create_test_grid()
        # Set one neighboring tile to wall
        test_grid.set_tile(6, 5, "wall")
        # Get neighbors
        result = test_grid.get_neighbors([5, 5])

        # Expected neighbors excluding wall
        expected_neighbors = [
            [5, 4],
            [5, 6],
            [4, 5],
        ]

        # Check neighbors
        self.assertCountEqual(result, expected_neighbors)

    # Test get_neighbors - shallow water is included
    def test_get_neighbors_shallow_water(self):
        # Create grid
        test_grid = self.create_test_grid()
        # Set one neighboring tile to shallow water
        test_grid.set_tile(6, 5, "shallowwater")
        # Get neighbors
        result = test_grid.get_neighbors([5, 5])

        # Check shallow water is included
        self.assertIn([6, 5], result)

    # Test get_neighbors - all neighboring tiles are walls
    def test_get_neighbors_surrounded_by_walls(self):
        # Create grid
        test_grid = self.create_test_grid()
        # Set all four neighboring tiles to walls
        test_grid.set_tile(5, 4, "wall")
        test_grid.set_tile(5, 6, "wall")
        test_grid.set_tile(4, 5, "wall")
        test_grid.set_tile(6, 5, "wall")
        # Get neighbors
        result = test_grid.get_neighbors([5, 5])

        # Check no valid neighbors remain
        self.assertEqual(result, [])

    def test_create_memento(self):
        grid = self.create_test_grid(5, 6)

        memento = grid.create_memento()

        self.assertIsInstance(memento, Grid.Memento)
        self.assertEqual(memento.width, 5)
        self.assertEqual(memento.height, 6)
        self.assertEqual(len(memento.tiles), 5)
        self.assertEqual(len(memento.tiles[0]), 6)
        self.assertIsInstance(memento.tiles[0][0], Tile.Memento)

    def test_create_memento_uses_tuples(self):
        grid = self.create_test_grid()

        memento = grid.create_memento()

        self.assertIsInstance(memento.tiles, tuple)
        self.assertIsInstance(memento.tiles[0], tuple)

    def test_restore_memento(self):
        original_grid = self.create_test_grid(6, 7)
        memento = original_grid.create_memento()

        restored_grid = self.create_test_grid()
        restored_grid.restore(memento)

        restored_memento = restored_grid.create_memento()

        self.assertEqual(restored_memento.width, 6)
        self.assertEqual(restored_memento.height, 7)
        self.assertEqual(restored_memento.tiles, memento.tiles)

    def test_restore_invalid_memento(self):
        grid = self.create_test_grid()

        with self.assertRaises(TypeError):
            grid.restore(None)

    def test_restore_memento_rebuilds_tiles(self):
        original_grid = self.create_test_grid()
        memento = original_grid.create_memento()

        restored_grid = self.create_test_grid()
        restored_grid.restore(memento)

        self.assertIsNot(
            restored_grid._Grid__grid[0][0], original_grid._Grid__grid[0][0]
        )

    def test_memento_preserves_original_state(self):
        grid = self.create_test_grid()

        original_memento = grid.create_memento()

        grid.set_tile(0, 0, "Wall")

        self.assertEqual(original_memento.tiles[0][0].t_type, "Floor")
        self.assertTrue(original_memento.tiles[0][0].passable)

    def test_memento_preserves_tile_items(self):
        grid = self.create_test_grid()

        self.add_test_item(grid, 0, 0, "IronSword")

        memento = grid.create_memento()

        self.assertEqual(
            memento.tiles[0][0].item_list[0].name,
            grid.get_tile_info(0, 0).item_list[0].name,
        )

    def test_restore_memento_preserves_tile_items(self):
        original_grid = self.create_test_grid()

        self.add_test_item(original_grid, 0, 0, "IronSword")

        memento = original_grid.create_memento()

        restored_grid = self.create_test_grid()
        restored_grid.restore(memento)

        self.assertEqual(
            self.get_test_tile_item(restored_grid),
            self.get_test_tile_item(original_grid),
        )

    def test_tile_create_memento(self):
        tile = Tile("Floor", True, [])

        memento = tile.create_memento()

        self.assertIsInstance(memento, Tile.Memento)
        self.assertEqual(memento.t_type, "Floor")
        self.assertTrue(memento.passable)
        self.assertEqual(memento.occupants, ())
        self.assertEqual(memento.modifiers, {})
        self.assertEqual(memento.item_list, ())

    def test_tile_restore_memento(self):
        tile = Tile("Floor", True, [])
        sword = self.create_item("ironsword")
        memento = Tile.Memento(
            t_type="Wall",
            passable=False,
            occupants=(1, 2),
            modifiers={"Attack": 5},
            item_list=(sword.create_memento(),),
        )
        tile.restore(memento)
        restored = tile.create_memento()
        self.assertEqual(restored, memento)

    def test_tile_restore_invalid_memento(self):
        tile = Tile("Floor", True, [])

        with self.assertRaises(TypeError):
            tile.restore(None)

    def test_memento_deep_copy(self):
        sword = self.create_item("ironsword")
        tile = Tile("Floor", True, [1], {"Attack": 5}, [sword])
        memento = tile.create_memento()

        tile.restore(
            Tile.Memento(
                t_type="Floor",
                passable=True,
                occupants=(2,),
                modifiers={"Attack": 10},
                item_list=(self.create_item("magestaff").create_memento(),),
            )
        )

        self.assertEqual(memento.occupants, (1,))
        self.assertEqual(memento.modifiers, {"Attack": 5})
        self.assertEqual(memento.item_list[0].name, "IronSword")

    def test_restore_memento_deep_copy(self):
        tile = Tile("Floor", True, [])
        sword = self.create_item("ironsword")
        memento = Tile.Memento(
            t_type="Floor",
            passable=True,
            occupants=(1,),
            modifiers={"Attack": 5},
            item_list=(sword.create_memento(),),
        )
        tile.restore(memento)
        memento.modifiers["Attack"] = 10
        restored = tile.create_memento()

        self.assertEqual(restored.occupants, (1,))
        self.assertEqual(restored.modifiers, {"Attack": 5})
        self.assertEqual(restored.item_list[0], sword.create_memento())

    # Test get_path_distance - same position
    def test_get_path_distance_same_position(self):
        test_grid = self.create_test_grid(7, 7)

        result = test_grid.get_path_distance([2, 2], [2, 2])

        self.assertEqual(result, 0)

    # Test get_path_distance - horizontal path
    def test_get_path_distance_horizontal(self):
        test_grid = self.create_test_grid(7, 7)

        result = test_grid.get_path_distance([1, 2], [5, 2])

        self.assertEqual(result, 4)

    # Test get_path_distance - diagonal positions
    def test_get_path_distance_diagonal(self):
        test_grid = self.create_test_grid(7, 7)

        result = test_grid.get_path_distance([1, 1], [4, 4])

        self.assertEqual(result, 6)

    # Test get_path_distance - wall blocks direct path
    def test_get_path_distance_around_wall(self):
        test_grid = self.create_test_grid(7, 7)

        # Place wall directly between positions
        test_grid.set_tile(3, 2, "wall")

        result = test_grid.get_path_distance([1, 2], [5, 2])

        # Shortest route around wall takes 6 steps
        self.assertEqual(result, 6)

    # Test get_path_distance - target surrounded by walls
    def test_get_path_distance_unreachable(self):
        test_grid = self.create_test_grid(7, 7)

        test_grid.set_tile(2, 3, "wall")
        test_grid.set_tile(4, 3, "wall")
        test_grid.set_tile(3, 2, "wall")
        test_grid.set_tile(3, 4, "wall")

        result = test_grid.get_path_distance([1, 1], [3, 3])

        self.assertIsNone(result)

    # Test get_path_distance - target is wall
    def test_get_path_distance_target_wall(self):
        test_grid = self.create_test_grid(7, 7)

        test_grid.set_tile(4, 4, "wall")

        result = test_grid.get_path_distance([1, 1], [4, 4])

        self.assertIsNone(result)

    # Test get_path_distance - occupied tile blocks corridor
    def test_get_path_distance_occupied_corridor(self):
        test_grid = self.create_test_grid(7, 7)

        # Create corridor
        for x in range(7):
            test_grid.set_tile(x, 1, "wall")
            test_grid.set_tile(x, 3, "wall")

        # Block corridor
        test_grid.occupy(3, 2, 99)

        result = test_grid.get_path_distance([1, 2], [5, 2])

        self.assertIsNone(result)

    # Test get_path_distance - path around occupied tile
    def test_get_path_distance_around_occupant(self):
        test_grid = self.create_test_grid(7, 7)

        test_grid.occupy(3, 2, 99)

        result = test_grid.get_path_distance([1, 2], [5, 2])

        self.assertEqual(result, 6)

    # Test get_path_distance - occupied destination
    def test_get_path_distance_occupied_destination(self):
        test_grid = self.create_test_grid(7, 7)

        test_grid.occupy(4, 2, 1)

        result = test_grid.get_path_distance([1, 2], [4, 2])

        self.assertEqual(result, 3)

    # Test get_path_distance - invalid starting position
    def test_get_path_distance_invalid_start(self):
        test_grid = self.create_test_grid(7, 7)

        result = test_grid.get_path_distance([-1, 2], [4, 2])

        self.assertIsNone(result)

    # Test get_path_distance - invalid target position
    def test_get_path_distance_invalid_target(self):
        test_grid = self.create_test_grid(7, 7)

        result = test_grid.get_path_distance([1, 2], [7, 2])

        self.assertIsNone(result)

    # Test get_path_distance - wall removed
    def test_get_path_distance_wall_removed(self):
        test_grid = self.create_test_grid(7, 7)

        # Create corridor
        for x in range(7):
            test_grid.set_tile(x, 1, "wall")
            test_grid.set_tile(x, 3, "wall")

        test_grid.set_tile(3, 2, "wall")

        self.assertIsNone(test_grid.get_path_distance([1, 2], [5, 2]))

        # Remove blocking wall
        test_grid.set_tile(3, 2, "floor")

        self.assertEqual(
            test_grid.get_path_distance([1, 2], [5, 2]),
            4,
        )

    # Test get_shortest_path - same position
    def test_get_shortest_path_same_position(self):
        test_grid = self.create_test_grid(7, 7)

        result = test_grid.get_shortest_path([2, 2], [2, 2])

        self.assertEqual(result, [(2, 2)])

    # Test get_shortest_path - horizontal path
    def test_get_shortest_path_horizontal(self):
        test_grid = self.create_test_grid(7, 7)

        result = test_grid.get_shortest_path([1, 2], [5, 2])

        expected_path = [
            (1, 2),
            (2, 2),
            (3, 2),
            (4, 2),
            (5, 2),
        ]

        self.assertEqual(result, expected_path)

    # Test get_shortest_path - vertical path
    def test_get_shortest_path_vertical(self):
        test_grid = self.create_test_grid(7, 7)

        result = test_grid.get_shortest_path([2, 1], [2, 5])

        expected_path = [
            (2, 1),
            (2, 2),
            (2, 3),
            (2, 4),
            (2, 5),
        ]

        self.assertEqual(result, expected_path)

    # Test get_shortest_path - diagonal positions
    def test_get_shortest_path_diagonal(self):
        test_grid = self.create_test_grid(7, 7)

        result = test_grid.get_shortest_path([1, 1], [4, 4])

        # Multiple shortest paths are possible
        self.assertIsNotNone(result)
        self.assertEqual(result[0], (1, 1))
        self.assertEqual(result[-1], (4, 4))
        self.assertEqual(len(result), 7)

        # Verify each movement is one tile
        for index in range(len(result) - 1):
            x1, y1 = result[index]
            x2, y2 = result[index + 1]

            self.assertEqual(abs(x2 - x1) + abs(y2 - y1), 1)

    # Test get_shortest_path - path around wall
    def test_get_shortest_path_around_wall(self):
        test_grid = self.create_test_grid(7, 7)

        # Place wall between starting position and target
        test_grid.set_tile(3, 2, "wall")

        result = test_grid.get_shortest_path([1, 2], [5, 2])

        # Shortest path requires six movements
        self.assertIsNotNone(result)
        self.assertEqual(result[0], (1, 2))
        self.assertEqual(result[-1], (5, 2))
        self.assertEqual(len(result), 7)

        # Ensure path avoids wall
        self.assertNotIn((3, 2), result)

    # Test get_shortest_path - target surrounded by walls
    def test_get_shortest_path_unreachable(self):
        test_grid = self.create_test_grid(7, 7)

        # Surround target with walls
        test_grid.set_tile(2, 3, "wall")
        test_grid.set_tile(4, 3, "wall")
        test_grid.set_tile(3, 2, "wall")
        test_grid.set_tile(3, 4, "wall")

        result = test_grid.get_shortest_path([1, 1], [3, 3])

        self.assertIsNone(result)

    # Test get_shortest_path - target is wall
    def test_get_shortest_path_target_wall(self):
        test_grid = self.create_test_grid(7, 7)

        test_grid.set_tile(4, 4, "wall")

        result = test_grid.get_shortest_path([1, 1], [4, 4])

        self.assertIsNone(result)

    # Test get_shortest_path - occupied tile blocks corridor
    def test_get_shortest_path_occupied_corridor(self):
        test_grid = self.create_test_grid(7, 7)

        # Create corridor
        for x in range(7):
            test_grid.set_tile(x, 1, "wall")
            test_grid.set_tile(x, 3, "wall")

        # Block corridor
        test_grid.occupy(3, 2, 99)

        result = test_grid.get_shortest_path([1, 2], [5, 2])

        self.assertIsNone(result)

    # Test get_shortest_path - path around occupied tile
    def test_get_shortest_path_around_occupant(self):
        test_grid = self.create_test_grid(7, 7)

        test_grid.occupy(3, 2, 99)

        result = test_grid.get_shortest_path([1, 2], [5, 2])

        self.assertIsNotNone(result)
        self.assertEqual(result[0], (1, 2))
        self.assertEqual(result[-1], (5, 2))
        self.assertEqual(len(result), 7)

        # Path must avoid occupied tile
        self.assertNotIn((3, 2), result)

    # Test get_shortest_path - occupied destination
    def test_get_shortest_path_occupied_destination(self):
        test_grid = self.create_test_grid(7, 7)

        # Occupy target tile
        test_grid.occupy(4, 2, 1)

        result = test_grid.get_shortest_path([1, 2], [4, 2])

        expected_path = [
            (1, 2),
            (2, 2),
            (3, 2),
            (4, 2),
        ]

        self.assertEqual(result, expected_path)

    # Test get_shortest_path - invalid starting position
    def test_get_shortest_path_invalid_start(self):
        test_grid = self.create_test_grid(7, 7)

        result = test_grid.get_shortest_path([-1, 2], [4, 2])

        self.assertIsNone(result)

    # Test get_shortest_path - invalid target position
    def test_get_shortest_path_invalid_target(self):
        test_grid = self.create_test_grid(7, 7)

        result = test_grid.get_shortest_path([1, 2], [7, 2])

        self.assertIsNone(result)

    # Test get_shortest_path - string coordinates
    def test_get_shortest_path_string_coordinates(self):
        test_grid = self.create_test_grid(7, 7)

        result = test_grid.get_shortest_path(
            ["1", "2"],
            ["4", "2"],
        )

        expected_path = [
            (1, 2),
            (2, 2),
            (3, 2),
            (4, 2),
        ]

        self.assertEqual(result, expected_path)

    # Test get_shortest_path - shallow water is passable
    def test_get_shortest_path_shallow_water(self):
        test_grid = self.create_test_grid(7, 7)

        # Set tile to shallow water
        test_grid.set_tile(2, 2, "shallowwater")

        result = test_grid.get_shortest_path([1, 2], [3, 2])

        expected_path = [
            (1, 2),
            (2, 2),
            (3, 2),
        ]

        self.assertEqual(result, expected_path)

    # Test get_shortest_path - forest is passable
    def test_get_shortest_path_forest(self):
        test_grid = self.create_test_grid(7, 7)

        # Set tile to forest
        test_grid.set_tile(2, 2, "forest")

        result = test_grid.get_shortest_path([1, 2], [3, 2])

        expected_path = [
            (1, 2),
            (2, 2),
            (3, 2),
        ]

        self.assertEqual(result, expected_path)

    # Test get_shortest_path - wall removed
    def test_get_shortest_path_wall_removed(self):
        test_grid = self.create_test_grid(7, 7)

        # Create corridor
        for x in range(7):
            test_grid.set_tile(x, 1, "wall")
            test_grid.set_tile(x, 3, "wall")

        # Block corridor
        test_grid.set_tile(3, 2, "wall")

        self.assertIsNone(test_grid.get_shortest_path([1, 2], [5, 2]))

        # Remove wall
        test_grid.set_tile(3, 2, "floor")

        result = test_grid.get_shortest_path([1, 2], [5, 2])

        expected_path = [
            (1, 2),
            (2, 2),
            (3, 2),
            (4, 2),
            (5, 2),
        ]

        self.assertEqual(result, expected_path)

    # Test get_shortest_path - lower grid boundary
    def test_get_shortest_path_lower_boundary(self):
        test_grid = self.create_test_grid(7, 7)

        result = test_grid.get_shortest_path([0, 0], [2, 0])

        expected_path = [
            (0, 0),
            (1, 0),
            (2, 0),
        ]

        self.assertEqual(result, expected_path)

    # Test get_shortest_path - upper grid boundary
    def test_get_shortest_path_upper_boundary(self):
        test_grid = self.create_test_grid(7, 7)

        result = test_grid.get_shortest_path([4, 6], [6, 6])

        expected_path = [
            (4, 6),
            (5, 6),
            (6, 6),
        ]

        self.assertEqual(result, expected_path)

    # Test get_shortest_path - distance matches path length
    def test_get_shortest_path_matches_distance(self):
        test_grid = self.create_test_grid(7, 7)

        # Place walls
        test_grid.set_tile(3, 2, "wall")
        test_grid.set_tile(3, 3, "wall")

        # Get shortest path and distance
        path = test_grid.get_shortest_path([1, 2], [5, 2])
        distance = test_grid.get_path_distance([1, 2], [5, 2])

        self.assertIsNotNone(path)
        self.assertEqual(distance, len(path) - 1)
        self.assertEqual(distance, 6)

    # Test Tile Memento With Randomized Equipment
    def test_tile_memento_equipment(self):
        # Create tile
        tile = Tile("Floor", True, [])

        # Create equipment
        sword = self.create_item("ironsword")

        # Set randomized equipment values
        sword.restore(
            equipment.EquipmentMemento(
                item_id=sword.item_id,
                name="IronSword",
                slot=sword.create_memento().slot,
                rarity="Rare",
                rolled_effects=(("Attack", 6),),
            )
        )

        tile.add_item(sword)

        # Create tile memento
        memento = tile.create_memento()

        # Restore into new tile
        restored_tile = Tile("Floor", True, [])
        restored_tile.restore(memento)

        # Verify item memento survived
        restored_memento = restored_tile.create_memento()

        self.assertEqual(
            memento.item_list,
            restored_memento.item_list,
        )

    # Check that tile consumables retain their effects and duration.
    def test_tile_memento_consumable(self):
        tile = Tile("Floor", True, [])
        tile.add_item(self.create_item("smallhealthpotion"))
        original = tile.create_memento()
        restored = Tile("Floor", True, [])
        restored.restore(original)
        self.assertEqual(restored.create_memento().item_list, original.item_list)
        self.assertIsInstance(original.item_list[0], equipment.ConsumableMemento)

    # Check that the grid preserves different item types on restoration.
    def test_grid_memento_mixed_items(self):
        grid = self.create_test_grid(5, 5)
        grid.add_item_to_tile_item_list(1, 2, self.create_item("ironsword"))
        grid.add_item_to_tile_item_list(1, 2, self.create_item("smallhealthpotion"))
        original = grid.create_memento()
        restored = self.create_test_grid(5, 5)
        restored.restore(original)
        self.assertEqual(
            restored.create_memento().tiles[1][2].item_list,
            original.tiles[1][2].item_list,
        )

    # Check that changing the tile does not mutate a previous snapshot.
    def test_tile_memento_snapshot_independence(self):
        tile = Tile("Floor", True, [])
        tile.add_item(self.create_item("ironsword"))
        snapshot = tile.create_memento()
        tile.clear_item_list()
        tile.occupy_tile(3)
        self.assertEqual(len(snapshot.item_list), 1)
        self.assertEqual(snapshot.occupants, ())

    def assert_path(self, grid, start, end, expected_distance):
        path = grid.get_shortest_path(start, end)
        self.assertEqual(grid.get_path_distance(start, end), expected_distance)
        if expected_distance is None:
            self.assertIsNone(path)
            return
        self.assertEqual(len(path), expected_distance + 1)
        self.assertEqual(path[0], tuple(start))
        self.assertEqual(path[-1], tuple(end))
        for a, b in zip(path, path[1:]):
            self.assertEqual(abs(a[0] - b[0]) + abs(a[1] - b[1]), 1)
            self.assertTrue(grid.is_passable(*b))
            if b != tuple(end):
                self.assertFalse(grid.is_occupied(*b))

    def bfs_distance(self, grid, start, end, block_occupants=True):
        # Independent shortest-path oracle.
        queue = deque([(start, 0)])
        seen = {start}
        info = grid.get_info()
        while queue:
            (x, y), distance = queue.popleft()
            if (x, y) == end:
                return distance
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                p = (x + dx, y + dy)
                if not (0 <= p[0] < info.width and 0 <= p[1] < info.height):
                    continue
                if p in seen or not grid.is_passable(*p):
                    continue
                if block_occupants and p != end and grid.is_occupied(*p):
                    continue
                seen.add(p)
                queue.append((p, distance + 1))
        return None

    def test_randomized_paths_against_bfs(self):
        rng = Random(42)
        for case in range(30):
            with self.subTest(case=case):
                grid = Grid(7, 9)
                start, end = (0, 0), (6, 8)
                for x in range(7):
                    for y in range(9):
                        if (x, y) in (start, end):
                            continue
                        roll = rng.random()
                        if roll < 0.25:
                            grid.set_tile(x, y, "wall")
                        elif roll < 0.35:
                            grid.occupy(x, y, x * 9 + y + 1)
                self.assert_path(grid, start, end, self.bfs_distance(grid, start, end))
                distance = self.bfs_distance(grid, start, end, False)
                for limit in (0, 5, 14, 30, 63):
                    self.assertEqual(
                        grid.is_within_range(start, end, limit),
                        distance is not None and distance <= limit,
                    )

    def test_rectangular_grid_boundaries(self):
        for width, height in ((5, 50), (50, 5), (7, 11)):
            with self.subTest(width=width, height=height):
                grid = Grid(width, height)
                self.assert_path(
                    grid, (0, 0), (width - 1, height - 1), width + height - 2
                )
                for p in ((-1, 0), (0, -1), (width, 0), (0, height)):
                    self.assertIsNone(grid.get_shortest_path((0, 0), p))

    def test_same_name_items_removed_by_identity(self):
        grid = Grid(5, 5)
        a = self.create_item("ironsword", rarity="Rare", rolled_effects={"Attack": 6})
        b = self.create_item("ironsword", rarity="Epic", rolled_effects={"Attack": 8})
        for item in (a, b):
            grid.add_item_to_tile_item_list(2, 2, item)
        self.assertIs(grid.remove_item_from_tile_item_list(2, 2, b.item_id), b)
        self.assertEqual(grid.get_tile_info(2, 2).item_list, (a.get_info(),))
        self.assertIsNone(grid.remove_item_from_tile_item_list(2, 2, b.item_id))
        with self.assertRaises(ValueError):
            grid.remove_item_from_tile_item_list(2, 2, "ironsword")

    def test_tile_rejects_invalid_items_without_mutation(self):
        tile = Tile.create_tile("floor")
        item = self.create_item("ironsword")
        tile.add_item(item)
        before = tile.create_memento()
        for bad, error in (
            (None, TypeError),
            ("ironsword", TypeError),
            (equipment.create_equipment("none_wep", 0), ValueError),
            (item, ValueError),
            (equipment.create_equipment("magestaff", item.item_id), ValueError),
        ):
            with self.subTest(bad=bad):
                with self.assertRaises(error):
                    tile.add_item(bad)
                self.assertEqual(tile.create_memento(), before)

    def test_set_tile_preserves_exact_items_and_occupants(self):
        grid = Grid(5, 5)
        item = self.create_item("turtlemasterpotion", rarity="Exotic")
        grid.add_item_to_tile_item_list(2, 2, item)
        grid.occupy(2, 2, 9)
        for terrain in ("forest", "shallowwater", "wall", "floor", "invalid"):
            with self.subTest(terrain=terrain):
                grid.set_tile(2, 2, terrain)
                info = grid.get_tile_info(2, 2)
                self.assertEqual(info.occupants, (9,))
                self.assertEqual(info.item_list, (item.get_info(),))
        self.assertIs(grid.remove_item_from_tile_item_list(2, 2, item.item_id), item)

    def test_duplicate_memento_ids_rejected_atomically(self):
        tile = Tile.create_tile("forest")
        item = self.create_item("ironsword")
        tile.add_item(item)
        before = tile.create_memento()
        for invalid in (
            replace(before, item_list=(item.create_memento(),) * 2),
            replace(before, item_list=(replace(item.create_memento(), item_id=0),)),
        ):
            with self.assertRaises(ValueError):
                tile.restore(invalid)
            self.assertEqual(tile.create_memento(), before)

    def test_grid_round_trip_no_reroll(self):
        grid = Grid(5, 7)
        grid.set_tile(4, 6, "forest")
        grid.occupy(4, 6, 12)
        for name in ("ironsword", "turtlemasterpotion", "ironsword"):
            grid.add_item_to_tile_item_list(
                4, 6, self.create_item(name, rarity="Exotic")
            )
        snapshot = grid.create_memento()
        restored = Grid(10, 10)
        with patch(
            "equipment.equipment.rand.randint", side_effect=AssertionError("reroll")
        ), patch(
            "equipment.equipment.rand.sample", side_effect=AssertionError("reroll")
        ):
            restored.restore(snapshot)
        self.assertEqual(restored.create_memento(), snapshot)
        restored.clear_tile_item_list(4, 6)
        self.assertEqual(grid.create_memento(), snapshot)

    def test_range_and_path_occupancy_distinction(self):
        grid = Grid(5, 5)
        for x in range(5):
            grid.set_tile(x, 1, "wall")
            grid.set_tile(x, 3, "wall")
        grid.occupy(2, 2, 7)
        self.assert_path(grid, (0, 2), (4, 2), None)
        self.assertTrue(grid.is_within_range((0, 2), (4, 2), 4))
        self.assertFalse(grid.is_within_range((0, 2), (4, 2), 3))
        self.assertFalse(grid.is_within_range((0, 2), (0, 2), -1))


if __name__ == "__main__":
    unittest.main()

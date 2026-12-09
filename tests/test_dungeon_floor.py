"""
Author: Tony Pescatore
Major:  Computer Science
Creation Date: November 23, 2026
Due Date: Multiple Due Dates
Course: CPSC 520
Professor: Dr. Schwesinger
Assignment: Text Based RPG
Filename: test_dungeon_floor.py
Purpose: Utilizes unittest to test all of the classes and methods in dungeon_floor.py file
"""

# Imports
import unittest
from dataclasses import replace, FrozenInstanceError
from equipment import create_equipment
from dungeon_floor import DungeonFloor
from grid import Grid


# Testing class
class TestDungeonFloor(unittest.TestCase):
    def test_initialization(self):
        floor = DungeonFloor(1, 10, 8)
        info = floor.get_info()
        self.assertEqual((info.floor_number, info.width, info.height), (1, 10, 8))
        self.assertIsNone(info.entrance)
        self.assertIsNone(info.exit)

    def test_accepts_existing_grid(self):
        grid = Grid(5, 5)
        self.assertIs(DungeonFloor(2, grid=grid).get_grid(), grid)

    def test_invalid_floor_number(self):
        with self.assertRaises(ValueError):
            DungeonFloor(0, 5, 5)

    def test_invalid_dimensions(self):
        with self.assertRaises(ValueError):
            DungeonFloor(1, 4, 5)

    def test_entrance_and_exit(self):
        floor = DungeonFloor(1, 5, 5)
        floor.set_entrance(0, 0)
        floor.set_exit(4, 4)
        self.assertEqual(floor.get_info().entrance, (0, 0))
        self.assertEqual(floor.get_info().exit, (4, 4))

    def test_rejects_wall_entrance(self):
        floor = DungeonFloor(1, 5, 5)
        floor.get_grid().set_tile(1, 1, "wall")
        with self.assertRaises(ValueError):
            floor.set_entrance(1, 1)

    def test_rejects_same_entrance_and_exit(self):
        floor = DungeonFloor(1, 5, 5)
        floor.set_entrance(2, 2)
        with self.assertRaises(ValueError):
            floor.set_exit(2, 2)

    def test_round_trip_memento(self):
        floor = DungeonFloor(3, 5, 5)
        floor.get_grid().set_tile(2, 2, "wall")
        floor.set_entrance(0, 0)
        floor.set_exit(4, 4)
        saved = floor.create_memento()
        floor.get_grid().set_tile(2, 2, "floor")
        floor.set_exit(3, 3)
        floor.restore(saved)
        self.assertFalse(floor.get_grid().is_passable(2, 2))
        self.assertEqual(floor.get_info().exit, (4, 4))
        self.assertEqual(floor.create_memento(), saved)

    def test_rejects_invalid_memento(self):
        with self.assertRaises(TypeError):
            DungeonFloor(1, 5, 5).restore(None)

    def make_floor(self):
        floor = DungeonFloor(3, 7, 6)
        floor.set_entrance(0, 0)
        floor.set_exit(6, 5)
        return floor

    def assert_restore_rejected(self, floor, snapshot, error, message):
        before = floor.create_memento()
        grid = floor.get_grid()
        with self.assertRaisesRegex(error, message):
            floor.restore(snapshot)
        self.assertEqual(floor.create_memento(), before)
        self.assertIs(floor.get_grid(), grid)

    def test_floor_number_boundaries(self):
        for value in (0, -1, True, False, 1.0, "1", None, []):
            with self.subTest(value=value):
                with self.assertRaisesRegex(
                    ValueError, "Floor number must be a positive integer"
                ):
                    DungeonFloor(value, 5, 5)
        for value in (1, 100, 10**20):
            with self.subTest(value=value):
                self.assertEqual(
                    DungeonFloor(value, 5, 5).get_info().floor_number, value
                )

    def test_dimension_boundaries(self):
        for width, height in ((5, 5), (50, 50), (5, 50), (50, 5)):
            with self.subTest(width=width, height=height):
                info = DungeonFloor(1, width, height).get_info()
                self.assertEqual((info.width, info.height), (width, height))
        for width, height in (
            (4, 5),
            (5, 4),
            (51, 5),
            (5, 51),
            (0, 5),
            (-1, 5),
            (None, 5),
            (5, None),
            (5.0, 5),
            ("5", 5),
            (True, 5),
        ):
            with self.subTest(width=width, height=height):
                with self.assertRaisesRegex(
                    ValueError, "Invalid dungeon floor dimensions"
                ):
                    DungeonFloor(1, width, height)

    def test_invalid_existing_grid(self):
        for value in ([], {}, 5, "grid"):
            with self.subTest(value=value):
                with self.assertRaisesRegex(TypeError, "grid must be a Grid"):
                    DungeonFloor(1, grid=value)
        with self.assertRaisesRegex(ValueError, "Invalid grid dimensions"):
            DungeonFloor(1, grid=Grid(4, 5))

    def test_shared_grid_and_info_snapshot(self):
        grid = Grid(5, 6)
        floor = DungeonFloor(1, 50, 50, grid=grid)
        info = floor.get_info()
        self.assertEqual((info.width, info.height), (5, 6))
        grid.set_tile(1, 1, "wall")
        self.assertFalse(floor.get_grid().is_passable(1, 1))
        floor.set_entrance(0, 0)
        self.assertIsNone(info.entrance)
        with self.assertRaises(FrozenInstanceError):
            info.floor_number = 2

    def test_invalid_endpoint_coordinates_preserve_state(self):
        floor = self.make_floor()
        before = floor.create_memento()
        for setter in (floor.set_entrance, floor.set_exit):
            for x, y in (
                (-1, 0),
                (0, -1),
                (7, 0),
                (0, 6),
                (True, 0),
                (0, False),
                (1.0, 0),
                ("1", 0),
                (None, 0),
            ):
                with self.subTest(setter=setter.__name__, x=x, y=y):
                    with self.assertRaises(ValueError):
                        setter(x, y)
                    self.assertEqual(floor.create_memento(), before)

    def test_endpoint_terrain_and_collision(self):
        floor = self.make_floor()
        grid = floor.get_grid()
        grid.set_tile(1, 1, "wall")
        grid.set_tile(2, 2, "forest")
        grid.set_tile(3, 3, "shallowwater")
        for setter in (floor.set_entrance, floor.set_exit):
            with self.assertRaisesRegex(ValueError, "Position must be passable"):
                setter(1, 1)
        floor.set_entrance(2, 2)
        floor.set_exit(3, 3)
        for setter, position in (
            (floor.set_entrance, (3, 3)),
            (floor.set_exit, (2, 2)),
        ):
            with self.assertRaisesRegex(
                ValueError, "Entrance and exit must be different"
            ):
                setter(*position)
        self.assertEqual(floor.get_info().entrance, (2, 2))
        self.assertEqual(floor.get_info().exit, (3, 3))

    def test_restore_optional_endpoints(self):
        for entrance, exit_position in (
            (None, None),
            ((0, 0), None),
            (None, (4, 4)),
            ((0, 0), (4, 4)),
        ):
            with self.subTest(entrance=entrance, exit=exit_position):
                source = DungeonFloor(8, 5, 5)
                if entrance is not None:
                    source.set_entrance(*entrance)
                if exit_position is not None:
                    source.set_exit(*exit_position)
                target = self.make_floor()
                target.restore(source.create_memento())
                self.assertEqual(target.create_memento(), source.create_memento())
                self.assertIsNot(target.get_grid(), source.get_grid())

    def test_restore_items_occupants_and_independence(self):
        source = self.make_floor()
        grid = source.get_grid()
        grid.occupy(0, 0, 1)
        grid.add_item_to_tile_item_list(1, 1, create_equipment("ironsword", 17, "Rare"))
        grid.add_item_to_tile_item_list(
            1, 1, create_equipment("smallhealthpotion", 18, "Epic")
        )
        saved = source.create_memento()
        target = DungeonFloor(1, 5, 5)
        target.restore(saved)
        self.assertEqual(target.create_memento(), saved)
        grid.clear_tile_item_list(1, 1)
        target.get_grid().set_tile(2, 2, "wall")
        self.assertTrue(grid.is_passable(2, 2))
        self.assertEqual(len(target.get_grid().get_tile_info(1, 1).item_list), 2)
        with self.assertRaises(FrozenInstanceError):
            saved.floor_number = 9

    def test_restore_invalid_metadata_rollback(self):
        floor = self.make_floor()
        saved = floor.create_memento()
        for value in (0, -1, False, 1.0, "1", None):
            with self.subTest(value=value):
                self.assert_restore_rejected(
                    floor,
                    replace(saved, floor_number=value),
                    ValueError,
                    "Invalid saved floor number",
                )
        self.assert_restore_rejected(
            floor,
            replace(saved, grid_memento=None),
            TypeError,
            "Invalid saved Grid Memento",
        )

    def test_restore_invalid_endpoints_rollback(self):
        floor = self.make_floor()
        source = DungeonFloor(9, 5, 5)
        source.get_grid().set_tile(2, 2, "wall")
        saved = source.create_memento()
        for field in ("entrance", "exit"):
            for value, message in (
                ((1,), "Position must contain x and y"),
                ("00", "Position must contain x and y"),
                ((True, 0), "Position coordinates must be integers"),
                ((5, 0), "Position is outside the grid"),
                ((2, 2), "Position must be passable"),
            ):
                with self.subTest(field=field, value=value):
                    self.assert_restore_rejected(
                        floor, replace(saved, **{field: value}), ValueError, message
                    )
        self.assert_restore_rejected(
            floor,
            replace(saved, entrance=(0, 0), exit=(0, 0)),
            ValueError,
            "Entrance and exit must be different",
        )

    def test_restore_normalizes_list_coordinates(self):
        floor = self.make_floor()
        saved = replace(floor.create_memento(), entrance=[1, 1], exit=[2, 2])
        floor.restore(saved)
        saved.entrance[0] = 4
        self.assertEqual(floor.get_info().entrance, (1, 1))
        self.assertEqual(floor.get_info().exit, (2, 2))

    def test_restore_rejects_boolean_floor_number(self):
        floor = self.make_floor()
        self.assert_restore_rejected(
            floor,
            replace(floor.create_memento(), floor_number=True),
            ValueError,
            "Invalid saved floor number",
        )

    def test_restore_rejects_invalid_grid_dimensions(self):
        floor = self.make_floor()
        saved = floor.create_memento()
        for width, height in ((4, 6), (7, 51), (True, 6), (7, 6.0)):
            with self.subTest(width=width, height=height):
                grid = replace(saved.grid_memento, width=width, height=height)
                self.assert_restore_rejected(
                    floor,
                    replace(saved, grid_memento=grid, entrance=None, exit=None),
                    ValueError,
                    "Invalid saved grid dimensions",
                )

    def test_restore_rejects_malformed_grid_shape(self):
        floor = self.make_floor()
        saved = floor.create_memento()
        tiles = saved.grid_memento.tiles
        for malformed in (
            (),
            tiles[:-1],
            (tiles[0][:-1],) + tiles[1:],
            tiles + (tiles[0],),
        ):
            with self.subTest(columns=len(malformed)):
                grid = replace(saved.grid_memento, tiles=malformed)
                self.assert_restore_rejected(
                    floor,
                    replace(saved, grid_memento=grid, entrance=None, exit=None),
                    ValueError,
                    "Invalid saved grid shape",
                )


if __name__ == "__main__":
    unittest.main()

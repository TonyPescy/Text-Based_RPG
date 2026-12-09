"""
Author: Tony Pescatore
Major:  Computer Science
Creation Date: December 8, 2026
Due Date: Multiple Due Dates
Course: CPSC 520
Professor: Dr. Schwesinger
Assignment: Text Based RPG
Filename: test_dungeon_population_manager.py
Purpose: Utilizes unittest to test all of the classes and methods in dungeon_population_manager.py file
"""

"""
NOTE: These commands are written with the idea that they will only be called with
the correct typing or the expected correct parameters from the CLIs process command. 
As such this testing may lack certain cases. This is handled in the CLI, which is
why the CLI test file is far larger than any other test file. To avoid the extra 
redundant code in this file as well as the grid.py, we will only be looking at 
cases that can be tested without an entire refactor of all of the entire game logic.

TLDR: This will primarily test only success cases as any and all error handling of 
these functions are handled within the CLI prior to calling this function.
"""

# Imports
import unittest
from unittest.mock import patch, MagicMock
from dungeon_population_manager import DungeonPopulationManager
from dungeon_floor import DungeonFloor
from game_state import GameState
import equipment


class TestDungeonPopulationManager(unittest.TestCase):
    def setUp(self):
        self.manager = DungeonPopulationManager()
        self.rng = self.manager._DungeonPopulationManager__rng
        self.rng.seed(42)

    def make_world(self, number=1, width=10, height=10):
        floor = DungeonFloor(number, width, height)
        floor.set_entrance(0, 0)
        floor.set_exit(width - 1, height - 1)
        game = GameState()
        game._GameState__current_floor = floor
        game._GameState__grid = floor.get_grid()
        game._GameState__dungeon_population_manager = self.manager
        game.spawn_entity(0, 0, "warrior")
        game.mark_map_created()
        return game

    def assert_population(self, game, result):
        floor = game.get_current_floor_info()
        enemies = [e for e in game.get_all_entities_info() if e.id != 1]
        positions = [tuple(e.position) for e in enemies]
        self.assertEqual(len(positions), len(set(positions)))
        self.assertEqual(len(enemies), result["enemies_spawned"])
        items = []
        for x in range(floor.width):
            for y in range(floor.height):
                tile = game.get_game_tile_info(x, y)
                if tile.item_list:
                    self.assertTrue(tile.passable)
                    self.assertFalse(tile.occupants)
                    self.assertNotIn((x, y), (floor.entrance, floor.exit))
                    self.assertEqual(len(tile.item_list), 1)
                    items.extend(tile.item_list)
        self.assertEqual(len(items), result["loot_spawned"])
        self.assertEqual(len({i.item_id for i in items}), len(items))
        for item in items:
            self.assertGreater(item.item_id, 0)
            self.assertIn(
                item.name.lower(), [n.lower() for n in self.manager.LOOT_POOL]
            )
            self.assertIn(item.rarity, self.manager.BASE_RARITY_WEIGHTS)
        for e in enemies:
            x, y = e.position
            self.assertTrue(game.is_tile_passable(x, y))
            self.assertNotIn((x, y), (floor.entrance, floor.exit))
            self.assertGreaterEqual(
                abs(x - floor.entrance[0]) + abs(y - floor.entrance[1]), 3
            )
            self.assertIn(e.e_type.lower(), ("goblin", "skeleton", "ogre"))
            self.assertEqual(e.health, e.max_health)
            self.assertIn(e.id, game.get_game_tile_info(x, y).occupants)

    def test_invalid_floor_numbers(self):
        for method in (
            self.manager.get_rarity_weights,
            self.manager.get_enemy_weights,
            self.manager.get_enemy_scaling_buff,
            self.manager.roll_enemy,
            self.manager.roll_rarity,
        ):
            for value in (0, -1, True, False, 1.0, "1", None, [], float("nan")):
                with self.subTest(method=method.__name__, value=value):
                    with self.assertRaisesRegex(ValueError, "Invalid floor number!"):
                        method(value)

    def test_enemy_weight_boundaries(self):
        for floors, expected in [
            ((1, 2), (70, 30, 0)),
            ((3, 5), (50, 40, 10)),
            ((6, 9), (35, 40, 25)),
            ((10, 1000), (10, 40, 50)),
        ]:
            for floor in floors:
                with self.subTest(floor=floor):
                    weights = self.manager.get_enemy_weights(floor)
                    self.assertEqual(
                        weights, dict(zip(("Goblin", "Skeleton", "Ogre"), expected))
                    )
                    self.assertEqual(sum(weights.values()), 100)

    def test_rarity_interpolation_and_cap(self):
        base = dict(
            zip(
                (
                    "Common",
                    "Uncommon",
                    "Rare",
                    "Epic",
                    "Ancient",
                    "Unique",
                    "Legendary",
                    "Exotic",
                ),
                (40, 25, 15, 9, 5, 3, 2, 1),
            )
        )
        maximum = dict(zip(base, (1, 3, 6, 10, 15, 20, 25, 20)))
        for floor in (1, 2, 12, 13, 24, 25, 26, 1000):
            with self.subTest(floor=floor):
                weights = self.manager.get_rarity_weights(floor)
                self.assertEqual(set(weights), set(base))
                for rarity in base:
                    expected = base[rarity] + (maximum[rarity] - base[rarity]) * min(
                        1, (floor - 1) / 24
                    )
                    self.assertAlmostEqual(weights[rarity], expected)
                self.assertAlmostEqual(sum(weights.values()), 100)

    def test_weight_dicts_independent(self):
        for method in (self.manager.get_rarity_weights, self.manager.get_enemy_weights):
            before = method(1)
            method(1).clear()
            self.assertEqual(method(1), before)

    def test_weighted_roll_delegation(self):
        for roll, weights in (
            (self.manager.roll_enemy, self.manager.get_enemy_weights),
            (self.manager.roll_rarity, self.manager.get_rarity_weights),
        ):
            for floor in (1, 3, 6, 10, 25, 100):
                expected = weights(floor)
                with self.subTest(roll=roll.__name__, floor=floor), patch.object(
                    self.rng, "choices", return_value=[next(iter(expected))]
                ) as choose:
                    self.assertEqual(roll(floor), next(iter(expected)))
                    choose.assert_called_once_with(
                        list(expected), weights=list(expected.values()), k=1
                    )

    def test_early_floors_never_roll_ogres(self):
        for floor in (1, 2):
            self.assertTrue(
                all(
                    self.manager.roll_enemy(floor) in ("Goblin", "Skeleton")
                    for _ in range(500)
                )
            )

    def test_enemy_loot_boundaries(self):
        for enemy, chance in (("Goblin", 20), ("Skeleton", 35), ("Ogre", 70)):
            for roll in (1, chance, chance + 1, 100):
                with self.subTest(enemy=enemy, roll=roll), patch.object(
                    self.rng, "randint", return_value=roll
                ) as randint, patch.object(
                    self.rng, "choice", return_value="IronSword"
                ) as choice, patch.object(
                    self.manager, "roll_rarity", return_value="Rare"
                ) as rarity:
                    result = self.manager.roll_enemy_loot(enemy.upper(), 7)
                    randint.assert_called_once_with(1, 100)
                    if roll <= chance:
                        self.assertEqual(result, ("IronSword", "Rare"))
                        choice.assert_called_once_with(self.manager.LOOT_POOL)
                        rarity.assert_called_once_with(7)
                    else:
                        self.assertIsNone(result)
                        choice.assert_not_called()
                        rarity.assert_not_called()

    def test_unknown_enemy_no_loot(self):
        with patch.object(self.rng, "randint") as roll:
            for enemy in ("Warrior", "Mage", "unknown", ""):
                self.assertIsNone(self.manager.roll_enemy_loot(enemy, 1))
            roll.assert_not_called()

    def test_scaling_buff(self):
        self.assertIsNone(self.manager.get_enemy_scaling_buff(1))
        for floor in (2, 3, 10, 25, 100):
            with self.subTest(floor=floor):
                self.assertEqual(
                    self.manager.get_enemy_scaling_buff(floor),
                    {
                        "Name": "Dungeon Scaling",
                        "Effects": {
                            "Flat_modifiers": {},
                            "Percent_modifiers": {
                                "Health": 5 * (floor - 1),
                                "Attack": 3 * (floor - 1),
                                "Defence": 2 * (floor - 1),
                            },
                        },
                        "Turns": -1,
                    },
                )

    def test_scaling_buff_independent(self):
        buff = self.manager.get_enemy_scaling_buff(5)
        buff["Effects"]["Percent_modifiers"]["Health"] = 999
        self.assertEqual(
            self.manager.get_enemy_scaling_buff(5)["Effects"]["Percent_modifiers"][
                "Health"
            ],
            20,
        )

    def test_no_active_floor(self):
        for method in (
            self.manager.populate_floor,
            self.manager.get_valid_spawn_positions,
        ):
            with self.assertRaisesRegex(
                ValueError, "Cannot populate without an active dungeon floor!"
            ):
                method(GameState())

    def test_missing_endpoints(self):
        for entrance, exit in ((None, None), ((0, 0), None), (None, (4, 4))):
            game = MagicMock()
            game.get_current_floor_info.return_value = MagicMock(
                entrance=entrance, exit=exit
            )
            with self.assertRaisesRegex(
                ValueError, "Dungeon floor must have an entrance and exit!"
            ):
                self.manager.populate_floor(game)
            game.spawn_entity.assert_not_called()
            game.spawn_loot.assert_not_called()

    def test_valid_spawn_positions(self):
        game = self.make_world()
        grid = game.get_current_floor().get_grid()
        grid.set_tile(1, 1, "Wall")
        grid.set_tile(1, 2, "Forest")
        grid.set_tile(1, 3, "ShallowWater")
        game.spawn_entity(2, 2, "goblin")
        game.spawn_loot(3, 3, "IronSword")
        expected = {(x, y) for x in range(10) for y in range(10)} - {
            (0, 0),
            (9, 9),
            (1, 1),
            (2, 2),
            (3, 3),
        }
        positions = self.manager.get_valid_spawn_positions(game)
        self.assertEqual(set(positions), expected)
        self.assertEqual(len(positions), len(expected))

    def test_population_counts_and_invariants(self):
        for width, height in ((5, 5), (5, 50), (10, 10), (20, 20), (50, 50)):
            for floor in (1, 3, 10, 25):
                with self.subTest(width=width, height=height, floor=floor):
                    game = self.make_world(floor, width, height)
                    result = self.manager.populate_floor(game)
                    self.assertEqual(
                        result,
                        {
                            "enemies_spawned": max(1, int(width * height * 0.04)),
                            "loot_spawned": max(1, int(width * height * 0.02)),
                        },
                    )
                    self.assert_population(game, result)
                    for e in game.get_all_entities_info():
                        buffs = [
                            dict(b)
                            for b in e.temp_buffs
                            if dict(b)["Name"] == "Dungeon Scaling"
                        ]
                        self.assertEqual(len(buffs), int(e.id != 1 and floor > 1))

    def test_crowded_floor(self):
        for available, expected in [
            ([], (0, 0)),
            ([(1, 0)], (0, 1)),
            ([(3, 0)], (1, 0)),
            ([(3, 0), (1, 0)], (1, 1)),
        ]:
            with self.subTest(available=available):
                game = self.make_world(1, 5, 5)
                grid = game.get_current_floor().get_grid()
                for x in range(5):
                    for y in range(5):
                        if (x, y) not in [(0, 0), (4, 4), *available]:
                            grid.set_tile(x, y, "Wall")
                result = self.manager.populate_floor(game)
                self.assertEqual(
                    result, dict(zip(("enemies_spawned", "loot_spawned"), expected))
                )
                self.assert_population(game, result)

    def test_failed_enemy_spawn(self):
        game = self.make_world()
        with patch.object(game, "spawn_entity", return_value=None), patch.object(
            game, "spawn_loot"
        ) as loot:
            with self.assertRaisesRegex(RuntimeError, "Failed to spawn dungeon enemy!"):
                self.manager.populate_floor(game)
            loot.assert_not_called()

    def test_loot_pool_factory_compatibility(self):
        for i, name in enumerate(self.manager.LOOT_POOL, 1):
            for rarity in self.manager.BASE_RARITY_WEIGHTS:
                with self.subTest(name=name, rarity=rarity):
                    item = equipment.create_equipment(name, i, rarity)
                    self.assertIsNotNone(item)
                    self.assertEqual(item.get_info().rarity, rarity)

    def test_generated_dungeon_population(self):
        for seed in range(5):
            for player in ("warrior", "mage"):
                with self.subTest(seed=seed, player=player):
                    game = GameState()
                    game._GameState__dungeon_population_manager = self.manager
                    game._GameState__dungeon_generator._DungeonGenerator__rng.seed(seed)
                    self.rng.seed(seed)
                    with patch.object(
                        self.manager,
                        "populate_floor",
                        wraps=self.manager.populate_floor,
                    ) as populate:
                        game.create_new_game(15, 20, player)
                        populate.assert_called_once_with(game)
                    entities = game.get_all_entities_info()
                    floor = game.get_current_floor_info()
                    count = sum(
                        len(game.get_game_tile_info(x, y).item_list)
                        for x in range(floor.width)
                        for y in range(floor.height)
                    )
                    self.assert_population(
                        game,
                        {"enemies_spawned": len(entities) - 1, "loot_spawned": count},
                    )
                    self.assertEqual(
                        tuple(game.get_player_info().position), floor.entrance
                    )
                    self.assertTrue(all(e.e_type.lower() != "ogre" for e in entities))


if __name__ == "__main__":
    unittest.main()

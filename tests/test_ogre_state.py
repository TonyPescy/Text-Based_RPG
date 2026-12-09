"""
Author: Tony Pescatore
Major:  Computer Science
Creation Date: December 8, 2026
Due Date: Multiple Due Dates
Course: CPSC 520
Professor: Dr. Schwesinger
Assignment: Text Based RPG
Filename: test_ogre_state.py
Purpose: Utilizes unittest to test all of the classes and methods in ogre_state.py file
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
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import MagicMock

from entity_state import EntityState, DETECTION_RANGE
from ogre_state import (
    OgreDefendingState,
    OgreAttackingState,
    RagingState,
    RAGING_BUFF,
    RAGE_HEALTH_THRESHOLD,
)
from ogre_state_manager import OgreStateManager
from game_state import GameState


class TestOgreState(unittest.TestCase):
    def make_context(
        self, health=100, maximum=100, distance=2, present=True, attack=False, move=True
    ):
        context = MagicMock()
        player = SimpleNamespace(id=1, position=(4, 2))
        context.get_entity_info.return_value = SimpleNamespace(
            health=health, max_health=maximum, e_type="Ogre"
        )
        context.get_nearest_player.return_value = player if present else None
        context.get_distance_to_player.return_value = distance
        context.is_target_within_attack_range.return_value = attack
        context.move_toward_target.return_value = move
        return context, player

    def assert_decision(
        self, state, context, player, message, transition=None, attack=False, move=False
    ):
        self.assertEqual(state.update(context), message)
        if transition is None:
            context.transition_to.assert_not_called()
        else:
            context.transition_to.assert_called_once()
            self.assertIs(type(context.transition_to.call_args.args[0]), transition)
        if attack:
            context.attack_target.assert_called_once_with(player.id)
        else:
            context.attack_target.assert_not_called()
        if move:
            context.move_toward_target.assert_called_once_with(player)
        else:
            context.move_toward_target.assert_not_called()
        context.move_away_from_target.assert_not_called()

    def make_world(self):
        game = GameState()
        game.create_grid(7, 7)
        game.spawn_entity(4, 2, "Warrior")
        game.spawn_entity(2, 2, "Ogre")
        ogre = game.get_entity_from_list(2)
        return game, ogre, OgreStateManager(ogre, game, OgreDefendingState())

    def rage_buffs(self, entity):
        return [
            dict(b)
            for b in entity.get_info().temp_buffs
            if dict(b).get("Name") == "Raging"
        ]

    def test_constants(self):
        self.assertEqual(RAGE_HEALTH_THRESHOLD, 0.5)
        self.assertEqual(
            RAGING_BUFF,
            {
                "Name": "Raging",
                "Effects": {
                    "Flat_modifiers": {"Speed": 3},
                    "Percent_modifiers": {"Attack": 25},
                },
                "Turns": -1,
            },
        )

    def test_state_names_and_base_class(self):
        for cls, name in [
            (OgreDefendingState, "Defending"),
            (OgreAttackingState, "Attacking"),
            (RagingState, "Raging"),
        ]:
            with self.subTest(state=name):
                self.assertIsInstance(cls(), EntityState)
                self.assertEqual(cls().get_name(), name)

    def test_passive_lifecycle_hooks(self):
        for cls in (OgreDefendingState, OgreAttackingState):
            with self.subTest(state=cls):
                context = MagicMock()
                cls().enter(context)
                cls().exit(context)
                self.assertEqual(context.mock_calls, [])

    def test_rage_entry_health_boundaries(self):
        for cls in (OgreDefendingState, OgreAttackingState):
            for hp in (0, 1, 25, 49.99, 50, 50.01, 100):
                with self.subTest(state=cls, hp=hp):
                    context, player = self.make_context(health=hp)
                    if hp < 50:
                        self.assert_decision(
                            cls(),
                            context,
                            player,
                            cls().get_name() + " -> Raging",
                            RagingState,
                        )
                        context.get_nearest_player.assert_not_called()
                    elif cls is OgreDefendingState:
                        self.assert_decision(
                            cls(),
                            context,
                            player,
                            "Defending -> Attacking",
                            OgreAttackingState,
                        )
                    else:
                        self.assert_decision(
                            cls(),
                            context,
                            player,
                            "Attacking -> Moving Towards Player",
                            move=True,
                        )

    def test_nonpositive_maximum_health(self):
        for maximum in (0, -1):
            for cls in (OgreDefendingState, OgreAttackingState, RagingState):
                with self.subTest(maximum=maximum, state=cls):
                    context, player = self.make_context(maximum=maximum, present=False)
                    if cls is RagingState:
                        self.assert_decision(cls(), context, player, "Raging")
                    else:
                        self.assert_decision(
                            cls(),
                            context,
                            player,
                            cls().get_name() + " -> Raging",
                            RagingState,
                        )

    def test_defending_detection_boundaries(self):
        for distance in (
            None,
            0,
            1,
            DETECTION_RANGE - 1,
            DETECTION_RANGE,
            DETECTION_RANGE + 1,
            100,
        ):
            with self.subTest(distance=distance):
                context, player = self.make_context(distance=distance)
                detected = distance is not None and distance <= DETECTION_RANGE
                self.assert_decision(
                    OgreDefendingState(),
                    context,
                    player,
                    "Defending -> Attacking" if detected else "Defending",
                    OgreAttackingState if detected else None,
                )

    def test_missing_player(self):
        for cls, hp, message, transition in [
            (OgreDefendingState, 100, "Defending", None),
            (OgreAttackingState, 100, "Attacking -> Defending", OgreDefendingState),
            (RagingState, 49, "Raging", None),
        ]:
            with self.subTest(state=cls):
                context, player = self.make_context(health=hp, present=False)
                self.assert_decision(cls(), context, player, message, transition)
                context.get_distance_to_player.assert_not_called()

    def test_low_health_overrides_attack_and_missing_player(self):
        for cls in (OgreDefendingState, OgreAttackingState):
            for present in (True, False):
                with self.subTest(state=cls, present=present):
                    context, player = self.make_context(
                        health=49, present=present, attack=True
                    )
                    self.assert_decision(
                        cls(),
                        context,
                        player,
                        cls().get_name() + " -> Raging",
                        RagingState,
                    )

    def test_attacking_decision_matrix(self):
        for distance in (None, 1, 8, 9, 100):
            for attack in (True, False):
                for move in (True, False):
                    with self.subTest(distance=distance, attack=attack, move=move):
                        context, player = self.make_context(
                            distance=distance, attack=attack, move=move
                        )
                        if attack:
                            self.assert_decision(
                                OgreAttackingState(),
                                context,
                                player,
                                "Attacking -> Attack Made",
                                attack=True,
                            )
                        elif distance is None or distance > DETECTION_RANGE:
                            self.assert_decision(
                                OgreAttackingState(),
                                context,
                                player,
                                "Attacking -> Defending",
                                OgreDefendingState,
                            )
                        else:
                            self.assert_decision(
                                OgreAttackingState(),
                                context,
                                player,
                                (
                                    "Attacking -> Moving Towards Player"
                                    if move
                                    else "Attacking"
                                ),
                                move=True,
                            )

    def test_raging_decision_matrix(self):
        for distance in (None, 1, 8, 9, 100):
            for attack in (True, False):
                for move in (True, False):
                    with self.subTest(distance=distance, attack=attack, move=move):
                        context, player = self.make_context(
                            health=49, distance=distance, attack=attack, move=move
                        )
                        if attack:
                            self.assert_decision(
                                RagingState(),
                                context,
                                player,
                                "Raging -> Attack Made",
                                attack=True,
                            )
                        elif distance is None:
                            self.assert_decision(
                                RagingState(), context, player, "Raging"
                            )
                        else:
                            self.assert_decision(
                                RagingState(),
                                context,
                                player,
                                "Raging -> Moving Towards Player" if move else "Raging",
                                move=True,
                            )

    def test_rage_recovery_boundaries(self):
        for hp in (0, 25, 49.99, 50, 50.01, 100):
            for present in (True, False):
                with self.subTest(hp=hp, present=present):
                    context, player = self.make_context(
                        health=hp, present=present, attack=True
                    )
                    if hp >= 50:
                        self.assert_decision(
                            RagingState(),
                            context,
                            player,
                            "Raging -> Attacking",
                            OgreAttackingState,
                        )
                        context.get_nearest_player.assert_not_called()
                    else:
                        self.assert_decision(
                            RagingState(),
                            context,
                            player,
                            "Raging -> Attack Made" if present else "Raging",
                            attack=present,
                        )

    def test_enter_buff_and_recalculate(self):
        for game in (None, object()):
            for existing in (False, True):
                with self.subTest(game=game, existing=existing):
                    context = MagicMock()
                    entity = context.get_entity.return_value
                    context.get_game_state.return_value = game
                    entity.get_info.return_value.temp_buffs = (
                        [RAGING_BUFF] if existing else []
                    )
                    RagingState().enter(context)
                    if existing:
                        entity.add_temp_buff.assert_not_called()
                    else:
                        entity.add_temp_buff.assert_called_once_with(RAGING_BUFF)
                        buff = entity.add_temp_buff.call_args.args[0]
                        self.assertIsNot(buff, RAGING_BUFF)
                        self.assertIsNot(
                            buff["Effects"]["Percent_modifiers"],
                            RAGING_BUFF["Effects"]["Percent_modifiers"],
                        )
                    if game is None:
                        entity.update_stats.assert_not_called()
                    else:
                        entity.update_stats.assert_called_once_with(game)

    def test_exit_removes_buff_and_recalculates(self):
        for game in (None, object()):
            with self.subTest(game=game):
                context = MagicMock()
                context.get_game_state.return_value = game
                entity = context.get_entity.return_value
                RagingState().exit(context)
                entity.remove_temp_buffs.assert_called_once_with(["Raging"])
                if game is None:
                    entity.update_stats.assert_not_called()
                else:
                    entity.update_stats.assert_called_once_with(game)

    def test_real_rage_lifecycle(self):
        game, ogre, manager = self.make_world()
        base = ogre.get_info().attack
        base_speed = ogre.get_info().speed
        hp = ogre.get_info().health
        manager.transition_to(RagingState())
        self.assertAlmostEqual(ogre.get_info().attack, base * 1.25)
        self.assertEqual(ogre.get_info().speed, base_speed + 3)
        self.assertEqual(ogre.get_info().health, hp)
        self.assertEqual(len(self.rage_buffs(ogre)), 1)
        RagingState().enter(manager)
        self.assertEqual(len(self.rage_buffs(ogre)), 1)
        self.assertAlmostEqual(ogre.get_info().attack, base * 1.25)
        self.assertEqual(ogre.get_info().speed, base_speed + 3)
        for _ in range(10):
            ogre.process_tick_on_entity()
            self.assertEqual(self.rage_buffs(ogre)[0]["Turns"], -1)
        manager.transition_to(OgreAttackingState())
        self.assertEqual(self.rage_buffs(ogre), [])
        self.assertEqual(ogre.get_info().attack, base)
        self.assertEqual(ogre.get_info().health, hp)
        self.assertEqual(ogre.get_info().speed, base_speed)

    def test_real_exit_preserves_unrelated_buff(self):
        game, ogre, manager = self.make_world()
        ogre.add_temp_buff(
            {
                "Name": "Other",
                "Effects": {"Flat_modifiers": {"Attack": 2}, "Percent_modifiers": {}},
                "Turns": -1,
            }
        )
        ogre.update_stats(game)
        base = ogre.get_info().attack
        manager.transition_to(RagingState())
        manager.transition_to(OgreDefendingState())
        self.assertEqual(ogre.get_info().attack, base)
        self.assertEqual(
            [dict(b)["Name"] for b in ogre.get_info().temp_buffs], ["Other"]
        )

    def test_rage_buff_instances_independent(self):
        original = deepcopy(RAGING_BUFF)
        _, first, manager1 = self.make_world()
        _, second, manager2 = self.make_world()
        manager1.transition_to(RagingState())
        manager2.transition_to(RagingState())
        manager1.transition_to(OgreDefendingState())
        self.assertEqual(self.rage_buffs(first), [])
        self.assertEqual(len(self.rage_buffs(second)), 1)
        self.assertEqual(RAGING_BUFF, original)


if __name__ == "__main__":
    unittest.main()

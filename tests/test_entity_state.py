"""
Author: Tony Pescatore
Major:  Computer Science
Creation Date: November 11, 2026
Due Date: Multiple Due Dates
Course: CPSC 520
Professor: Dr. Schwesinger
Assignment: Text Based RPG
Filename: test_entity_state.py
Purpose: Utilizes unittest to test all of the classes and methods in entity_state.py file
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
from types import SimpleNamespace
from unittest.mock import MagicMock
from domain_library import AttackTypes, MELEE_RANGE, RANGED_RANGE
from entity_state import (
    EntityState,
    DefendingState,
    AttackingState,
    FleeingState,
    DETECTION_RANGE,
)


# Test Entity State
class TestEntityState(unittest.TestCase):

    # Test Abstract Entity State
    def test_entity_state_is_abstract(self):
        with self.assertRaises(TypeError):
            EntityState()

    # Test Abstract Methods Must Be Implemented
    def test_entity_state_requires_all_methods(self):
        class IncompleteState(EntityState):
            def enter(self, context):
                pass

        with self.assertRaises(TypeError):
            IncompleteState()


# Test Defending State
class TestDefendingState(unittest.TestCase):

    def setUp(self):
        self.state = DefendingState()
        self.context = MagicMock()

        self.entity_info = SimpleNamespace(
            e_type="Goblin",
            health=100,
            max_health=100,
            position=[2, 2],
        )

        self.context.get_entity_info.return_value = self.entity_info

        self.player = SimpleNamespace(
            id=1,
            position=[4, 2],
        )

        self.context.get_nearest_player.return_value = self.player
        self.context.get_distance_to_player.return_value = 2

    # Test State Name
    def test_get_name(self):
        self.assertEqual(self.state.get_name(), "Defending")

    # Test Enter And Exit
    def test_enter_exit(self):
        self.assertIsNone(self.state.enter(self.context))
        self.assertIsNone(self.state.exit(self.context))

    # Test Player Within Detection Range
    def test_player_detected(self):
        result = self.state.update(self.context)

        self.assertEqual(result, "Defending -> Attacking")

        self.context.transition_to.assert_called_once()

        new_state = self.context.transition_to.call_args.args[0]
        self.assertIsInstance(new_state, AttackingState)

    # Test Player At Detection Boundary
    def test_player_at_detection_range(self):
        self.context.get_distance_to_player.return_value = DETECTION_RANGE

        result = self.state.update(self.context)

        self.assertEqual(result, "Defending -> Attacking")
        self.context.transition_to.assert_called_once()

    # Test Player Outside Detection Range
    def test_player_outside_detection_range(self):
        self.context.get_distance_to_player.return_value = DETECTION_RANGE + 1

        result = self.state.update(self.context)

        self.assertEqual(result, "Defending")
        self.context.transition_to.assert_not_called()

    # Test No Player Found
    def test_no_player(self):
        self.context.get_nearest_player.return_value = None

        result = self.state.update(self.context)

        self.assertEqual(result, "Defending")
        self.context.get_distance_to_player.assert_not_called()
        self.context.transition_to.assert_not_called()

    # Test Unreachable Player
    def test_unreachable_player(self):
        self.context.get_distance_to_player.return_value = None

        result = self.state.update(self.context)

        self.assertEqual(result, "Defending")
        self.context.transition_to.assert_not_called()


# Test Attacking State
class TestAttackingState(unittest.TestCase):

    def setUp(self):
        self.state = AttackingState()
        self.context = MagicMock()

        self.entity_info = SimpleNamespace(
            e_type="Goblin",
            health=100,
            max_health=100,
            position=[2, 2],
            attack_type=AttackTypes.MELEE,
        )

        self.player = SimpleNamespace(
            id=1,
            position=[4, 2],
        )

        self.context.get_entity_info.return_value = self.entity_info
        self.context.get_nearest_player.return_value = self.player
        self.context.get_distance_to_player.return_value = 2
        self.context.move_toward_target.return_value = True
        self.context.is_target_within_attack_range.return_value = False

    # Test State Name
    def test_get_name(self):
        self.assertEqual(self.state.get_name(), "Attacking")

    # Test Enter And Exit
    def test_enter_exit(self):
        self.assertIsNone(self.state.enter(self.context))
        self.assertIsNone(self.state.exit(self.context))

    # Test Low Health Causes Fleeing
    def test_low_health_transitions_to_fleeing(self):
        self.entity_info.health = 20

        result = self.state.update(self.context)

        self.assertEqual(result, "Attacking -> Fleeing")

        self.context.transition_to.assert_called_once()
        new_state = self.context.transition_to.call_args.args[0]
        self.assertIsInstance(new_state, FleeingState)

        self.context.attack_target.assert_not_called()
        self.context.move_toward_target.assert_not_called()

    # Test Health Exactly At Flee Threshold
    def test_health_at_flee_threshold(self):
        self.entity_info.health = 25

        result = self.state.update(self.context)

        self.assertNotEqual(result, "Attacking -> Fleeing")
        self.context.transition_to.assert_not_called()

    # Test Health Just Below Flee Threshold
    def test_health_below_flee_threshold(self):
        self.entity_info.health = 24

        result = self.state.update(self.context)

        self.assertEqual(result, "Attacking -> Fleeing")

    # Test Zero Maximum Health
    def test_zero_max_health(self):
        self.entity_info.max_health = 0

        result = self.state.update(self.context)

        self.assertEqual(result, "Attacking -> Fleeing")
        self.context.transition_to.assert_called_once()

    # Test No Player Found
    def test_no_player(self):
        self.context.get_nearest_player.return_value = None

        result = self.state.update(self.context)

        self.assertEqual(result, "Attacking -> Defending")

        new_state = self.context.transition_to.call_args.args[0]
        self.assertIsInstance(new_state, DefendingState)

    # Test Melee Attack
    def test_melee_attack(self):
        self.player.position = [2 + MELEE_RANGE, 2]
        self.context.is_target_within_attack_range.return_value = True

        result = self.state.update(self.context)

        self.assertEqual(result, "Attacking -> Attack Made")
        self.context.attack_target.assert_called_once_with(1)
        self.context.move_toward_target.assert_not_called()

    # Test Ranged Attack
    def test_ranged_attack(self):
        self.entity_info.attack_type = AttackTypes.RANGED
        self.player.position = [2 + RANGED_RANGE, 2]
        self.context.is_target_within_attack_range.return_value = True

        result = self.state.update(self.context)

        self.assertEqual(result, "Attacking -> Attack Made")
        self.context.attack_target.assert_called_once_with(1)

    # Test Ranged Attack Outside Range
    def test_ranged_attack_outside_range(self):
        self.entity_info.attack_type = AttackTypes.RANGED
        self.player.position = [2 + RANGED_RANGE + 1, 2]

        self.context.get_distance_to_player.return_value = RANGED_RANGE + 1

        result = self.state.update(self.context)

        self.assertEqual(result, "Attacking -> Moving Towards Player")
        self.context.attack_target.assert_not_called()
        self.context.move_toward_target.assert_called_once_with(self.player)

    # Test Movement Toward Player
    def test_move_toward_player(self):
        result = self.state.update(self.context)

        self.assertEqual(result, "Attacking -> Moving Towards Player")
        self.context.move_toward_target.assert_called_once_with(self.player)
        self.context.attack_target.assert_not_called()

    # Test Movement Failure
    def test_movement_fails(self):
        self.context.move_toward_target.return_value = False

        result = self.state.update(self.context)

        self.assertEqual(result, "Attacking")
        self.context.move_toward_target.assert_called_once_with(self.player)

    # Test Player Outside Detection Range
    def test_player_outside_detection_range(self):
        self.player.position = [DETECTION_RANGE + 3, 2]
        self.context.get_distance_to_player.return_value = DETECTION_RANGE + 1

        result = self.state.update(self.context)

        self.assertEqual(result, "Attacking -> Defending")

        new_state = self.context.transition_to.call_args.args[0]
        self.assertIsInstance(new_state, DefendingState)

        self.context.attack_target.assert_not_called()
        self.context.move_toward_target.assert_not_called()

    # Test Unreachable Player
    def test_unreachable_player(self):
        self.context.get_distance_to_player.return_value = None

        result = self.state.update(self.context)

        self.assertEqual(result, "Attacking -> Defending")

        new_state = self.context.transition_to.call_args.args[0]
        self.assertIsInstance(new_state, DefendingState)

    # Test Movement At Detection Boundary
    def test_move_at_detection_boundary(self):
        self.player.position = [2 + DETECTION_RANGE, 2]
        self.context.get_distance_to_player.return_value = DETECTION_RANGE

        result = self.state.update(self.context)

        self.assertEqual(result, "Attacking -> Moving Towards Player")
        self.context.transition_to.assert_not_called()


# Test Fleeing State
class TestFleeingState(unittest.TestCase):

    def setUp(self):
        self.state = FleeingState()
        self.context = MagicMock()

        self.entity_info = SimpleNamespace(
            health=20,
            max_health=100,
            position=[2, 2],
        )

        self.player = SimpleNamespace(
            id=1,
            position=[3, 2],
        )

        self.context.get_entity_info.return_value = self.entity_info
        self.context.get_nearest_player.return_value = self.player
        self.context.get_distance_to_player.return_value = 1
        self.context.move_away_from_target.return_value = True

    # Test State Name
    def test_get_name(self):
        self.assertEqual(self.state.get_name(), "Fleeing")

    # Test Enter And Exit
    def test_enter_exit(self):
        self.assertIsNone(self.state.enter(self.context))
        self.assertIsNone(self.state.exit(self.context))

    # Test Fleeing From Player
    def test_flee_from_player(self):
        result = self.state.update(self.context)

        self.assertEqual(result, "Fleeing -> Attacking")
        self.context.move_away_from_target.assert_called_once_with(self.player)
        self.assertIsInstance(
            self.context.transition_to.call_args.args[0], AttackingState
        )

    # Test Failed Flee Movement
    def test_flee_movement_fails(self):
        self.context.move_away_from_target.return_value = False

        result = self.state.update(self.context)

        self.assertEqual(result, "Fleeing -> Attacking")
        self.context.move_away_from_target.assert_called_once_with(self.player)

    # Test No Player Found
    def test_no_player(self):
        self.context.get_nearest_player.return_value = None

        result = self.state.update(self.context)

        self.assertEqual(result, "Fleeing -> Defending")
        self.context.move_away_from_target.assert_not_called()
        self.assertIsInstance(
            self.context.transition_to.call_args.args[0], DefendingState
        )

    # Test Recovered Health With No Player
    def test_recovered_no_player(self):
        self.entity_info.health = 50
        self.context.get_nearest_player.return_value = None

        result = self.state.update(self.context)

        self.assertEqual(result, "Fleeing -> Defending")

        new_state = self.context.transition_to.call_args.args[0]
        self.assertIsInstance(new_state, DefendingState)

    # Test Recovered Health With Distant Player
    def test_recovered_player_outside_range(self):
        self.entity_info.health = 50
        self.context.get_distance_to_player.return_value = DETECTION_RANGE + 1

        result = self.state.update(self.context)

        self.assertEqual(result, "Fleeing -> Defending")

        new_state = self.context.transition_to.call_args.args[0]
        self.assertIsInstance(new_state, DefendingState)

        self.context.move_away_from_target.assert_not_called()

    # Test Recovered Health With Unreachable Player
    def test_recovered_unreachable_player(self):
        self.entity_info.health = 50
        self.context.get_distance_to_player.return_value = None

        result = self.state.update(self.context)

        self.assertEqual(result, "Fleeing -> Defending")

        new_state = self.context.transition_to.call_args.args[0]
        self.assertIsInstance(new_state, DefendingState)

    # Test Recovered Health With Nearby Player
    def test_recovered_nearby_player(self):
        self.entity_info.health = 50

        result = self.state.update(self.context)

        self.assertEqual(result, "Fleeing -> Attacking")
        self.assertIsInstance(
            self.context.transition_to.call_args.args[0], AttackingState
        )
        self.context.move_away_from_target.assert_called_once_with(self.player)

    # Test Health Below Recovery Threshold
    def test_health_below_recovery_threshold(self):
        self.entity_info.health = 49
        self.context.get_distance_to_player.return_value = DETECTION_RANGE + 1

        result = self.state.update(self.context)

        self.assertEqual(result, "Fleeing -> Attacking")
        self.assertIsInstance(
            self.context.transition_to.call_args.args[0], AttackingState
        )
        self.context.move_away_from_target.assert_called_once_with(self.player)

    # Test Zero Maximum Health
    def test_zero_max_health(self):
        self.entity_info.max_health = 0

        result = self.state.update(self.context)

        self.assertEqual(result, "Fleeing -> Attacking")
        self.assertIsInstance(
            self.context.transition_to.call_args.args[0], AttackingState
        )

    # Test Recovered At Detection Boundary
    def test_recovered_at_detection_boundary(self):
        self.entity_info.health = 50
        self.context.get_distance_to_player.return_value = DETECTION_RANGE

        result = self.state.update(self.context)

        self.assertEqual(result, "Fleeing -> Attacking")
        self.assertIsInstance(
            self.context.transition_to.call_args.args[0], AttackingState
        )


# Test state decisions and action exclusivity
class TestStateBoundaries(unittest.TestCase):
    def make_context(
        self,
        health=100,
        maximum=100,
        distance=2,
        player_present=True,
        attack_range=False,
        movement=True,
    ):
        context = MagicMock()
        player = SimpleNamespace(id=1, position=(4, 2))
        context.get_entity_info.return_value = SimpleNamespace(
            health=health, max_health=maximum, e_type="Goblin"
        )
        context.get_nearest_player.return_value = player if player_present else None
        context.get_distance_to_player.return_value = distance
        context.is_target_within_attack_range.return_value = attack_range
        context.move_toward_target.return_value = movement
        context.move_away_from_target.return_value = movement
        return context, player

    def assert_transition(self, context, expected):
        context.transition_to.assert_called_once()
        self.assertIs(type(context.transition_to.call_args.args[0]), expected)
        context.attack_target.assert_not_called()
        context.move_toward_target.assert_not_called()
        context.move_away_from_target.assert_not_called()

    def test_defending_detection_boundaries(self):
        for distance in (None, 0, 1, 7, 8, 9, 100):
            with self.subTest(distance=distance):
                context, _ = self.make_context(distance=distance)
                detected = distance is not None and distance <= 8
                self.assertEqual(
                    DefendingState().update(context),
                    "Defending -> Attacking" if detected else "Defending",
                )
                if detected:
                    self.assert_transition(context, AttackingState)
                else:
                    context.transition_to.assert_not_called()
                context.attack_target.assert_not_called()
                context.move_toward_target.assert_not_called()
                context.move_away_from_target.assert_not_called()

    def test_low_health_defending_does_not_use_ogre_rules(self):
        for health in (0, 1, 24, 25, 49, 50):
            with self.subTest(health=health):
                context, _ = self.make_context(health=health)
                self.assertEqual(
                    DefendingState().update(context), "Defending -> Attacking"
                )
                self.assert_transition(context, AttackingState)

    def test_flee_threshold_fractional_health(self):
        for health in (0, 24.99, 25, 25.01, 100):
            with self.subTest(health=health):
                context, _ = self.make_context(health=health, attack_range=True)
                result = AttackingState().update(context)
                if health < 25:
                    self.assertEqual(result, "Attacking -> Fleeing")
                    self.assert_transition(context, FleeingState)
                    context.get_nearest_player.assert_not_called()
                else:
                    self.assertEqual(result, "Attacking -> Attack Made")
                    context.attack_target.assert_called_once_with(1)
                    context.transition_to.assert_not_called()
                    context.move_toward_target.assert_not_called()

    def test_attack_range_takes_priority_over_movement_distance(self):
        for distance in (None, 1, 8, 9):
            with self.subTest(distance=distance):
                context, player = self.make_context(
                    distance=distance, attack_range=True
                )
                self.assertEqual(
                    AttackingState().update(context), "Attacking -> Attack Made"
                )
                context.is_target_within_attack_range.assert_called_once_with(player)
                context.attack_target.assert_called_once_with(player.id)
                context.transition_to.assert_not_called()
                context.move_toward_target.assert_not_called()

    def test_attacking_movement_decision_matrix(self):
        for distance in (None, 1, 8, 9):
            for movement in (True, False):
                with self.subTest(distance=distance, movement=movement):
                    context, player = self.make_context(
                        distance=distance, movement=movement
                    )
                    result = AttackingState().update(context)
                    if distance is None or distance > 8:
                        self.assertEqual(result, "Attacking -> Defending")
                        self.assert_transition(context, DefendingState)
                    else:
                        self.assertEqual(
                            result,
                            (
                                "Attacking -> Moving Towards Player"
                                if movement
                                else "Attacking"
                            ),
                        )
                        context.move_toward_target.assert_called_once_with(player)
                        context.transition_to.assert_not_called()
                    context.attack_target.assert_not_called()
                    context.move_away_from_target.assert_not_called()

    def test_fleeing_recovery_decision_matrix(self):
        for health in (0, 49.99, 50, 50.01, 100):
            for present, distance in (
                (False, None),
                (True, None),
                (True, 1),
                (True, 8),
                (True, 9),
            ):
                for movement in (True, False):
                    with self.subTest(
                        health=health,
                        present=present,
                        distance=distance,
                        movement=movement,
                    ):
                        context, player = self.make_context(
                            health=health,
                            player_present=present,
                            distance=distance,
                            movement=movement,
                        )
                        recovered = health >= 50 and (
                            not present or distance is None or distance > 8
                        )
                        result = FleeingState().update(context)
                        if recovered or not present:
                            self.assertEqual(result, "Fleeing -> Defending")
                            self.assert_transition(context, DefendingState)
                        else:
                            self.assertEqual(result, "Fleeing -> Attacking")
                            self.assertIsInstance(
                                context.transition_to.call_args.args[0], AttackingState
                            )
                            context.set_retreat_available.assert_called_once_with(False)
                            if present:
                                context.move_away_from_target.assert_called_once_with(
                                    player
                                )
                            else:
                                context.move_away_from_target.assert_not_called()
                        context.attack_target.assert_not_called()
                        context.move_toward_target.assert_not_called()

    def test_nonpositive_maximum_health(self):
        for maximum in (0, -1):
            with self.subTest(maximum=maximum):
                context, _ = self.make_context(maximum=maximum)
                self.assertEqual(
                    AttackingState().update(context), "Attacking -> Fleeing"
                )
                self.assert_transition(context, FleeingState)
                context, player = self.make_context(maximum=maximum)
                self.assertEqual(FleeingState().update(context), "Fleeing -> Attacking")
                context.move_away_from_target.assert_called_once_with(player)
                self.assertIsInstance(
                    context.transition_to.call_args.args[0], AttackingState
                )

    def test_lifecycle_hooks_do_not_perform_actions(self):
        for state in (DefendingState(), AttackingState(), FleeingState()):
            with self.subTest(state=state.get_name()):
                context, _ = self.make_context()
                self.assertIsNone(state.enter(context))
                self.assertIsNone(state.exit(context))
                self.assertEqual(context.mock_calls, [])


if __name__ == "__main__":
    unittest.main()

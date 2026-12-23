"""
Author: Tony Pescatore
Major: Computer Science
Creation Date: December 18, 2026
Filename: test_multiplayer_combat.py
Purpose: Utilizes unittest to test multiplayer combat, spellcasting, validation, and synchronization.
"""

# Imports
import io
import threading
import time
import unittest
from contextlib import redirect_stdout
from unittest.mock import Mock, patch
from commands import AttackCommand, CastSpellCommand, CommandManager
from dungeons.dungeon_population_manager import DungeonPopulationManager
from multiplayer import MultiplayerGame, Session
from ui import MultiplayerUI


def get_entity(snapshot, entity_id):
    return next(entity for entity in snapshot["entities"] if entity["id"] == entity_id)


def attack_request(target_id, turn_number=1, **kwargs):
    return {
        "type": "game_command",
        "command": "attack",
        "target_id": target_id,
        "turn_number": turn_number,
        **kwargs,
    }


def cast_request(target_id, spell_name, turn_number=1, **kwargs):
    return {
        "type": "game_command",
        "command": "cast",
        "target_id": target_id,
        "spell_name": spell_name,
        "turn_number": turn_number,
        **kwargs,
    }


def populate_test_floor(manager, state):
    # Replace random population with a predictable combat layout.
    width, height = state.get_grid_dimensions()
    for x in range(1, width - 1):
        for y in range(1, height - 1):
            state.set_game_grid_tile(x, y, "Floor")

    # Stage players on free tiles before moving them to their test positions.
    player_ids = state.get_player_ids()
    for player_id in player_ids:
        position = next(
            (2, y) for y in range(2, 9) if not state.is_grid_tile_occupied(2, y)
        )
        state.move_entity(player_id, *position)

    state.move_entity(player_ids[0], 5, 5)
    state.move_entity(player_ids[1], 5, 6)
    state.spawn_entity(6, 5, "goblin")
    state.spawn_entity(5, 9, "skeleton")
    state.spawn_entity(15, 15, "ogre")


def find_enemy(snapshot, enemy_type):
    return next(
        entity["id"] for entity in snapshot["entities"] if entity["type"] == enemy_type
    )


class TestMultiplayerCombat(unittest.TestCase):

    def setUp(self):
        with patch.object(
            DungeonPopulationManager, "populate_floor", populate_test_floor
        ):
            self.game = MultiplayerGame(
                25,
                25,
                [
                    {"player_id": 1, "player_name": "Tony", "player_class": "Warrior"},
                    {"player_id": 12, "player_name": "Alex", "player_class": "Mage"},
                ],
            )
        self.state = self.game._MultiplayerGame__game_state
        snapshot = self.game.get_snapshot()
        self.goblin = find_enemy(snapshot, "goblin")
        self.skeleton = find_enemy(snapshot, "skeleton")
        self.ogre = find_enemy(snapshot, "ogre")

    def assert_rejected(self, player_id, message, error):
        before = self.game.get_snapshot()
        with self.assertRaisesRegex(ValueError, error):
            self.game.execute_game_command(player_id, message)
        self.assertEqual(self.game.get_snapshot(), before)

    def attack(self, player_id=1, target_id=None, turn=1):
        if target_id is None:
            target_id = self.goblin
        self.game.execute_game_command(player_id, attack_request(target_id, turn))

    def cast(self, spell, target_id=None, turn=1):
        if target_id is None:
            target_id = self.goblin
        self.game.execute_game_command(12, cast_request(target_id, spell, turn))

    def test_attack_uses_command_pattern_and_existing_damage(self):
        before = self.game.get_snapshot()
        enemy = get_entity(before, self.goblin)
        player = get_entity(before, 1)
        commands = []
        original = CommandManager.execute_command

        def record(manager, command):
            commands.append(command)
            original(manager, command)

        with patch.object(CommandManager, "execute_command", record):
            self.attack()

        after = self.game.get_snapshot()
        expected = max(1, player["attack"] - enemy["defence"])
        self.assertEqual(
            get_entity(after, self.goblin)["health"], max(0, enemy["health"] - expected)
        )
        self.assertEqual(len(commands), 1)
        self.assertIsInstance(commands[0], AttackCommand)
        self.assertEqual(
            self.game._MultiplayerGame__command_manager.get_history_info(), (0, 0)
        )
        self.assertEqual(after["acted_player_ids"], [1])
        self.assertEqual(after["turn_number"], 1)
        self.assertEqual(after["revision"], before["revision"] + 1)
        self.assertIn("attacked", after["action_log"][-1][1])

    def test_attack_kills_enemy_once_and_rejects_dead_target(self):
        self.state.update_single_entity_stat(self.goblin, "Health", 1)
        self.attack()
        after = self.game.get_snapshot()
        self.assertFalse(get_entity(after, self.goblin)["alive"])
        self.assertEqual(self.state.get_enemies_defeated(), 1)
        self.assertIn("was defeated", after["action_log"][-1][1])
        self.assert_rejected(12, cast_request(self.goblin, "Fireball"), "dead")
        self.assertEqual(self.state.get_enemies_defeated(), 1)

    def test_attack_rejects_party_and_self(self):
        for target in (1, 12):
            self.assert_rejected(1, attack_request(target), "party member")

    def test_attack_rejects_out_of_range(self):
        self.assert_rejected(1, attack_request(self.skeleton), "attack range")
        self.assert_rejected(1, attack_request(self.ogre), "attack range")

    def test_invalid_target_ids(self):
        for target in (0, -1, True, 1.0, None, "13", [], {}):
            with self.subTest(target=target):
                self.assert_rejected(1, attack_request(target), "positive integer")
                self.assert_rejected(
                    12, cast_request(target, "Fireball"), "positive integer"
                )

    def test_unknown_target(self):
        self.assert_rejected(1, attack_request(9999), "does not exist")
        self.assert_rejected(12, cast_request(9999, "Fireball"), "does not exist")

    def test_attack_and_cast_reject_spoofed_actor(self):
        self.assert_rejected(
            1, attack_request(self.goblin, attacker_id=12), "Invalid attack command"
        )
        self.assert_rejected(
            12, cast_request(self.goblin, "Heal", caster_id=1), "Invalid cast command"
        )

    def test_missing_fields_rejected(self):
        request = attack_request(self.goblin)
        del request["target_id"]
        self.assert_rejected(1, request, "Invalid attack command")
        request = cast_request(self.goblin, "Fireball")
        del request["spell_name"]
        self.assert_rejected(12, request, "Invalid cast command")

    def test_fireball_uses_existing_command_and_mana(self):
        before = self.game.get_snapshot()
        enemy = get_entity(before, self.goblin)
        mage = get_entity(before, 12)
        commands = []
        original = CommandManager.execute_command

        def record(manager, command):
            commands.append(command)
            original(manager, command)

        with patch.object(CommandManager, "execute_command", record):
            self.cast("fIrEbAlL")

        spell = self.state.get_spell_info("fireball")
        expected = max(
            1, mage["spell_power"] * spell.spell_power_modifier - enemy["defence"]
        )
        after = self.game.get_snapshot()
        self.assertAlmostEqual(
            get_entity(after, self.goblin)["health"], max(0, enemy["health"] - expected)
        )
        self.assertEqual(get_entity(after, 12)["mana"], mage["mana"] - spell.mana_cost)
        self.assertEqual(len(commands), 1)
        self.assertIsInstance(commands[0], CastSpellCommand)
        self.assertEqual(
            self.game._MultiplayerGame__command_manager.get_history_info(), (0, 0)
        )
        self.assertEqual(after["acted_player_ids"], [12])
        self.assertIn("cast Fireball", after["action_log"][-1][1])

    def test_frostbolt_applies_debuff(self):
        before = self.game.get_snapshot()
        self.cast("Frostbolt")
        after = self.game.get_snapshot()
        self.assertIn("Frostbolt", get_entity(after, self.goblin)["buffs"])
        self.assertLess(
            get_entity(after, self.goblin)["speed"],
            get_entity(before, self.goblin)["speed"],
        )

    def test_heal_teammate_caps_health(self):
        target = get_entity(self.game.get_snapshot(), 1)
        self.state.update_single_entity_stat(1, "Health", target["max_health"] - 5)
        self.cast("Heal", 1)
        after = self.game.get_snapshot()
        self.assertEqual(get_entity(after, 1)["health"], target["max_health"])
        self.assertEqual(get_entity(after, 12)["mana"], 70)

    def test_heal_self(self):
        self.state.update_single_entity_stat(12, "Health", 10)
        self.cast("Heal", 12)
        self.assertGreater(get_entity(self.game.get_snapshot(), 12)["health"], 10)

    def test_no_friendly_fire_from_offensive_spells(self):
        for spell in ("Fireball", "Frostbolt"):
            for target in (1, 12):
                self.assert_rejected(12, cast_request(target, spell), "Invalid target")

    def test_heal_cannot_target_enemy(self):
        self.assert_rejected(12, cast_request(self.goblin, "Heal"), "Invalid target")

    def test_dead_teammate_cannot_be_healed(self):
        self.state.update_single_entity_stat(1, "Health", 0)
        self.assert_rejected(12, cast_request(1, "Heal"), "dead")

    def test_warrior_cannot_cast(self):
        self.assert_rejected(1, cast_request(self.goblin, "Fireball"), "Only Mages")

    def test_unknown_or_invalid_spell(self):
        for name in ("", "not-a-spell", None, True, [], {}):
            self.assert_rejected(
                12, cast_request(self.goblin, name), "Spell does not exist"
            )

    def test_insufficient_mana(self):
        self.state.update_single_entity_stat(12, "Mana", 24)
        self.assert_rejected(
            12, cast_request(self.goblin, "Fireball"), "Not enough mana"
        )
        self.assertEqual(
            get_entity(self.game.get_snapshot(), 12)["available_spells"]["Fireball"][
                "targets"
            ],
            [],
        )

    def test_exact_mana_cost_is_allowed(self):
        self.state.update_single_entity_stat(12, "Mana", 25)
        self.cast("Fireball")
        self.assertEqual(get_entity(self.game.get_snapshot(), 12)["mana"], 0)

    def test_spell_range_and_obstacles(self):
        self.assert_rejected(12, cast_request(self.ogre, "Fireball"), "spell range")
        # A wall barrier makes the otherwise-close goblin unreachable in spell range.
        self.state.set_game_grid_tile(6, 6, "Wall")
        self.state.set_game_grid_tile(5, 5, "Wall")
        self.state.set_game_grid_tile(6, 4, "Wall")
        self.state.set_game_grid_tile(7, 5, "Wall")
        self.assert_rejected(12, cast_request(self.goblin, "Fireball"), "spell range")

    def test_heal_out_of_range(self):
        self.state.move_entity(1, 10, 10)
        self.assert_rejected(12, cast_request(1, "Heal"), "spell range")

    def test_combat_and_wait_share_action_limit(self):
        self.attack()
        self.assert_rejected(1, attack_request(self.goblin), "already acted")
        self.cast("Frostbolt")
        after = self.game.get_snapshot()
        self.assertEqual(after["turn_number"], 2)
        self.assertEqual(after["acted_player_ids"], [])
        self.assert_rejected(
            12, cast_request(self.goblin, "Fireball"), "Turn has changed"
        )

    def test_invalid_attack_does_not_consume_action(self):
        self.assert_rejected(1, attack_request(self.ogre), "attack range")
        self.attack()
        self.assertEqual(self.game.get_snapshot()["acted_player_ids"], [1])

    def test_target_options_match_server_rules(self):
        snapshot = self.game.get_snapshot()
        warrior, mage = get_entity(snapshot, 1), get_entity(snapshot, 12)
        self.assertEqual(warrior["available_attacks"], [self.goblin])
        self.assertEqual(warrior["available_spells"], {})
        self.assertEqual(mage["available_spells"]["Heal"]["targets"], [1, 12])
        self.assertEqual(
            mage["available_spells"]["Fireball"]["targets"],
            [self.goblin, self.skeleton],
        )
        self.attack()
        warrior = get_entity(self.game.get_snapshot(), 1)
        self.assertEqual(warrior["available_attacks"], [])
        self.assertEqual(warrior["available_spells"], {})

    def test_defeated_enemy_removed_on_existing_timer(self):
        self.state.update_single_entity_stat(self.goblin, "Health", 1)
        self.attack()
        for turn in range(1, 4):
            if turn != 1:
                self.game.execute_game_command(
                    1, {"type": "game_command", "command": "wait", "turn_number": turn}
                )
            self.game.execute_game_command(
                12, {"type": "game_command", "command": "wait", "turn_number": turn}
            )
        snapshot = self.game.get_snapshot()
        self.assertNotIn(self.goblin, [entity["id"] for entity in snapshot["entities"]])
        self.assertEqual(self.state.get_enemies_defeated(), 1)

    def test_ui_shows_enemy_id_position_and_spell_mana(self):
        session = Mock()
        session.get_client_id.return_value = 12
        session.get_display_name.return_value = "Alex (12)"
        session.get_game_snapshot.side_effect = self.game.get_snapshot
        session.get_messages.return_value = ()
        screen = MultiplayerUI().render_dungeon(session)
        self.assertIn(f"Goblin ({self.goblin})", screen)
        self.assertIn("Position: (6, 5)", screen)
        self.assertIn("Fireball (25 MP)", screen)
        self.assertIn("cast <target_id> <spell>", screen)
        session.get_client_id.return_value = 1
        self.assertNotIn(
            "cast <target_id> <spell>", MultiplayerUI().render_dungeon(session)
        )


class TestMultiplayerCombatIntegration(unittest.TestCase):

    def setUp(self):
        self.host = Session()
        self.guest = Session()
        self.addCleanup(self.host.leave)
        self.addCleanup(self.guest.leave)
        self.host.host_game("Tony", port=0, host="127.0.0.1")
        self.guest.join_game("127.0.0.1", self.host.get_address()[1], "Alex")
        self.host.select_class("Warrior")
        self.host.set_ready(True)
        self.guest.select_class("Mage")
        self.guest.set_ready(True)
        self.wait_for(self.host, lambda: self.host.get_lobby_info()["can_start_game"])
        with patch.object(
            DungeonPopulationManager, "populate_floor", populate_test_floor
        ):
            self.host.start_game(25, 25)
            for session in (self.host, self.guest):
                self.wait_for(session, lambda: session.get_game_snapshot() is not None)
        self.goblin = find_enemy(self.host.get_game_snapshot(), "goblin")

    def wait_for(self, session, condition):
        deadline = time.monotonic() + 4
        while time.monotonic() < deadline:
            session.poll_messages(timeout=0.05)
            if condition():
                return
        self.fail("Timed out waiting for combat update!")

    def wait_for_revision(self, revision):
        for session in (self.host, self.guest):
            self.wait_for(
                session, lambda: session.get_game_snapshot()["revision"] >= revision
            )
        self.assertEqual(self.host.get_game_snapshot(), self.guest.get_game_snapshot())

    def test_attack_then_spell_synchronized(self):
        initial = self.host.get_game_snapshot()
        self.host.attack_entity(self.goblin)
        self.wait_for_revision(2)
        self.assertLess(
            get_entity(self.guest.get_game_snapshot(), self.goblin)["health"],
            get_entity(initial, self.goblin)["health"],
        )
        self.guest.cast_spell(self.goblin, "Frostbolt")
        self.wait_for_revision(3)
        snapshot = self.host.get_game_snapshot()
        self.assertEqual(snapshot["turn_number"], 2)
        self.assertEqual(get_entity(snapshot, self.guest.get_client_id())["mana"], 80)

    def test_spoofed_attack_and_invalid_cast_recoverable(self):
        initial = self.host.get_game_snapshot()
        self.guest._Session__client.send(
            attack_request(self.goblin, attacker_id=self.host.get_client_id())
        )
        self.wait_for(
            self.guest,
            lambda: any(
                "Invalid attack command" in m for m in self.guest.get_messages()
            ),
        )
        self.guest.cast_spell(self.goblin, "Heal")
        self.wait_for(
            self.guest,
            lambda: any("Invalid target" in m for m in self.guest.get_messages()),
        )
        self.assertEqual(self.guest.get_game_snapshot(), initial)
        self.assertTrue(self.guest.is_connected())
        self.guest.cast_spell(self.goblin, "Fireball")
        self.wait_for_revision(2)

    def test_concurrent_attacks_on_one_hp_target_only_one_succeeds(self):
        # Make one enemy susceptible to either action on the server, before requests.
        server = self.host._Session__server
        with server._Server__lobby_lock:
            state = server._Server__game._MultiplayerGame__game_state
            state.update_single_entity_stat(self.goblin, "Health", 1)

        actions = [
            threading.Thread(target=self.host.attack_entity, args=(self.goblin,)),
            threading.Thread(
                target=self.guest.cast_spell, args=(self.goblin, "Fireball")
            ),
        ]
        for thread in actions:
            thread.start()
        for thread in actions:
            thread.join(timeout=2)
            self.assertFalse(thread.is_alive())
        self.wait_for_revision(2)
        deadline = time.monotonic() + 4
        while time.monotonic() < deadline:
            for session in (self.host, self.guest):
                session.poll_messages(timeout=0.05)
            if any(
                "Target is dead" in m
                for session in (self.host, self.guest)
                for m in session.get_messages()
            ):
                break
        else:
            self.fail("Expected the second attack to be rejected!")
        result = self.host.get_game_snapshot()
        self.assertEqual(result["revision"], 2)
        self.assertEqual(len(result["acted_player_ids"]), 1)
        self.assertFalse(get_entity(result, self.goblin)["alive"])

    def test_ui_attack_command(self):
        ui = MultiplayerUI()
        with patch.object(ui, "_MultiplayerUI__session", self.host), patch(
            "builtins.input", side_effect=[f"attack {self.goblin}", "leave"]
        ), redirect_stdout(io.StringIO()):
            self.assertEqual(
                ui._MultiplayerUI__run_dungeon(), (False, "Left multiplayer dungeon.")
            )
        self.wait_for_revision(2)
        self.assertIn(
            self.host.get_client_id(),
            self.guest.get_game_snapshot()["acted_player_ids"],
        )

    def test_ui_cast_command(self):
        ui = MultiplayerUI()
        with patch.object(ui, "_MultiplayerUI__session", self.guest), patch(
            "builtins.input", side_effect=[f"cast {self.goblin} Fireball", "leave"]
        ), redirect_stdout(io.StringIO()):
            self.assertEqual(
                ui._MultiplayerUI__run_dungeon(), (False, "Left multiplayer dungeon.")
            )
        self.wait_for_revision(2)
        self.assertEqual(
            get_entity(self.host.get_game_snapshot(), self.guest.get_client_id())[
                "mana"
            ],
            75,
        )

    def test_ui_rejects_invalid_arguments(self):
        ui = MultiplayerUI()
        with patch.object(ui, "_MultiplayerUI__session", self.guest), patch(
            "builtins.input",
            side_effect=["attack", "attack a", "cast 1", "cast a Heal", "leave"],
        ), redirect_stdout(io.StringIO()) as output:
            ui._MultiplayerUI__run_dungeon()
        self.assertIn("Use attack <target_id>!", output.getvalue())
        self.assertIn("Use cast <target_id> <spell>!", output.getvalue())
        self.assertIn("Target ID must be an integer!", output.getvalue())
        self.assertEqual(self.guest.get_game_snapshot()["revision"], 1)


if __name__ == "__main__":
    unittest.main()

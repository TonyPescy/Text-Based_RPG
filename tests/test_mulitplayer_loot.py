"""
Author: Tony Pescatore
Major: Computer Science
Creation Date: December 21, 2026
Filename: test_multiplayer_loot.py
Purpose: Utilizes unittest to test shared loot, equipment, consumables, and multiplayer synchronization.
"""

# Imports
import io
import json
import time
import unittest
from contextlib import redirect_stdout
from unittest.mock import Mock, patch
from commands import (
    CommandManager,
    PickupCommand,
    DropItemCommand,
    SwapItemCommand,
    UseItemCommand,
)
from dungeons import DungeonGenerator, DungeonPopulationManager
from multiplayer import MultiplayerGame, Session
from ui import MultiplayerUI
from tests.test_multiplayer_enemy_ai import (
    create_floor,
    populate_test_floor,
    find_entity,
    wait_request,
)


def item_request(command, item_id, turn=1, **kwargs):
    return {
        "type": "game_command",
        "command": command,
        "item_id": item_id,
        "turn_number": turn,
        **kwargs,
    }


def populate_loot_floor(manager, state):
    populate_test_floor(manager, state)
    state.spawn_loot(5, 5, "IronSword", "Rare")
    state.spawn_loot(5, 6, "SmallHealthPotion", "Common")


class TestMultiplayerLoot(unittest.TestCase):

    def setUp(self):
        with patch.object(
            DungeonGenerator, "generate", return_value=create_floor()
        ), patch.object(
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

    def ground_item(self, player_id=1, name="IronSword", rarity="Rare"):
        item = self.state.create_item(name, rarity)
        position = self.state.get_player_info(player_id).position
        self.state.add_item_to_tile(*position, item)
        return item

    def backpack_item(self, player_id=1, name="IronSword", rarity="Rare"):
        item = self.state.create_item(name, rarity)
        self.state.add_item_to_backpack(player_id, item)
        return item

    def entity(self, player_id=1):
        return find_entity(self.game.get_snapshot(), player_id)

    def act(self, command, item, player_id=1, turn=1, **kwargs):
        self.game.execute_game_command(
            player_id, item_request(command, item.item_id, turn, **kwargs)
        )

    def wait(self, player_id=12, turn=1):
        self.game.execute_game_command(player_id, wait_request(turn))

    def assert_rejected(self, message, error, player_id=1):
        before = self.game.get_snapshot()
        with self.assertRaisesRegex(ValueError, error):
            self.game.execute_game_command(player_id, message)
        self.assertEqual(self.game.get_snapshot(), before)

    def test_pickup_preserves_actual_item_and_rolled_stats(self):
        item = self.ground_item()
        initial = self.game.get_snapshot()["loot"][0]["items"][0]
        with patch.object(
            PickupCommand, "execute", autospec=True, side_effect=PickupCommand.execute
        ) as execute:
            self.act("pickup", item)
            execute.assert_called_once()
        self.assertIs(self.state.get_item_from_backpack(1, item.item_id), item)
        self.assertIn(initial, self.entity()["backpack"])
        self.assertEqual(self.game.get_snapshot()["loot"], [])
        self.assertEqual(self.game.get_snapshot()["acted_player_ids"], [1])
        self.assertIn("picked up", self.game.get_snapshot()["action_log"][-1][1])

    def test_pickup_requires_same_tile(self):
        item = self.ground_item(12)
        self.assert_rejected(item_request("pickup", item.item_id), "not found on tile")

    def test_pickup_full_backpack_preserves_ground_item(self):
        for _ in range(5):
            self.backpack_item()
        item = self.ground_item()
        self.assert_rejected(item_request("pickup", item.item_id), "Backpack is full")

    def test_drop_then_other_player_picks_up_same_item(self):
        item = self.backpack_item()
        with patch.object(
            DropItemCommand,
            "execute",
            autospec=True,
            side_effect=DropItemCommand.execute,
        ) as execute:
            self.act("drop", item)
            execute.assert_called_once()
        self.assertEqual(self.entity()["backpack"], [])
        self.wait()
        self.game.execute_game_command(
            1,
            {
                "type": "game_command",
                "command": "move",
                "x": 6,
                "y": 5,
                "turn_number": 2,
            },
        )
        self.game.execute_game_command(
            12,
            {
                "type": "game_command",
                "command": "move",
                "x": 5,
                "y": 5,
                "turn_number": 2,
            },
        )
        self.act("pickup", item, player_id=12, turn=3)
        self.assertIs(self.state.get_item_from_backpack(12, item.item_id), item)
        self.assertEqual(self.game.get_snapshot()["loot"], [])

    def test_backpack_actions_cannot_access_another_players_item(self):
        item = self.backpack_item(12)
        for command in ("drop", "swap", "use"):
            with self.subTest(command=command):
                extra = {"slot": "Weapon"} if command == "swap" else {}
                self.assert_rejected(
                    item_request(command, item.item_id, **extra),
                    "not found in backpack",
                )

    def test_swap_updates_equipment_and_stats(self):
        item = self.backpack_item()
        before = self.entity()["attack"]
        with patch.object(
            SwapItemCommand,
            "execute",
            autospec=True,
            side_effect=SwapItemCommand.execute,
        ) as execute:
            self.act("swap", item, slot="wEaPoN")
            execute.assert_called_once()
        self.assertEqual(self.entity()["inventory"][0]["item_id"], item.item_id)
        self.assertGreater(self.entity()["attack"], before)
        self.assertEqual(self.entity()["backpack"], [])
        self.assertIn("equipped", self.game.get_snapshot()["action_log"][-1][1])

    def test_swap_with_full_backpack_returns_previous_weapon(self):
        previous = self.state.create_item("IronSword")
        self.state.equip_item(1, previous, "Weapon")
        selected = self.backpack_item(name="CursedDagger")
        for _ in range(4):
            self.backpack_item()
        self.act("swap", selected, slot="Weapon")
        self.assertEqual(len(self.entity()["backpack"]), 5)
        self.assertIs(self.state.get_item_from_backpack(1, previous.item_id), previous)
        self.assertEqual(self.entity()["inventory"][0]["item_id"], selected.item_id)

    def test_swap_invalid_slot_and_mismatch(self):
        item = self.backpack_item()
        for slot in (None, 1, "Ring", [], "Armor"):
            with self.subTest(slot=slot):
                self.assert_rejected(
                    item_request("swap", item.item_id, slot=slot), "slot"
                )

    def test_swap_rejects_consumables(self):
        item = self.backpack_item(name="SmallHealthPotion")
        self.assert_rejected(
            item_request("swap", item.item_id, slot="Weapon"), "consumable"
        )

    def test_equipped_item_cannot_be_dropped(self):
        item = self.state.create_item("IronSword")
        self.state.equip_item(1, item, "Weapon")
        self.assert_rejected(
            item_request("drop", item.item_id), "not found in backpack"
        )

    def test_use_health_potion_caps_health_and_removes_item(self):
        item = self.backpack_item(name="SmallHealthPotion", rarity="Common")
        maximum = self.entity()["max_health"]
        self.state.update_single_entity_stat(1, "Health", maximum - 1)
        with patch.object(
            UseItemCommand, "execute", autospec=True, side_effect=UseItemCommand.execute
        ) as execute:
            self.act("use", item)
            execute.assert_called_once()
        self.assertEqual(self.entity()["health"], maximum)
        self.assertEqual(self.entity()["backpack"], [])
        self.assertIn(
            "used SmallHealthPotion", self.game.get_snapshot()["action_log"][-1][1]
        )

    def test_use_mana_potion(self):
        item = self.backpack_item(12, "ManaPotion", "Common")
        self.state.update_single_entity_stat(12, "Mana", 10)
        self.act("use", item, player_id=12)
        self.assertGreater(self.entity(12)["mana"], 10)
        self.assertEqual(self.entity(12)["backpack"], [])

    def test_use_buff_potion_applies_before_enemy_phase(self):
        item = self.backpack_item(name="TurtleMasterPotion", rarity="Common")
        self.act("use", item)
        self.assertIn("TurtleMasterPotion", self.entity()["buffs"])
        self.assertEqual(self.game.get_snapshot()["turn_number"], 1)
        self.wait()
        self.assertEqual(self.game.get_snapshot()["turn_number"], 2)
        self.assertIn("TurtleMasterPotion", self.entity()["buffs"])

    def test_use_rejects_equipment(self):
        item = self.backpack_item()
        self.assert_rejected(item_request("use", item.item_id), "not a consumable")

    def test_invalid_item_ids(self):
        for command in ("pickup", "drop", "swap", "use"):
            for item_id in (True, False, 0, -1, "1", 1.0, None, [], {}):
                with self.subTest(command=command, item_id=item_id):
                    extra = {"slot": "Weapon"} if command == "swap" else {}
                    self.assert_rejected(
                        item_request(command, item_id, **extra), "positive integer"
                    )

    def test_actor_spoofing_and_missing_fields_rejected(self):
        item = self.ground_item()
        self.assert_rejected(
            item_request("pickup", item.item_id, player_id=12), "Invalid item command"
        )
        self.assert_rejected(item_request("swap", item.item_id), "Invalid swap command")
        self.assert_rejected(
            {"type": "game_command", "command": "drop", "turn_number": 1},
            "Invalid item command",
        )

    def test_stale_duplicate_and_dead_player_requests_rejected(self):
        item = self.ground_item()
        self.assert_rejected(
            item_request("pickup", item.item_id, turn=2), "Turn has changed"
        )
        self.act("pickup", item)
        self.assert_rejected(item_request("drop", item.item_id), "already acted")
        self.wait()
        self.assert_rejected(item_request("drop", item.item_id), "Turn has changed")
        self.state.update_single_entity_stat(1, "Health", 0)
        self.assert_rejected(item_request("drop", item.item_id, turn=2), "not alive")

    def test_invalid_action_then_valid_action_same_turn(self):
        item = self.ground_item()
        self.assert_rejected(item_request("pickup", 999), "not found on tile")
        self.act("pickup", item)
        self.assertEqual(self.game.get_snapshot()["acted_player_ids"], [1])

    def test_snapshot_item_effects_are_json_compatible_and_detached(self):
        sword = self.backpack_item()
        potion = self.ground_item(name="TurtleMasterPotion")
        snapshot = self.game.get_snapshot()
        self.assertEqual(json.loads(json.dumps(snapshot)), snapshot)
        self.assertEqual(
            self.entity()["backpack"][0]["effects"], dict(sword.get_info().effects)
        )
        loot = snapshot["loot"][0]["items"][0]
        self.assertEqual(loot["duration"], potion.get_info().duration)
        loot["over_time_effects"]["Flat_modifiers"]["Defence"] = -1000
        self.assertNotEqual(self.game.get_snapshot(), snapshot)

    def test_ui_displays_item_ids_effects_and_only_local_loot(self):
        sword = self.backpack_item()
        potion = self.ground_item(name="SmallHealthPotion", rarity="Common")
        remote = self.ground_item(12, "MageStaff")
        session = Mock()
        session.get_game_snapshot.side_effect = self.game.get_snapshot
        session.get_client_id.return_value = 1
        session.get_display_name.return_value = "Tony (1)"
        session.get_messages.return_value = ()
        result = MultiplayerUI().render_dungeon(session)
        self.assertIn(f"[{sword.item_id}] IronSword", result)
        self.assertIn(f"[{potion.item_id}] SmallHealthPotion", result)
        self.assertIn("Instant: Health +", result)
        self.assertNotIn(f"[{remote.item_id}] MageStaff", result)
        self.assertIn("pickup <item_id>", result)

    def test_command_history_remains_empty(self):
        item = self.ground_item()
        self.act("pickup", item)
        manager = self.game._MultiplayerGame__command_manager
        self.assertEqual(manager.create_memento(), CommandManager().create_memento())


class TestMultiplayerLootIntegration(unittest.TestCase):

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
            DungeonGenerator, "generate", return_value=create_floor()
        ), patch.object(
            DungeonPopulationManager, "populate_floor", populate_loot_floor
        ):
            self.host.start_game(25, 25)
            for session in (self.host, self.guest):
                self.wait_for(session, lambda: session.get_game_snapshot() is not None)
        items = {
            item["name"]: item["item_id"]
            for tile in self.host.get_game_snapshot()["loot"]
            for item in tile["items"]
        }
        self.sword_id = items["IronSword"]
        self.potion_id = items["SmallHealthPotion"]

    def wait_for(self, session, condition):
        deadline = time.monotonic() + 4
        while time.monotonic() < deadline:
            session.poll_messages(timeout=0.05)
            if condition():
                return
        self.fail("Timed out waiting for loot update!")

    def wait_for_revision(self, revision):
        for session in (self.host, self.guest):
            self.wait_for(
                session, lambda: session.get_game_snapshot()["revision"] >= revision
            )
        self.assertEqual(self.host.get_game_snapshot(), self.guest.get_game_snapshot())

    def test_shared_pickup_swap_and_use(self):
        self.host.pickup_item(self.sword_id)
        self.guest.pickup_item(self.potion_id)
        self.wait_for_revision(3)
        self.host.swap_item("Weapon", self.sword_id)
        self.guest.use_item(self.potion_id)
        self.wait_for_revision(5)
        snapshot = self.guest.get_game_snapshot()
        self.assertEqual(snapshot["turn_number"], 3)
        self.assertEqual(
            find_entity(snapshot, self.host.get_client_id())["inventory"][0]["item_id"],
            self.sword_id,
        )
        self.assertEqual(
            find_entity(snapshot, self.guest.get_client_id())["backpack"], []
        )
        self.assertEqual(snapshot["loot"], [])

    def test_duplicate_pickup_and_remote_pickup_are_recoverable(self):
        self.guest.pickup_item(self.sword_id)
        self.wait_for(
            self.guest,
            lambda: any("not found on tile" in m for m in self.guest.get_messages()),
        )
        self.assertTrue(self.guest.is_connected())
        self.host.pickup_item(self.sword_id)
        self.host.pickup_item(self.sword_id)
        self.wait_for_revision(2)
        self.wait_for(
            self.host,
            lambda: any("already acted" in m for m in self.host.get_messages()),
        )
        self.assertEqual(self.host.get_game_snapshot()["revision"], 2)
        self.assertTrue(self.host.is_connected())
        self.guest.pickup_item(self.potion_id)
        self.wait_for_revision(3)
        self.guest.drop_item(self.potion_id)
        self.wait_for_revision(4)
        self.assertEqual(
            self.guest.get_game_snapshot()["loot"][0]["items"][0]["item_id"],
            self.potion_id,
        )

    def test_ui_item_commands_forward_requests(self):
        ui = MultiplayerUI()
        session = Mock()
        session.is_connected.return_value = True
        session.get_game_snapshot.return_value = None
        with patch.object(ui, "_MultiplayerUI__session", session), patch(
            "builtins.input",
            side_effect=[
                "pickup 7",
                "swap Armor 8",
                "drop 9",
                "use 10",
                "inventory",
                "leave",
            ],
        ), redirect_stdout(io.StringIO()):
            ui._MultiplayerUI__run_dungeon()
        session.pickup_item.assert_called_once_with(7)
        session.swap_item.assert_called_once_with("Armor", 8)
        session.drop_item.assert_called_once_with(9)
        session.use_item.assert_called_once_with(10)
        session.request_game_state.assert_not_called()

    def test_ui_rejects_invalid_item_arguments(self):
        ui = MultiplayerUI()
        with patch.object(ui, "_MultiplayerUI__session", self.host), patch(
            "builtins.input",
            side_effect=["pickup", "swap Armor", "use a", "drop 1 2", "leave"],
        ), redirect_stdout(io.StringIO()) as output:
            ui._MultiplayerUI__run_dungeon()
        self.assertIn("Use pickup <item_id>!", output.getvalue())
        self.assertIn("Use swap <slot> <item_id>!", output.getvalue())
        self.assertIn("Item ID must be an integer!", output.getvalue())
        self.assertIn("Use drop <item_id>!", output.getvalue())
        self.assertEqual(self.host.get_game_snapshot()["revision"], 1)


if __name__ == "__main__":
    unittest.main()

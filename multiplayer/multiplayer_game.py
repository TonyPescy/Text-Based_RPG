"""
Author: Tony Pescatore
Major: Computer Science
Creation Date: December 17, 2026
Filename: multiplayer_game.py
Purpose: Manages the server multiplayer dungeon
"""


# Multiplayer Game
# Owns the shared GameState. The server syncs access using its lobby lock.
class MultiplayerGame:

    # Constants
    DEFAULT_WIDTH = 15
    DEFAULT_HEIGHT = 15
    SPELL_NAMES = ("Fireball", "Heal", "Frostbolt")

    def __init__(self, width, height, lobby_players, run_id=1):
        # Import lazily to avoid the game/UI/multiplayer package import cycle - Fix later
        from game.game_state import GameState
        from commands import CommandManager

        self.__game_state = GameState()
        self.__command_manager = CommandManager()
        self.__player_names = {
            player["player_id"]: player["player_name"] for player in lobby_players
        }
        self.__connected_players = set(self.__player_names)
        self.__run_id = run_id
        self.__revision = 1
        self.__players_acted = set()
        self.__players_descending = set()

        # Match each player's entity ID to client ID.
        player_classes = {
            player["player_id"]: player["player_class"] for player in lobby_players
        }
        self.__game_state.create_multiplayer_game(width, height, player_classes)

    # Get Run ID
    # Identifies this dungeon run independently of the turn number
    # Params: None
    # Returns: int - Run ID
    def get_run_id(self):
        return self.__run_id

    # Is Game Over
    # Determines whether every remaining party member has been defeated
    # Params: None
    # Returns: bool
    def is_game_over(self):
        return self.__game_state.is_game_over()

    # Execute Game Command
    # Validates the requested game action and executes it for the connected player
    # Params:   player_id - int - ID assigned by the server
    #           message - dict - Received game command
    # Returns: None
    def execute_game_command(self, player_id, message):
        # Ensure the requesting player is connected and alive
        if type(player_id) is not int or player_id not in self.__connected_players:
            raise ValueError("Player is not connected!")

        if player_id not in self.__game_state.get_living_player_ids():
            raise ValueError("Player is not alive!")

        # A delayed command from an earlier dungeon must not act in a new run
        run_id = message.get("run_id", 1)
        if type(run_id) is not int or run_id != self.__run_id:
            raise ValueError("Run has changed! Refresh before acting.")

        # Keep the existing per-command field validation after checking the run
        message = dict(message)
        message.pop("run_id", None)

        # Only allow supported gameplay commands and their expected fields
        if message.get("command") == "move":
            if set(message) != {"type", "command", "x", "y", "turn_number"}:
                raise ValueError("Invalid move command!")

        elif message.get("command") == "attack":
            if set(message) != {"type", "command", "target_id", "turn_number"}:
                raise ValueError("Invalid attack command!")

        elif message.get("command") == "cast":
            if set(message) != {
                "type",
                "command",
                "target_id",
                "spell_name",
                "turn_number",
            }:
                raise ValueError("Invalid cast command!")

        elif message.get("command") in ("pickup", "drop", "use"):
            if set(message) != {"type", "command", "item_id", "turn_number"}:
                raise ValueError("Invalid item command!")

        elif message.get("command") == "swap":
            if set(message) != {"type", "command", "item_id", "slot", "turn_number"}:
                raise ValueError("Invalid swap command!")

        elif message.get("command") in ("wait", "descend"):
            if set(message) != {"type", "command", "turn_number"}:
                raise ValueError(f"Invalid {message['command']} command!")

        else:
            raise ValueError("Unknown game command!")

        # Reject requests submitted for a different turn
        current_turn = self.__game_state.get_game_state_info()[0]
        if (
            type(message["turn_number"]) is not int
            or message["turn_number"] != current_turn
        ):
            raise ValueError("Turn has changed! Refresh before acting.")

        # Each living player can perform only one successful action per turn
        if player_id in self.__players_acted:
            raise ValueError("You have already acted this turn!")

        # Execute the action
        if message["command"] == "move":
            self.__move_player(player_id, message["x"], message["y"])
        elif message["command"] == "attack":
            self.__attack_entity(player_id, message["target_id"])
        elif message["command"] == "cast":
            self.__cast_spell(player_id, message["target_id"], message["spell_name"])
        elif message["command"] in ("pickup", "drop", "swap", "use"):
            self.__execute_item_command(player_id, message)
        elif message["command"] == "descend":
            self.__request_descent(player_id)
        else:
            # Waiting consumes the action without moving the player
            self.__game_state.record_action(
                f"{self.__player_names[player_id]} ({player_id}) waited."
            )

        # Invalid commands never reach this point
        self.__players_acted.add(player_id)
        self.__complete_turn_if_ready()

        # Update revision once for the entire successful action
        self.__revision += 1

    # Request Descent
    # Commits the player's action to a cooperative floor transition.
    # Params: player_id - int - ID assigned by the server
    # Returns: None
    def __request_descent(self, player_id):
        active_players = self.__get_active_player_ids()
        exit_ready = set(self.__game_state.get_exit_ready_player_ids())

        # All active players must be within range of the staircase.
        if not active_players.issubset(exit_ready):
            raise ValueError(
                f"All living players must be within "
                f"{self.__game_state.PARTY_EXIT_RANGE} walkable tiles of the exit!"
            )

        # A round containing a different action cannot be a unanimous descent.
        if (active_players & self.__players_acted) - self.__players_descending:
            raise ValueError("Party members already acted! Descend together next turn.")

        self.__players_descending.add(player_id)
        self.__game_state.record_action(
            f"{self.__player_names[player_id]} ({player_id}) is ready to descend."
        )

    # Get Active Player IDs
    # Gets connected, living players eligible to participate in a turn.
    # Params: None
    # Returns: set - Active player IDs
    def __get_active_player_ids(self):
        return self.__connected_players.intersection(
            self.__game_state.get_living_player_ids()
        )

    # Complete Turn If Ready
    # Advances the shared turn when all remaining living players have acted - Caller has lobby lock
    # Params: None
    # Returns: None
    def __complete_turn_if_ready(self):
        active_players = self.__get_active_player_ids()

        # Do not advance an empty party or a turn with players still waiting to act
        if not active_players or not active_players.issubset(self.__players_acted):
            return

        # A unanimous descent replaces the normal enemy phase but preserves buff/debuff durations
        if active_players.issubset(self.__players_descending):
            try:
                self.__game_state.advance_multiplayer_floor()
            except ValueError as error:
                # If generation fails, finish this round normally and allow a retry.
                self.__game_state.record_action(f"Descent failed: {error}")
            else:
                self.__command_manager.clear_history()
                self.__game_state.advance_turn()
                self.__players_acted.clear()
                self.__players_descending.clear()
                return

        elif self.__players_descending:
            self.__game_state.record_action(
                "Descent cancelled - not everyone chose to descend."
            )

        # Resolve the enemy phase once after all living players have acted.
        # AI runs before buff timers so effects like Frostbolt affect this phase.
        self.__game_state.process_ai_for_all_entities()

        # Process entity timers and corpse removal once per completed turn.
        entities_to_remove = self.__game_state.process_tick_for_all_entities()
        for entity_id in entities_to_remove:
            self.__game_state.remove_defeated_entity(entity_id)

        self.__game_state.advance_turn()

        # Begin the next turn with a fresh action for every living player
        self.__players_acted.clear()
        self.__players_descending.clear()

    # Move Player
    # Validates movement using the same rules as the single-player CLI.
    # Params:   player_id - int
    #           x/y - ints - Target grid position
    # Returns: None
    def __move_player(self, player_id, x, y):
        # Validate destination coordinates before accessing the grid
        if type(x) is not int or type(y) is not int:
            raise ValueError("Dungeon coordinates must be integers!")

        if not self.__game_state.is_valid_grid_position(x, y):
            raise ValueError("Target exceeds current grid bounds!")

        elif self.__game_state.is_grid_tile_occupied(x, y):
            raise ValueError(f"Entity is already present at ({x}, {y})!")

        elif not self.__game_state.is_tile_passable(x, y):
            raise ValueError(f"Target tile ({x}, {y}) is impassable!")

        # Check movement range using the player's current speed and pathfinding
        player_info = self.__game_state.get_player_info(player_id)

        if not self.__game_state.is_within_range(
            player_info.position[0],
            player_info.position[1],
            x,
            y,
            player_info.speed,
        ):
            raise ValueError(f"Target ({x}, {y}) is out of player's range!")

        # Execute the existing MoveCommand through CommandManager
        from commands import MoveCommand

        command = MoveCommand(self.__game_state, player_id, x, y)
        self.__execute_command(command)

    # Execute Command
    # Executes an existing engine command without retaining multiplayer undo history
    # Params: command - Command
    # Returns: None
    def __execute_command(self, command):
        self.__command_manager.execute_command(command)

        # Multiplayer undo/redo is not supported; do not retain an unbounded history
        self.__command_manager.clear_history()

    # Execute Item Command
    # Uses existing inventory commands for the requesting player's entity only
    # Params:   player_id - int - ID assigned by the server
    #           message - dict - Validated item command
    # Returns: None
    def __execute_item_command(self, player_id, message):
        from commands import (
            PickupCommand,
            DropItemCommand,
            SwapItemCommand,
            UseItemCommand,
        )
        from domain_library import EquipmentSlot

        item_id = message["item_id"]
        if type(item_id) is not int or item_id <= 0:
            raise ValueError("Item ID must be a positive integer!")

        command_name = message["command"]
        if command_name == "pickup":
            # PickupCommand checks the player's current tile and backpack capacity.
            command = PickupCommand(self.__game_state, player_id, item_id)

        elif command_name == "drop":
            command = DropItemCommand(self.__game_state, player_id, item_id)

        elif command_name == "swap":
            # Validate and normalize the slot before changing equipment.
            slot = message["slot"]
            if not isinstance(slot, str):
                raise ValueError("Invalid equipment slot!")
            slot = next(
                (
                    valid.value
                    for valid in EquipmentSlot
                    if valid.value.lower() == slot.lower()
                ),
                None,
            )
            if slot is None:
                raise ValueError("Invalid equipment slot!")

            command = SwapItemCommand(self.__game_state, player_id, slot, item_id)

        else:
            from game.game_state_manager import GameStateManager

            command = UseItemCommand(
                self.__game_state,
                player_id,
                item_id,
                self.__command_manager,
                GameStateManager(),
            )

        # Commands validate item ownership and preserve the original item instance.
        self.__execute_command(command)

    # Get Living Target
    # Validates a combat target ID and checks that the entity is alive.
    # Params: target_id - int
    # Returns: EntityInfo or MageInfo
    def __get_living_target(self, target_id):
        if type(target_id) is not int or target_id < 1:
            raise ValueError("Target ID must be a positive integer!")

        target = self.__game_state.get_entity_info_from_list(target_id)
        if target is None:
            raise ValueError("Target entity does not exist!")

        if not self.__is_alive(target):
            raise ValueError("Target is dead!")

        return target

    # Is Alive
    # Checks both health and the Dead status of an entity.
    # Params: entity_info - EntityInfo or MageInfo
    # Returns: bool
    @staticmethod
    def __is_alive(entity_info):
        return entity_info.health > 0 and not any(
            dict(buff).get("Name") == "Dead" for buff in entity_info.temp_buffs
        )

    # Is Combat Target In Range
    # Uses the same range calculation as the single-player CLI.
    # Params:   attacker - EntityInfo or MageInfo
    #           target - EntityInfo or MageInfo
    #           attack_range - int
    # Returns: bool
    def __is_combat_target_in_range(self, attacker, target, attack_range):
        return self.__game_state.is_within_range(
            *attacker.position, *target.position, attack_range
        )

    # Get Attack Range
    # Determines physical attack range using the existing attack type.
    # Params: attacker - EntityInfo or MageInfo
    # Returns: int
    @staticmethod
    def __get_attack_range(attacker):
        import domain_library as dl

        if attacker.attack_type == dl.AttackTypes.MELEE:
            return dl.MELEE_RANGE
        return dl.RANGED_RANGE

    # Is Valid Spell Target
    # Restricts support spells to living party members and damage spells to enemies.
    # Params:   target_id - int
    #           spell_info - SpellInfo
    # Returns: bool
    def __is_valid_spell_target(self, target_id, spell_info):
        import domain_library as dl

        if spell_info.spell_type == dl.SpellTypes.SUPPORT.value:
            return target_id in self.__get_active_player_ids()
        return target_id not in self.__game_state.get_player_ids()

    # Attack Entity
    # Validates and executes an attack against a living enemy.
    # Params:   player_id - int
    #           target_id - int
    # Returns: None
    def __attack_entity(self, player_id, target_id):
        target = self.__get_living_target(target_id)
        if target_id in self.__game_state.get_player_ids():
            raise ValueError("Cannot attack a party member!")

        attacker = self.__game_state.get_player_info(player_id)
        if not self.__is_combat_target_in_range(
            attacker, target, self.__get_attack_range(attacker)
        ):
            raise ValueError("Target is out of attack range!")

        from commands import AttackCommand

        self.__execute_command(AttackCommand(self.__game_state, player_id, target_id))

    # Cast Spell
    # Validates spell, mana, target, and range before executing the engine command.
    # Params:   player_id - int
    #           target_id - int
    #           spell_name - str
    # Returns: None
    def __cast_spell(self, player_id, target_id, spell_name):
        import domain_library as dl

        caster = self.__game_state.get_player_info(player_id)
        if caster.e_type.lower() != "mage":
            raise ValueError("Only Mages can cast spells!")

        if not dl.is_valid_spell(spell_name):
            raise ValueError("Spell does not exist!")

        spell = self.__game_state.get_spell_info(spell_name.lower())
        target = self.__get_living_target(target_id)
        if not self.__is_valid_spell_target(target_id, spell):
            raise ValueError("Invalid target for this spell!")

        if caster.mana < spell.mana_cost:
            raise ValueError("Not enough mana!")

        if not self.__is_combat_target_in_range(caster, target, spell.spell_range):
            raise ValueError("Target is out of spell range!")

        from commands import CastSpellCommand

        self.__execute_command(
            CastSpellCommand(self.__game_state, player_id, target_id, spell.name)
        )

    # Get Combat Options
    # Calculates valid attack and spell targets for a player's current action.
    # Params:   player - EntityInfo or MageInfo
    #           entity_infos - tuple - Current entity information
    # Returns: tuple - Available attack IDs and spell information
    def __get_combat_options(self, player, entity_infos):
        living_targets = [info for info in entity_infos if self.__is_alive(info)]
        player_ids = self.__game_state.get_player_ids()
        attack_range = self.__get_attack_range(player)
        attacks = [
            target.id
            for target in living_targets
            if target.id not in player_ids
            and self.__is_combat_target_in_range(player, target, attack_range)
        ]

        spells = {}
        if player.e_type.lower() == "mage":
            for spell_name in self.SPELL_NAMES:
                spell = self.__game_state.get_spell_info(spell_name.lower())
                targets = []
                if player.mana >= spell.mana_cost:
                    targets = [
                        target.id
                        for target in living_targets
                        if self.__is_valid_spell_target(target.id, spell)
                        and self.__is_combat_target_in_range(
                            player, target, spell.spell_range
                        )
                    ]
                spells[spell.name] = {
                    "mana_cost": spell.mana_cost,
                    "targets": targets,
                }

        return attacks, spells

    # Remove Player
    # Removes a disconnected player's entity while retaining their reserved ID.
    # Params: player_id - int - Disconnected player ID
    # Returns: bool - Whether the player was removed
    def remove_player(self, player_id):
        if player_id not in self.__connected_players:
            return False

        self.__connected_players.remove(player_id)
        self.__game_state.remove_entity_from_game(player_id)
        self.__game_state.mark_as_unsaved()

        # A disconnected player must not block everyone else's next turn
        self.__players_acted.discard(player_id)
        self.__players_descending.discard(player_id)
        self.__complete_turn_if_ready()

        self.__revision += 1
        return True

    # Get Item Info
    # Converts an item information object into a new JSON-compatible dictionary.
    # Params: item - EquipmentInfo or ConsumableInfo
    # Returns: dict
    @staticmethod
    def __get_item_info(item):
        info = {
            "item_id": item.item_id,
            "name": item.name,
            "rarity": item.rarity,
            "slot": getattr(item, "slot", None),
        }

        # Include the actual rolled effects so players can compare loot.
        if hasattr(item, "instant_effects"):
            info["instant_effects"] = {
                group: dict(modifiers) for group, modifiers in item.instant_effects
            }
            info["over_time_effects"] = {
                group: dict(modifiers) for group, modifiers in item.over_time_effects
            }
            info["duration"] = item.duration
        else:
            info["effects"] = dict(item.effects)

        return info

    # Get Snapshot
    # Creates a detached, JSON-compatible view of the current dungeon.
    # Params: None
    # Returns: dict - Game snapshot, not the real GameState object
    def get_snapshot(self):
        game_state = self.__game_state
        floor = game_state.get_current_floor_info()
        player_ids = game_state.get_player_ids()
        living_ids = game_state.get_living_player_ids()
        active_players = self.__get_active_player_ids()
        pending_players = active_players - self.__players_acted

        # Preserve the original terrain independently of occupants and loot.
        terrain = []
        loot = []
        for y in range(floor.height):
            row = []
            for x in range(floor.width):
                tile = game_state.get_game_tile_info(x, y)
                row.append(tile.tile_type)
                if tile.item_list:
                    loot.append(
                        {
                            "position": [x, y],
                            "items": [
                                self.__get_item_info(item) for item in tile.item_list
                            ],
                        }
                    )
            terrain.append(row)

        # Include the stats needed by each player's dashboard.
        entities = []
        entity_infos = game_state.get_all_entities_info()
        for info in entity_infos:
            buffs = [dict(buff) for buff in info.temp_buffs]
            entry = {
                "id": info.id,
                "type": info.e_type,
                "name": self.__player_names.get(info.id, info.e_type.capitalize()),
                "position": list(info.position),
                "health": info.health,
                "max_health": info.max_health,
                "attack": info.attack,
                "defence": info.defence,
                "speed": info.speed,
                "alive": self.__is_alive(info),
                "inventory": [self.__get_item_info(item) for item in info.inventory],
                "backpack": [self.__get_item_info(item) for item in info.backpack],
                "active_modifiers": {
                    group: dict(modifiers) for group, modifiers in info.active_modifiers
                },
                "buffs": [buff["Name"] for buff in buffs],
            }
            if hasattr(info, "mana"):
                entry["mana"] = info.mana
                entry["max_mana"] = info.max_mana
                entry["spell_power"] = info.spell_power

            # Provide movement and combat hints for players who can still act
            if info.id in player_ids:
                if info.id in pending_players:
                    entry["available_moves"] = [
                        list(position)
                        for position in game_state.get_available_movement_positions(
                            info.id
                        )
                    ]
                    attacks, spells = self.__get_combat_options(info, entity_infos)
                    entry["available_attacks"] = attacks
                    entry["available_spells"] = spells
                else:
                    entry["available_moves"] = []
                    entry["available_attacks"] = []
                    entry["available_spells"] = {}
            else:
                # Include the enemy's current behavioral state for the HUD.
                entry["state"] = info.state_manager

            entities.append(entry)

        # Retain disconnected party members in the roster, not on the grid.
        players = [
            {
                "player_id": player_id,
                "player_name": self.__player_names[player_id],
                "connected": player_id in self.__connected_players,
            }
            for player_id in player_ids
        ]

        return {
            "run_id": self.__run_id,
            "revision": self.__revision,
            "floor_number": floor.floor_number,
            "turn_number": game_state.get_game_state_info()[0],
            "enemies_defeated": game_state.get_enemies_defeated(),
            "acted_player_ids": sorted(active_players & self.__players_acted),
            "pending_player_ids": sorted(pending_players),
            "exit_ready_player_ids": sorted(
                active_players & set(game_state.get_exit_ready_player_ids())
            ),
            "descending_player_ids": sorted(active_players & self.__players_descending),
            "exit_range": game_state.PARTY_EXIT_RANGE,
            "width": floor.width,
            "height": floor.height,
            "entrance": list(floor.entrance),
            "exit": list(floor.exit),
            "terrain": terrain,
            "loot": loot,
            "entities": entities,
            "players": players,
            "player_ids": list(player_ids),
            "living_player_ids": list(living_ids),
            "game_over": game_state.is_game_over(),
            "action_log": [list(entry) for entry in game_state.get_action_log()],
        }

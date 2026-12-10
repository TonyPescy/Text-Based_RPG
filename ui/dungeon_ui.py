"""
Author: Tony Pescatore
Major: Computer Science
Creation Date: December 4, 2026
Due Date: Multiple Due Dates
Course: CPSC 520
Professor: Dr. Schwesinger
Assignment: Text Based RPG
Filename: dungeon_ui.py
Purpose: Houses dungeon ui rendering logic.
"""

# Imports
from .dungeon_map_renderer import DungeonMapRenderer
from entities import Entity, MageInfo
import os
import sys


# Dungeon UI
# Responsible for rendering the complete dungeon gameplay interface
class DungeonUI:

    # Subject to change: Should use screen size
    SEPARATOR = "=" * 120
    SUB_SEPARATOR = "-" * 120
    STAT_BAR_LENGTH = 40
    POSITIONS_PER_LINE = 12

    # Init
    # Initializes the dungeon UI
    # Params: None
    # Returns: None
    def __init__(self):

        # Initialize dungeon map renderer
        self.__map_renderer = DungeonMapRenderer()

    # Generate Stat Bar
    # Generates a text-based bar representing a current and maximum stat
    # Params:   current - int or float - Current stat value
    #           maximum - int or float - Maximum stat value
    # Returns: str - Generated stat bar
    def generate_stat_bar(self, current, maximum):

        # Prevent division by zero
        if maximum <= 0:
            filled_length = 0

        else:

            # Calculate percentage of stat remaining
            percentage = current / maximum

            # Ensure percentage is within valid bounds
            percentage = max(0, min(1, percentage))

            # Calculate filled portion of bar
            filled_length = int(percentage * self.STAT_BAR_LENGTH)

        # Calculate empty portion of bar
        empty_length = self.STAT_BAR_LENGTH - filled_length

        # Generate completed stat bar
        return "[" + "#" * filled_length + "-" * empty_length + "]"

    # Render Header
    # Generates the game's title header
    # Params: None
    # Returns: str - Rendered header
    def render_header(self):

        lines = [
            self.SEPARATOR,
            "TEXT-BASED RPG".center(len(self.SEPARATOR)),
            "ROGUELIKE DUNGEON".center(len(self.SEPARATOR)),
            self.SEPARATOR,
        ]

        return "\n".join(lines)

    # Render Player HUD
    # Generates a string representation of current player statistics
    # Params: game_state - GameState - Current game state
    # Returns: str - Rendered player HUD
    def render_player_hud(self, game_state):

        # Get player information
        player_info = game_state.get_player_info()

        # Ensure player exists
        if player_info is None:
            return "Player does not exist!"

        # Store HUD lines
        lines = []

        # Determine player status
        status = "Dead" if game_state.is_game_over() else "Alive"

        # Display player information
        lines.append(f"Player: {player_info.e_type} " f"[{player_info.id}]")

        lines.append(f"Status: {status}")

        # Generate health bar
        health_bar = self.generate_stat_bar(
            player_info.health,
            player_info.max_health,
        )

        # Display health
        lines.append(
            f"HP: {health_bar} "
            f"{player_info.health:g}/"
            f"{player_info.max_health:g}"
        )

        # Display Mage-specific statistics
        if isinstance(player_info, MageInfo):

            # Generate mana bar
            mana_bar = self.generate_stat_bar(
                player_info.mana,
                player_info.max_mana,
            )

            # Display mana
            lines.append(
                f"MP: {mana_bar} " f"{player_info.mana:g}/" f"{player_info.max_mana:g}"
            )

            # Display spell power
            lines.append(f"Spell Power: {player_info.spell_power:g}")

        # Display combat statistics
        lines.append(
            f"Attack: {player_info.attack:g} | "
            f"Defence: {player_info.defence:g} | "
            f"Speed: {player_info.speed:g}"
        )

        # Return completed HUD
        return "\n".join(lines)

    # Format Modifiers
    # Formats applicable stat modifiers without changing entity statistics
    # Params: modifiers - iterable - Stat and modifier pairs
    #         is_mage - bool - Whether Mage-exclusive stats apply
    # Returns: list - Formatted modifiers
    def format_modifiers(self, modifiers, is_mage):
        return [
            f"{stat.replace('_', ' ').title()}: {amount}"
            for stat, amount in modifiers
            if is_mage or stat not in ("Mana", "Spell_power")
        ]

    # Render Active Modifiers
    # Displays equipment, terrain and combined stat modifiers
    # Params: game_state - GameState - Current game state
    # Returns: str - Rendered modifiers
    def render_active_modifiers(self, game_state):
        player = game_state.get_player_info()
        if player is None:
            return ""

        is_mage = isinstance(player, MageInfo)
        lines = ["ACTIVE MODIFIERS", "Equipment:"]
        equipment_lines = []
        for item in player.inventory:
            if item is not None and item.item_id != 0:
                effects = self.format_modifiers(item.effects, is_mage)
                if effects:
                    equipment_lines.append(f"  {item.name}: " + ", ".join(effects))
        lines.extend(equipment_lines or ["  None"])

        tile = game_state.get_game_tile_info(*player.position)
        lines.append(f"Terrain: {tile.tile_type}" if tile else "Terrain:")
        effects = self.format_modifiers(tile.modifiers, is_mage) if tile else []
        lines.extend([f"  {effect}" for effect in effects] or ["  None"])

        lines.append("Combined modifiers (including status effects):")
        effects = self.format_effect_groups(player.active_modifiers, is_mage)
        lines.extend([f"  {effect}" for effect in effects] or ["  None"])
        return "\n".join(lines)

    # Format Effect Groups
    # Converts flat and percentage modifier snapshots into readable values
    # Params: groups - tuple - Modifier groups
    #         is_mage - bool - Whether Mage-exclusive stats apply
    # Returns: list - Formatted effects
    def format_effect_groups(self, groups, is_mage):
        effects = []
        for group, modifiers in groups:
            suffix = "%" if group == "Percent_modifiers" else ""
            effects.extend(
                self.format_modifiers(
                    [(stat, f"{amount:+g}{suffix}") for stat, amount in modifiers],
                    is_mage,
                )
            )
        return effects

    # Render Status Effects
    # Displays each active buff or debuff and its remaining duration
    # Params: game_state - GameState - Current game state
    # Returns: str - Rendered status effects
    def render_status_effects(self, game_state):
        player = game_state.get_player_info()
        if player is None:
            return ""

        lines = ["ACTIVE STATUS EFFECTS"]
        for snapshot in player.temp_buffs:
            buff = dict(snapshot)
            turns = buff["Turns"]
            duration = "Permanent" if turns == -1 else f"{turns} turn(s) remaining"
            lines.append(f"{buff['Name']} - {duration}")
            effects = self.format_effect_groups(
                buff["Effects"], isinstance(player, MageInfo)
            )
            lines.extend(f"  {effect}" for effect in effects)
        if not player.temp_buffs:
            lines.append("None")
        return "\n".join(lines)

    # Render Available Movement Positions
    # Displays all positions the player can currently move to
    # Params: game_state - GameState - Current game state
    # Returns: str - Rendered movement positions
    def render_available_movement_positions(self, game_state):

        # Get player information
        player_info = game_state.get_player_info()

        # Ensure player exists
        if player_info is None:
            return ""

        # Get available movement positions
        available_positions = game_state.get_available_movement_positions(
            player_info.id
        )

        # Store movement information
        lines = ["AVAILABLE MOVEMENT POSITIONS " f"({len(available_positions)})"]

        # Ensure positions are available
        if not available_positions:

            lines.append("No available movement positions!")

            return "\n".join(lines)

        # Convert positions into strings
        position_strings = [f"({x}, {y})" for x, y in available_positions]

        # Display positions in rows
        for index in range(
            0,
            len(position_strings),
            self.POSITIONS_PER_LINE,
        ):

            # Get positions for current row
            row = position_strings[index : index + self.POSITIONS_PER_LINE]

            # Add row to movement display
            lines.append("  ".join(row))

        # Display movement command syntax
        lines.append(f"Move using: move {player_info.id} <x> <y>")

        # Return completed movement display
        return "\n".join(lines)

    # Render Entities
    # Displays all entities currently on the dungeon floor
    # Params: game_state - GameState - Current game state
    # Returns: str - Rendered entity information
    def render_entities(self, game_state):

        # Get player information
        player_info = game_state.get_player_info()

        # Get all entity information
        entities_info = game_state.get_all_entities_info()

        # Store entity information
        lines = [f"ENTITIES ON CURRENT FLOOR ({len(entities_info)})"]

        # Ensure entities exist
        if not entities_info:

            lines.append("No entities on current floor!")

            return "\n".join(lines)

        # Sort entities by ID
        entities_info = sorted(
            entities_info,
            key=lambda entity_info: entity_info.id,
        )

        # Display column headers
        lines.append(
            f"{'ID':<6}"
            f"{'Type':<12}"
            f"{'Position':<12}"
            f"{'Health':<15}"
            f"{'Status':<8}"
        )

        lines.append(self.SUB_SEPARATOR)

        # Iterate through all entities
        for entity_info in entities_info:

            # Determine if entity is alive
            is_alive = entity_info.health > 0 and Entity.is_alive_from_info(entity_info)

            # Determine entity status
            status = "Alive" if is_alive else "Dead"

            # Determine entity position
            position = str(entity_info.position)

            # Determine entity health
            health = f"{entity_info.health:g}/" f"{entity_info.max_health:g}"

            # Generate entity information row
            entity_line = (
                f"{entity_info.id:<6}"
                f"{entity_info.e_type:<12}"
                f"{position:<12}"
                f"{health:<15}"
                f"{status:<8}"
            )

            # Identify player entity
            if player_info is not None and entity_info.id == player_info.id:
                entity_line += "(Player)"

            # Add entity to display
            lines.append(entity_line)

        # Return completed entity display
        return "\n".join(lines)

    # Render Equipment
    # Displays the player's equipped items
    # Params: game_state - GameState - Current game state
    # Returns: str - Rendered equipment information
    def render_equipment(self, game_state):

        # Get player information
        player_info = game_state.get_player_info()

        # Ensure player exists
        if player_info is None:
            return ""

        # Store equipment lines
        lines = ["EQUIPPED ITEMS"]

        # Define inventory slot names
        slot_names = (
            "Weapon",
            "Armor",
            "Accessory",
        )

        # Iterate through inventory slots
        for index, slot_name in enumerate(slot_names):

            # Get equipped item information
            item = player_info.inventory[index]

            # Check if slot is empty
            if item is None or item.item_id == 0:

                lines.append(f"{slot_name}: None")

            else:

                # Display equipped item
                lines.append(
                    f"{slot_name}: [{item.item_id}] " f"{item.rarity} {item.name}"
                )

        # Return completed equipment display
        return "\n".join(lines)

    # Render Backpack
    # Displays all items in the player's backpack
    # Params: game_state - GameState - Current game state
    # Returns: str - Rendered backpack information
    def render_backpack(self, game_state):

        # Get player information
        player_info = game_state.get_player_info()

        # Ensure player exists
        if player_info is None:
            return ""

        # Store backpack information
        lines = [f"BACKPACK ({len(player_info.backpack)}" f"/{Entity.BACKPACK_SIZE})"]

        # Iterate through available backpack slots
        for index in range(Entity.BACKPACK_SIZE):

            # Check if slot contains an item
            if index < len(player_info.backpack):

                # Get item information
                item = player_info.backpack[index]

                # Display item
                lines.append(
                    f"{index + 1}. [{item.item_id}] " f"{item.rarity} {item.name}"
                )

            else:

                # Display empty slot
                lines.append(f"{index + 1}. Empty")

        # Return completed backpack display
        return "\n".join(lines)

    # Render Dungeon Information
    # Displays information about the player's current dungeon floor
    # Params: game_state - GameState - Current game state
    # Returns: str - Rendered dungeon information
    def render_dungeon_information(self, game_state):

        # Get current dungeon floor information
        floor_info = game_state.get_current_floor_info()

        # Get player information
        player_info = game_state.get_player_info()

        # Ensure dungeon and player exist
        if floor_info is None or player_info is None:
            return ""

        # Store dungeon information
        lines = ["DUNGEON INFORMATION"]

        # Display dungeon dimensions
        lines.append(f"Dimensions: {floor_info.width}" f"x{floor_info.height}")

        # Display player position
        lines.append(f"Player Position: {player_info.position}")

        # Display entrance and exit
        lines.append(f"Entrance: {floor_info.entrance}")

        lines.append(f"Exit: {floor_info.exit}")

        # Check if player has reached the exit
        if (
            tuple(player_info.position) == floor_info.exit
            and not game_state.is_game_over()
        ):
            lines.append("You have reached the exit! " "Enter 'next floor' to advance.")

        # Return completed dungeon information
        return "\n".join(lines)

    # Render Command Guide
    # Displays available gameplay commands
    # Params: game_state - GameState - Current game state
    # Returns: str - Rendered command guide
    def render_command_guide(self, game_state):

        # Get player information
        player_info = game_state.get_player_info()

        # Store command guide lines
        lines = ["AVAILABLE COMMANDS"]

        # Display commands requiring a player entity
        if player_info is not None:

            # Get player ID
            player_id = player_info.id

            # Only display gameplay commands while alive
            if not game_state.is_game_over():

                # Display movement and combat commands
                lines.append(f"move {player_id} <x> <y>" " - Move player")

                lines.append(f"attack {player_id} <target_id>" " - Attack entity")

                # Display spell command for Mages
                if isinstance(player_info, MageInfo):

                    lines.append(
                        f"cast {player_id} <target_id> <spell>" " - Cast spell"
                    )

                # Display equipment commands
                lines.extend(
                    [
                        f"pickup {player_id} <item_id>" " - Pick up item",
                        f"drop {player_id} <item_id>" " - Drop item",
                        f"swap {player_id} <slot> <item_id>" " - Equip item",
                        f"use {player_id} <item_id>" " - Use consumable",
                        "tick - Wait one turn",
                        "next floor - Advance from dungeon exit",
                    ]
                )

            # Display inventory command
            lines.append(f"inventory {player_id} - View inventory")

        # Display informational commands
        lines.extend(
            [
                "inspect <entity_id> - Inspect entity",
                "tile <x> <y> - Inspect tile",
                "map - Display dungeon map",
                "ui - Refresh gameplay interface",
                "state-info - View game state",
                "history - View command history",
            ]
        )

        # Display persistence and history commands
        lines.extend(
            [
                "undo - Undo previous turn",
                "redo - Redo previous turn",
                "save <filename> - Save game",
                "load <filename> - Load game",
                "new game <width> <height> <class> - Start new run",
                "quit - Exit game",
            ]
        )

        # Return completed command guide
        return "\n".join(lines)

    # Render Context Hints
    # Displays actionable hints based on current player and floor state.
    # Params: game_state - GameState
    # Returns: str
    def render_context_hints(self, game_state):
        player = game_state.get_player_info()
        floor = game_state.get_current_floor_info()
        if player is None or floor is None:
            return ""
        lines = ["CONTEXT HINTS"]
        if game_state.is_game_over():
            lines.append("Run ended. Undo, load, start a new game, or quit.")
            return "\n".join(lines)
        if tuple(player.position) == floor.exit:
            lines.append("Exit reached: next floor")
        tile = game_state.get_game_tile_info(*player.position)
        if tile and tile.item_list:
            lines.append("Loot here: pickup 1 <item_id>")
        if player.health < player.max_health / 2:
            lines.append("Low health: check your backpack for healing consumables.")
        if isinstance(player, MageInfo) and player.mana < player.max_mana / 4:
            lines.append("Low mana: check your backpack for mana consumables.")
        if len(lines) == 1:
            lines.append("Explore toward the exit; use map to see the full floor.")
        return "\n".join(lines)

    # Render Title Screen
    # Displays the startup options without changing game state.
    # Params: None
    # Returns: str
    def render_title_screen(self):
        return (
            self.render_header()
            + "\n"
            + "\n".join(
                [
                    "new game <width> <height> <warrior|mage> - Start a run",
                    "Example: new game 15 15 warrior",
                    "load <filename> - Continue a saved run",
                    "multiplayer - Continue to multiplayer menu",
                    "quit - Exit game",
                ]
            )
        )

    # Render Multiplayer Menu
    # Displays menu for multiplayer screen
    # Params:   None
    # Returns: string
    def render_multiplayer_menu(self):
        return (
            self.render_header()
            + "\n"
            + "\n".join(
                [
                    "create <servername> - Host a multiplayer game",
                    "join <servername> - Join a multiplayer game",
                    "return - Return to main menu",
                    "quit - Exit game",
                ]
            )
        )

    # Render UI
    # Generates the complete dungeon gameplay interface
    # Params: game_state - GameState - Current game state
    # Returns: str - Rendered dungeon UI
    def render_action_log(self, game_state):
        entries = game_state.get_action_log()
        if not entries:
            return ""
        return "RECENT ACTIONS\n" + "\n".join(
            f"[Turn {turn}] {message}" for turn, message in entries
        )

    def render_ui(self, game_state):

        # Ensure map exists
        if not game_state.is_map_created():
            raise ValueError("Map does not exist!")

        # Ensure dungeon run exists
        elif game_state.get_current_floor_info() is None:
            raise ValueError("Dungeon run does not exist!")

        # Store UI sections
        sections = [
            self.render_header(),
            self.render_player_hud(game_state),
            self.render_active_modifiers(game_state),
            self.render_status_effects(game_state),
            self.__map_renderer.render_viewport(game_state),
            self.render_available_movement_positions(game_state),
            self.render_entities(game_state),
            self.render_dungeon_information(game_state),
            self.render_current_tile_items(game_state),
            self.render_equipment(game_state),
            self.render_backpack(game_state),
            self.render_action_log(game_state),
            self.render_context_hints(game_state),
            self.render_command_guide(game_state),
        ]

        # Remove empty sections
        sections = [section for section in sections if section]

        # Join all UI sections
        return (
            "\n"
            + ("\n" + self.SUB_SEPARATOR + "\n").join(sections)
            + "\n"
            + self.SEPARATOR
        )

    # Render Current Tile Items
    # Displays all items located on the player's current tile
    # Params: game_state - GameState - Current game state
    # Returns: str - Rendered tile item information
    def render_current_tile_items(self, game_state):

        # Get player information
        player_info = game_state.get_player_info()

        # Ensure player exists
        if player_info is None:
            return ""

        # Get player position
        x, y = player_info.position

        # Get current tile information
        tile_info = game_state.get_game_tile_info(x, y)

        # Ensure tile exists
        if tile_info is None:
            return ""

        # Store tile item information
        lines = [f"ITEMS ON CURRENT TILE ({len(tile_info.item_list)})"]

        # Ensure items exist
        if not tile_info.item_list:

            lines.append("No items on current tile.")

            return "\n".join(lines)

        # Iterate through tile items
        for item in tile_info.item_list:

            lines.append(f"[{item.item_id}] {item.rarity} {item.name}")

        # Display pickup command syntax
        if not game_state.is_game_over():

            lines.append(f"Pick up using: pickup {player_info.id} <item_id>")

        return "\n".join(lines)

    # Render Goodbye Screen
    # Generates the farewell screen when exiting the game.
    # Params: None
    # Returns: str - Rendered goodbye screen
    def render_goodbye_screen(self):
        width = 120

        return "\n".join(
            [
                "=" * width,
                "",
                "TEXT-BASED RPG".center(width),
                "",
                "THANKS FOR PLAYING!".center(width),
                "",
                "Your adventure ends here...".center(width),
                "for now.".center(width),
                "",
                "=" * width,
                "Created by Tony Pescatore".center(width),
                "=" * width,
            ]
        )


# Is Interactive Terminal
# Checks both streams to preserve redirected input and output.
# Params: None
# Returns: bool
def is_interactive_terminal():
    return sys.stdin.isatty() and sys.stdout.isatty()


# Clear Interactive Screen
# Clears only an interactive terminal.
# Params: None
# Returns: None
def clear_interactive_screen():
    if is_interactive_terminal():
        if os.name == "nt":
            os.system("cls")
        else:
            print("\033[2J\033[H", end="", flush=True)

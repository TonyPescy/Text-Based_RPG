"""
Author: Tony Pescatore
Major: Computer Science
Creation Date: December 4, 2026
Due Date: Multiple Due Dates
Course: CPSC 520
Professor: Dr. Schwesinger
Assignment: Text Based RPG
Filename: dungeon_map_renderer.py
Purpose: Houses dungeon map rendering logic.
"""


# Dungeon Map Renderer Class
class DungeonMapRenderer:

    # Constants
    TILE_SPACING = " "

    # Terrain symbols
    TERRAIN_SYMBOLS = {
        "wall": "#",
        "floor": ".",
        "shallowwater": "~",
        "forest": "T",
    }

    # Entity symbols
    ENTITY_SYMBOLS = {
        "warrior": "@",
        "mage": "@",
        "goblin": "G",
        "skeleton": "S",
        "ogre": "O",
    }

    # Other symbols
    ENTRANCE_SYMBOL = "<"
    EXIT_SYMBOL = ">"
    LOOT_SYMBOL = "$"
    DEAD_SYMBOL = "X"
    UNKNOWN_SYMBOL = "?"

    # Get Tile Symbol
    # Determines which symbol should represent a tile
    # Params:   game_state - GameState - Current game state
    #           floor_info - DungeonFloorInfo or None
    #           x/y - ints - Tile coordinates
    # Returns: str - Symbol representing the tile
    def get_tile_symbol(self, game_state, floor_info, x, y):

        # Get tile information
        tile_info = game_state.get_game_tile_info(x, y)

        # Ensure tile exists
        if tile_info is None:
            return self.UNKNOWN_SYMBOL

        # Check for entities occupying the tile
        if len(tile_info.occupants) > 0:

            # Get occupying entity
            entity_id = tile_info.occupants[0]
            entity = game_state.get_entity_from_list(entity_id)

            # Ensure entity exists
            if entity is not None:

                # Get entity information
                entity_info = entity.get_info()

                # Check if entity is dead
                if not entity.is_alive():
                    return self.DEAD_SYMBOL

                # Return symbol corresponding to entity type
                return self.ENTITY_SYMBOLS.get(
                    entity_info.e_type.lower(),
                    self.UNKNOWN_SYMBOL,
                )

        # Check for dungeon entrance and exit
        if floor_info is not None:

            # Check if tile is entrance
            if (x, y) == floor_info.entrance:
                return self.ENTRANCE_SYMBOL

            # Check if tile is exit
            elif (x, y) == floor_info.exit:
                return self.EXIT_SYMBOL

        # Check if tile contains loot
        if len(tile_info.item_list) > 0:
            return self.LOOT_SYMBOL

        # Return symbol corresponding to terrain type
        return self.TERRAIN_SYMBOLS.get(
            tile_info.tile_type.lower(),
            self.UNKNOWN_SYMBOL,
        )

    # Render Map
    # Generates a string representation of the current dungeon map
    # Params: game_state - GameState - Current game state
    # Returns: str - Rendered dungeon map
    def render_map(self, game_state, bounds=None):

        # Ensure map exists
        if not game_state.is_map_created():
            raise ValueError("Map does not exist!")

        # Get grid dimensions
        width, height = game_state.get_grid_dimensions()

        x0, y0, x1, y1 = bounds if bounds is not None else (0, 0, width, height)

        # Get dungeon floor information
        floor_info = game_state.get_current_floor_info()

        # Store all lines of rendered map
        lines = []

        # Get current turn number
        turn_number = game_state.get_game_state_info()[0]

        # Display floor and turn information
        if floor_info is not None:
            lines.append(
                f"Dungeon Floor {floor_info.floor_number}" f" - Turn {turn_number}"
            )

        # Display information for standalone maps
        else:
            lines.append(f"Game Map - Turn {turn_number}")

        # Add empty line before map
        lines.append("")

        # Add horizontal coordinate labels
        lines.append(
            "    " + self.TILE_SPACING.join(str(x // 10) for x in range(x0, x1))
        )
        lines.append(
            "    " + self.TILE_SPACING.join(str(x % 10) for x in range(x0, x1))
        )

        # Iterate over each row of the grid
        for y in range(y0, y1):

            # Store symbols for current row
            row = []

            # Iterate over each column of the grid
            for x in range(x0, x1):

                # Get symbol representing current tile
                symbol = self.get_tile_symbol(
                    game_state,
                    floor_info,
                    x,
                    y,
                )

                # Add symbol to current row
                row.append(symbol)

            # Add vertical coordinate label and completed row
            lines.append(f"{y:02d}  " + self.TILE_SPACING.join(row))

        # Add empty line before legend
        lines.append("")

        # Add map legend
        lines.append("Legend:")
        lines.append("@ = Player | G = Goblin | S = Skeleton | O = Ogre")
        lines.append("# = Wall | . = Floor | ~ = Water | T = Forest")
        lines.append("$ = Loot | X = Dead Entity")
        lines.append("< = Entrance | > = Exit | ? = Unknown")

        # Return completed map as a single string
        return "\n".join(lines)

    # Render Viewport
    # Displays a bounded window around the player, retaining world coordinates.
    # Params: game_state - GameState; size - int - Window side length
    # Returns: str - Rendered viewport
    def render_viewport(self, game_state, size=11):
        if not game_state.is_map_created():
            raise ValueError("Map does not exist!")
        player = game_state.get_player_info()
        if player is None:
            return self.render_map(game_state)
        width, height = game_state.get_grid_dimensions()
        x, y = player.position
        x0 = max(0, min(x - size // 2, width - size))
        y0 = max(0, min(y - size // 2, height - size))
        return self.render_map(
            game_state, (x0, y0, min(width, x0 + size), min(height, y0 + size))
        )

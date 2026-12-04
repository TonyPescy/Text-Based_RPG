"""
Author: Tony Pescatore
Major: Computer Science
Creation Date: December 2, 2026
Due Date: Multiple Due Dates
Course: CPSC 520
Professor: Dr. Schwesinger
Assignment: Text Based RPG
Filename: dungeon_population_manager.py
Purpose: Houses enemy and loot generation logic for dungeon floors.
"""

# Imports
import random
import equipment


# Dungeon Population Manager Class
class DungeonPopulationManager:

    # Constants
    ENEMY_SPAWN_PERCENTAGE = 0.04
    LOOT_SPAWN_PERCENTAGE = 0.02
    MIN_ENEMY_SPAWN_DISTANCE = 3

    # Rarity weights for the first dungeon floor
    BASE_RARITY_WEIGHTS = {
        "Common": 40,
        "Uncommon": 25,
        "Rare": 15,
        "Epic": 9,
        "Ancient": 5,
        "Unique": 3,
        "Legendary": 2,
        "Exotic": 1,
    }

    # Rarity weights for the maximum scaling floor
    MAX_RARITY_WEIGHTS = {
        "Common": 1,
        "Uncommon": 3,
        "Rare": 6,
        "Epic": 10,
        "Ancient": 15,
        "Unique": 20,
        "Legendary": 25,
        "Exotic": 20,
    }

    # Floor at which rarity scaling stops - 25 so that effects are felt by the player during testing (WILL BE CHANGED DURING BALANCING)
    MAX_RARITY_SCALING_FLOOR = 25

    # Available equipment for randomized dungeon loot
    LOOT_POOL = (
        "IronSword",
        "CursedDagger",
        "MageStaff",
        "IronChestplate",
        "LeatherTunic",
        "ScoutArmor",
        "RingOfTheSorcerer",
        "AmuletOfVitality",
        "RingOfHaste",
        "SmallHealthPotion",
        "GreaterHealthPotion",
        "SuperiorHealthPotion",
        "ManaPotion",
        "TurtleMasterPotion",
    )

    # Enemy loot drop chances
    ENEMY_LOOT_DROP_CHANCES = {
        "Goblin": 20,
        "Skeleton": 35,
        "Ogre": 70,
    }

    # Enemy stat percentage increases per additional dungeon floor
    ENEMY_STAT_SCALING = {
        "Health": 5,
        "Attack": 3,
        "Defence": 2,
    }

    # Init
    # Initializes Dungeon Population Manager instance
    # Params: None
    # Returns: None
    def __init__(self):
        self.__rng = random.Random()

    # Get Rarity Weights
    # Calculates equipment rarity weights based on current dungeon floor
    # Params: floor_number - int - Current dungeon floor number
    # Returns: rarity_weights - dict - Calculated rarity weights
    def get_rarity_weights(self, floor_number):

        # Ensure floor number is valid
        if (
            not isinstance(floor_number, int)
            or isinstance(floor_number, bool)
            or floor_number < 1
        ):
            raise ValueError("Invalid floor number!")

        # Calculate progression between 0.0 and 1.0
        progression = min(
            1.0,
            (floor_number - 1) / (self.MAX_RARITY_SCALING_FLOOR - 1),
        )

        # Store calculated rarity weights
        rarity_weights = {}

        # Calculate adjusted weight for each rarity
        for rarity, base_weight in self.BASE_RARITY_WEIGHTS.items():

            # Get maximum weight for current rarity
            max_weight = self.MAX_RARITY_WEIGHTS[rarity]

            # Interpolate between starting and maximum weights
            rarity_weights[rarity] = (
                base_weight + (max_weight - base_weight) * progression
            )

        # Return calculated rarity weights
        return rarity_weights

    # Roll Rarity
    # Randomly selects equipment rarity based on dungeon floor
    # Params: floor_number - int - Current dungeon floor number
    # Returns: str - Randomly selected rarity
    def roll_rarity(self, floor_number):

        # Get adjusted rarity weights
        rarity_weights = self.get_rarity_weights(floor_number)

        # Randomly select rarity using adjusted weights
        return self.__rng.choices(
            list(rarity_weights.keys()),
            weights=list(rarity_weights.values()),
            k=1,
        )[0]

    # Get Enemy Weights
    # Determines enemy spawn weights based on dungeon floor
    # Params: floor_number - int - Current dungeon floor number
    # Returns: dict - Enemy types and their spawn weights
    def get_enemy_weights(self, floor_number):

        # Ensure floor number is valid
        if (
            not isinstance(floor_number, int)
            or isinstance(floor_number, bool)
            or floor_number < 1
        ):
            raise ValueError("Invalid floor number!")

        # Floors 1 and 2
        elif floor_number <= 2:
            return {
                "Goblin": 70,
                "Skeleton": 30,
                "Ogre": 0,
            }

        # Floors 3 through 5
        elif floor_number <= 5:
            return {
                "Goblin": 50,
                "Skeleton": 40,
                "Ogre": 10,
            }

        # Floors 6 through 9
        elif floor_number <= 9:
            return {
                "Goblin": 35,
                "Skeleton": 40,
                "Ogre": 25,
            }

        # Floors 10 and above
        else:
            return {
                "Goblin": 10,
                "Skeleton": 40,
                "Ogre": 50,
            }

    # Roll Enemy
    # Randomly selects enemy type based on dungeon floor
    # Params: floor_number - int - Current dungeon floor number
    # Returns: str - Randomly selected enemy type
    def roll_enemy(self, floor_number):

        # Get adjusted enemy weights
        enemy_weights = self.get_enemy_weights(floor_number)

        # Randomly select enemy using adjusted weights
        return self.__rng.choices(
            list(enemy_weights.keys()),
            weights=list(enemy_weights.values()),
            k=1,
        )[0]

        # Get Valid Spawn Positions

    # Finds passable and unoccupied positions for enemy and loot generation
    # Params: game_state - GameState - Current game state
    # Returns: positions - list - Valid spawn coordinates
    def get_valid_spawn_positions(self, game_state):

        # Get current dungeon floor information
        floor_info = game_state.get_current_floor_info()

        # Ensure a dungeon floor exists
        if floor_info is None:
            raise ValueError("Cannot populate without an active dungeon floor!")

        # Store valid spawn positions
        positions = []

        # Iterate through every tile on the dungeon floor
        for x in range(floor_info.width):
            for y in range(floor_info.height):

                # Current tile position
                position = (x, y)

                # Prevent spawning on entrance or exit
                if position in (floor_info.entrance, floor_info.exit):
                    continue

                # Skip non-passable tiles
                elif not game_state.is_tile_passable(x, y):
                    continue

                # Skip occupied tiles
                elif game_state.is_grid_tile_occupied(x, y):
                    continue

                # Get current tile information
                tile_info = game_state.get_game_tile_info(x, y)

                # Skip tiles already containing loot
                if len(tile_info.item_list) > 0:
                    continue

                # Add valid spawn position
                positions.append(position)

        # Return all valid spawn positions
        return positions

    # Populate Floor
    # Populates the current dungeon floor with enemies and randomized loot
    # Params: game_state - GameState - Current game state
    # Returns: population_info - dict - Number of enemies and items spawned
    def populate_floor(self, game_state):

        # Get current dungeon floor information
        floor_info = game_state.get_current_floor_info()

        # Ensure a dungeon floor exists
        if floor_info is None:
            raise ValueError("Cannot populate without an active dungeon floor!")

        # Ensure entrance and exit exist
        elif floor_info.entrance is None or floor_info.exit is None:
            raise ValueError("Dungeon floor must have an entrance and exit!")

        # Get current floor number
        floor_number = floor_info.floor_number

        # Get entrance coordinates
        entrance_x, entrance_y = floor_info.entrance

        # Get all valid spawn positions
        valid_positions = self.get_valid_spawn_positions(game_state)

        # Count all passable tiles
        passable_tile_count = 0

        for x in range(floor_info.width):
            for y in range(floor_info.height):

                if game_state.is_tile_passable(x, y):
                    passable_tile_count += 1

        # Calculate number of enemies to generate
        enemy_count = max(
            1,
            int(passable_tile_count * self.ENEMY_SPAWN_PERCENTAGE),
        )

        # Calculate number of items to generate
        loot_count = max(
            1,
            int(passable_tile_count * self.LOOT_SPAWN_PERCENTAGE),
        )

        # Store valid enemy spawn positions
        enemy_positions = []

        # Determine which positions are far enough from entrance
        for x, y in valid_positions:

            # Calculate Manhattan distance from entrance
            distance = abs(x - entrance_x) + abs(y - entrance_y)

            # Ensure enemy is far enough from entrance
            if distance >= self.MIN_ENEMY_SPAWN_DISTANCE:
                enemy_positions.append((x, y))

        # Prevent spawning more enemies than available positions
        enemy_count = min(enemy_count, len(enemy_positions))

        # Randomly select unique enemy spawn positions
        selected_enemy_positions = self.__rng.sample(
            enemy_positions,
            enemy_count,
        )

        # Track successful spawns
        enemies_spawned = 0
        loot_spawned = 0

        # Spawn enemies
        for x, y in selected_enemy_positions:

            # Randomly select enemy type based on floor number
            enemy_type = self.roll_enemy(floor_number)

            # Spawn enemy through GameState
            entity_id = game_state.spawn_entity(
                x,
                y,
                enemy_type.lower(),
            )

            # Ensure enemy was successfully spawned
            if entity_id is None:
                raise RuntimeError("Failed to spawn dungeon enemy!")

            # Increment number of spawned enemies
            enemies_spawned += 1

        # Get remaining valid spawn positions after enemy generation
        loot_positions = self.get_valid_spawn_positions(game_state)

        # Prevent spawning more loot than available positions
        loot_count = min(loot_count, len(loot_positions))

        # Randomly select unique loot spawn positions
        selected_loot_positions = self.__rng.sample(
            loot_positions,
            loot_count,
        )

        # Spawn randomized loot
        for x, y in selected_loot_positions:

            # Randomly select equipment type
            item_name = self.__rng.choice(self.LOOT_POOL)

            # Randomly select rarity based on floor number
            rarity = self.roll_rarity(floor_number)

            # Spawn equipment through GameState
            game_state.spawn_loot(
                x,
                y,
                item_name,
                rarity,
            )

            # Increment number of spawned items
            loot_spawned += 1

        # Return population information
        return {
            "enemies_spawned": enemies_spawned,
            "loot_spawned": loot_spawned,
        }

    # Roll Enemy Loot
    # Determines whether an enemy drops loot and generates the item name and rarity
    # Params:   enemy_type - str - Type of defeated enemy
    #           floor_number - int - Current dungeon floor number
    # Returns: tuple or None - Item name and rarity if loot is dropped
    def roll_enemy_loot(self, enemy_type, floor_number):

        # Normalize enemy type
        enemy_type = enemy_type.capitalize()

        # Ensure enemy type can drop loot
        if enemy_type not in self.ENEMY_LOOT_DROP_CHANCES:
            return None

        # Get enemy loot drop chance
        drop_chance = self.ENEMY_LOOT_DROP_CHANCES[enemy_type]

        # Roll for loot drop
        if self.__rng.randint(1, 100) > drop_chance:
            return None

        # Randomly select equipment type
        item_name = self.__rng.choice(self.LOOT_POOL)

        # Roll rarity based on current dungeon floor
        rarity = self.roll_rarity(floor_number)

        # Return generated loot information
        return (item_name, rarity)

    # Get Enemy Scaling Buff
    # Creates a permanent enemy stat buff based on dungeon floor
    # Params: floor_number - int - Current dungeon floor number
    # Returns: dict or None - Enemy scaling buff
    def get_enemy_scaling_buff(self, floor_number):

        # Ensure floor number is valid
        if (
            not isinstance(floor_number, int)
            or isinstance(floor_number, bool)
            or floor_number < 1
        ):
            raise ValueError("Invalid floor number!")

        # No scaling applied on first floor
        if floor_number == 1:
            return None

        # Calculate number of floors beyond first floor
        floor_multiplier = floor_number - 1

        # Store calculated stat modifiers
        percent_modifiers = {}

        # Calculate percentage bonus for each stat
        for stat, scaling in self.ENEMY_STAT_SCALING.items():

            percent_modifiers[stat] = scaling * floor_multiplier

        # Create permanent dungeon scaling buff
        return {
            "Name": "Dungeon Scaling",
            "Effects": {
                "Flat_modifiers": {},
                "Percent_modifiers": percent_modifiers,
            },
            "Turns": -1,
        }

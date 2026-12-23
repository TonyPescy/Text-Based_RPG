"""
Author: Tony Pescatore
Major:  Computer Science
Creation Date: November 11, 2026
Due Date: Multiple Due Dates
Course: CPSC 520
Professor: Dr. Schwesinger
Assignment: Text Based RPG
Filename: entity_state_manager.py
Purpose: Houses all functions necessary for proper entity state management in the game
"""

# Imports
from domain_library import AttackTypes, MELEE_RANGE, RANGED_RANGE
from .entity_state import DefendingState, AttackingState, FleeingState


# Entity State Manager
class EntityStateManager:

    # Supported behavioral states
    STATE_CLASSES = {
        "Defending": DefendingState,
        "Attacking": AttackingState,
        "Fleeing": FleeingState,
    }

    # Valid behavioral state transitions
    VALID_TRANSITIONS = {
        "Defending": ("Attacking", "Fleeing"),
        "Attacking": ("Defending", "Fleeing"),
        "Fleeing": ("Defending", "Attacking"),
    }

    # Initialize
    # Initializes the entity state manager with an initial state
    # Params: entity - Entity - entity
    #         game_state - GameState - current game world
    #         initial_state - EntityState - initial behavioral state
    # Returns: None
    def __init__(self, entity, game_state, initial_state, restoring=False):
        # Ensure initial state belongs to this state machine
        if type(initial_state) is not self.STATE_CLASSES.get(initial_state.get_name()):
            raise ValueError("Invalid initial entity state!")

        self.__entity = entity
        self.__game_state = game_state
        self.__current_state = initial_state
        self.__can_retreat = True

        # Only enter state during normal initialization
        if not restoring:
            self.__current_state.enter(self)

    # Can Retreat
    # Checks whether the enemy can retreat again
    # Params: None
    # Returns: bool
    def can_retreat(self):
        return self.__can_retreat

    # Set Retreat Available
    # Updates retreat availability after fleeing or attacking
    # Params: available - bool - retreat availability
    # Returns: None
    def set_retreat_available(self, available):
        if type(available) is not bool:
            raise ValueError("Invalid retreat availability!")
        self.__can_retreat = available

    # Transition To
    # Transitions the entity from its current state to a new state
    # Params: new_state - EntityState - state to transition into
    # Returns: None
    def transition_to(self, new_state):
        # Check if transition is valid
        if not self.is_valid_transition(new_state):
            raise ValueError("Invalid state transition!")

        # Exit current state
        self.__current_state.exit(self)

        # Set new state
        self.__current_state = new_state

        # Enter new state
        self.__current_state.enter(self)

    # Is Valid Transition
    # Checks whether the requested state transition is allowed
    # Params: new_state - EntityState - requested destination state
    # Returns: is_valid - Bool - whether the transition is allowed
    def is_valid_transition(self, new_state):
        # Get state names
        current_name = self.__current_state.get_name()
        new_name = new_state.get_name()

        # Ensure state belongs to this state machine
        if type(new_state) is not self.STATE_CLASSES.get(new_name):
            return False

        # Check whether transition is allowed
        return new_name in self.VALID_TRANSITIONS.get(
            current_name,
            (),
        )

    # Update
    # Executes the active state's behavior and evaluates transition triggers
    # Params: None
    # Returns: command - String - action performed by the entity
    def update(self):
        return self.__current_state.update(self)

    # Get Current State
    # Gets the entity's current behavioral state
    # Params: None
    # Returns: current_state - EntityState - active behavioral state
    def get_current_state(self):
        return self.__current_state

    # Get Entity
    # Returns the entity
    # Params: None
    # Returns the entity managed by this state manager
    def get_entity(self):
        return self.__entity

    # Get Game State
    # Returns the game state associated with this manager
    # Params: None
    # Returns: GameState - current game state
    def get_game_state(self):
        return self.__game_state

    # Get Current State Name
    # Gets the name of the entity's current behavioral state
    # Params: None
    # Returns: name - String - current state name
    def get_current_state_name(self):
        return self.__current_state.get_name()

    # Get Entity Info
    # Gets the information of the entity controlled by this manager
    # Params: None
    # Returns: entity_info - EntityInfo - information about the entity
    def get_entity_info(self):
        return self.__entity.get_info()

    # Get Nearest Player
    # Finds the nearest living player-controlled entity
    # Params: None
    # Returns: player_info - EntityInfo | None - nearest player information
    def get_nearest_player(self):
        return self.__game_state.get_nearest_player(self.__entity.get_info())

    # Get Distance To Player
    # Gets the shortest reachable distance to the target player
    # Params: player_info - EntityInfo - target player
    # Returns: distance - int/None - distance or None if unreachable
    def get_distance_to_player(self, player_info):
        entity_info = self.get_entity_info()

        return self.__game_state.get_distance_between_entities(
            entity_info,
            player_info,
        )

    # Attack Target
    # Makes the entity attack another entity
    # Params: target_id - int - target entity ID
    # Returns: damage - int - damage dealt
    def attack_target(self, target_id):
        entity_info = self.get_entity_info()

        return self.__game_state.attack_entity(
            entity_info.id,
            target_id,
        )

    # Move Toward Target
    # Moves the entity toward its target using A* pathfinding
    # Stops when within attack range or movement speed is exhausted
    # Params: target_info - EntityInfo - target player information
    # Returns: bool - True if movement was successful, False otherwise
    def move_toward_target(self, target_info):
        # Get entity information
        entity_info = self.get_entity_info()

        # Get shortest path to target
        path = self.__game_state.get_shortest_path_between_entities(
            entity_info,
            target_info,
        )

        # Check if path exists
        if path is None or len(path) < 2:
            return False

        # Get attack range
        if entity_info.attack_type == AttackTypes.RANGED:
            attack_range = RANGED_RANGE
        else:
            attack_range = MELEE_RANGE

        # Get maximum movement distance
        movement_speed = max(0, int(entity_info.speed))

        # Track best position
        best_position = None

        # Check each tile along path
        for step in range(1, min(movement_speed, len(path) - 1) + 1):
            # Get position along path
            next_x, next_y = path[step]

            # Stop before occupied tile
            if self.__game_state.is_grid_tile_occupied(next_x, next_y):
                break

            # Update best position
            best_position = [next_x, next_y]

            # Stop once within attack range
            if self.__game_state.is_within_range(
                next_x,
                next_y,
                target_info.position[0],
                target_info.position[1],
                attack_range,
            ):
                break

        # No valid movement found
        if best_position is None:
            return False

        # Move entity to selected position
        self.__game_state.move_entity(
            entity_info.id,
            best_position[0],
            best_position[1],
        )

        return True

    # Move Away From Target
    # Moves the entity up to its effective speed away from the target
    # Uses GameState to find the best available escape position
    # Params: target_info - EntityInfo - threatening entity information
    # Returns: bool - True if movement was successful, False otherwise
    def move_away_from_target(self, target_info):
        # Get entity information
        entity_info = self.get_entity_info()

        # Ensure entity has enough movement speed
        if entity_info.speed < 1:
            return False

        # Get best escape position
        flee_position = self.__game_state.get_flee_position(
            entity_info,
            target_info,
        )

        # No valid escape position found
        if flee_position is None:
            return False

        # Move entity to escape position
        self.__game_state.move_entity(
            entity_info.id,
            flee_position[0],
            flee_position[1],
        )

        return True

    # Set Game State
    # Updates the GameState reference used by this manager
    # Params: game_state - GameState - current game state
    # Returns: None
    def set_game_state(self, game_state):
        self.__game_state = game_state

    # Is Target Within Attack Range
    # Determines whether a target is within the entity's attack range
    # Params: target_info - EntityInfo - Target entity information
    # Returns: bool - Whether target is within attack range
    def is_target_within_attack_range(self, target_info):

        # Get entity information
        entity_info = self.get_entity_info()

        # Determine attack range
        if entity_info.attack_type == AttackTypes.RANGED:
            attack_range = RANGED_RANGE
        else:
            attack_range = MELEE_RANGE

        # Use existing GameState range validation
        return self.__game_state.is_within_range(
            entity_info.position[0],
            entity_info.position[1],
            target_info.position[0],
            target_info.position[1],
            attack_range,
        )

    # Create State
    # Creates a supported behavioral state based on its name
    # Params: state_name - str - name of behavioral state
    # Returns: EntityState - newly created state
    @classmethod
    def create_state(cls, state_name):
        # Get state class
        state_class = cls.STATE_CLASSES.get(state_name)

        # Ensure state is supported
        if state_class is None:
            raise ValueError(f"Invalid entity state: {state_name}")

        # Create state instance
        return state_class()

    # Restore Previous State
    # Restores a previous behavioral state without transition restrictions
    # Params: previous_state - EntityState - previous behavioral state
    # Returns: None
    def restore_previous_state(self, previous_state):

        # Ensure state belongs to this state machine
        if type(previous_state) is not self.STATE_CLASSES.get(
            previous_state.get_name()
        ):
            raise ValueError("Invalid previous entity state!")

        # Exit current state
        self.__current_state.exit(self)

        # Restore previous state
        self.__current_state = previous_state

        # Enter previous state
        self.__current_state.enter(self)

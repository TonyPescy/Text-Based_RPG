"""
Author: Tony Pescatore
Major:  Computer Science
Creation Date: December 7, 2026
Due Date: Multiple Due Dates
Course: CPSC 520
Professor: Dr. Schwesinger
Assignment: Text Based RPG
Filename: ogre_state.py
Purpose: Houses all ogre state classes and methods.
"""

# Imports
from copy import deepcopy
from .entity_state import EntityState, DETECTION_RANGE

# Ogre Constants
RAGE_HEALTH_THRESHOLD = 0.5

# Ogre Raging Buff for Raging State - 25% more attack and 3 more speed
# -1 turns so buff remains active as long as the ogre is raging
RAGING_BUFF = {
    "Name": "Raging",
    "Effects": {
        "Flat_modifiers": {"Speed": 3},
        "Percent_modifiers": {"Attack": 25},
    },
    "Turns": -1,
}


# Ogre Defending State extends EntityState
class OgreDefendingState(EntityState):

    # Enter
    # Performs setup when entering the defending state
    # Params: context - OgreStateManager - state manager
    # Returns: None
    def enter(self, context):
        pass

    # Update
    # Checks for nearby players and rage conditions
    # Params: context - OgreStateManager - state manager
    # Returns: str - action performed
    def update(self, context):

        # Get entity information
        entity_info = context.get_entity_info()

        # Calculate health percentage
        health_percentage = (
            entity_info.health / entity_info.max_health
            if entity_info.max_health > 0
            else 0
        )

        # Transition to raging when health is low
        if health_percentage < RAGE_HEALTH_THRESHOLD:
            context.transition_to(RagingState())
            return "Defending -> Raging"

        # Find nearest player
        player = context.get_nearest_player()

        # No player found
        if player is None:
            return "Defending"

        # Get distance to player
        distance = context.get_distance_to_player(player)

        # Player is within detection range
        if distance is not None and distance <= DETECTION_RANGE:
            context.transition_to(OgreAttackingState())
            return "Defending -> Attacking"

        return "Defending"

    # Exit
    # Performs cleanup when leaving the defending state
    # Params: context - OgreStateManager - state manager
    # Returns: None
    def exit(self, context):
        pass

    # Get Name
    # Gets the name of the current state
    # Params: None
    # Returns: str - state name
    def get_name(self):
        return "Defending"


# Ogre Attacking State extends EntityState
class OgreAttackingState(EntityState):

    # Enter
    # Performs setup when entering the attacking state
    # Params: context - OgreStateManager - state manager
    # Returns: None
    def enter(self, context):
        pass

    # Update
    # Executes attacking behavior and checks rage conditions
    # Params: context - OgreStateManager - state manager
    # Returns: str - action performed
    def update(self, context):

        # Get entity information
        entity_info = context.get_entity_info()

        # Calculate health percentage
        health_percentage = (
            entity_info.health / entity_info.max_health
            if entity_info.max_health > 0
            else 0
        )

        # Transition to raging when health is low
        if health_percentage < RAGE_HEALTH_THRESHOLD:
            context.transition_to(RagingState())
            return "Attacking -> Raging"

        # Find nearest player
        player = context.get_nearest_player()

        # No player found
        if player is None:
            context.transition_to(OgreDefendingState())
            return "Attacking -> Defending"

        # Get movement distance using A*
        movement_distance = context.get_distance_to_player(player)

        # Attack if target is within attack range
        if context.is_target_within_attack_range(player):
            context.attack_target(player.id)
            return "Attacking -> Attack Made"

        # Target is unreachable or outside detection range
        if movement_distance is None or movement_distance > DETECTION_RANGE:
            context.transition_to(OgreDefendingState())
            return "Attacking -> Defending"

        # Move toward target
        if context.move_toward_target(player):
            return "Attacking -> Moving Towards Player"

        return "Attacking"

    # Exit
    # Performs cleanup when leaving the attacking state
    # Params: context - OgreStateManager - state manager
    # Returns: None
    def exit(self, context):
        pass

    # Get Name
    # Gets the name of the current state
    # Params: None
    # Returns: str - state name
    def get_name(self):
        return "Attacking"


# Raging State extends EntityState
class RagingState(EntityState):

    # Enter
    # Applies the Ogre's raging buff
    # Params: context - OgreStateManager - state manager
    # Returns: None
    def enter(self, context):

        # Get Ogre entity
        entity = context.get_entity()

        # Check if Raging buff already exists
        has_raging_buff = any(
            dict(buff).get("Name") == "Raging" for buff in entity.get_info().temp_buffs
        )

        # Apply buff only if it does not already exist
        if not has_raging_buff:
            entity.add_temp_buff(deepcopy(RAGING_BUFF))

        # Recalculate stats when GameState is available
        if context.get_game_state() is not None:
            entity.update_stats(context.get_game_state())

    # Update
    # Aggressively pursues and attacks players
    # Params: context - OgreStateManager - state manager
    # Returns: str - action performed
    def update(self, context):

        # Get entity information
        entity_info = context.get_entity_info()

        # Calculate health percentage
        health_percentage = (
            entity_info.health / entity_info.max_health
            if entity_info.max_health > 0
            else 0
        )

        # Stop raging once health recovers
        if health_percentage >= RAGE_HEALTH_THRESHOLD:
            context.transition_to(OgreAttackingState())
            return "Raging -> Attacking"

        # Find nearest player
        player = context.get_nearest_player()

        # No player found
        if player is None:
            return "Raging"

        # Get movement distance using A*
        movement_distance = context.get_distance_to_player(player)

        # Attack if target is within attack range
        if context.is_target_within_attack_range(player):
            context.attack_target(player.id)
            return "Raging -> Attack Made"

        # Target is unreachable
        if movement_distance is None:
            return "Raging"

        # Move toward target
        if context.move_toward_target(player):
            return "Raging -> Moving Towards Player"

        return "Raging"

    # Exit
    # Removes the Ogre's raging buff
    # Params: context - OgreStateManager - state manager
    # Returns: None
    def exit(self, context):

        # Get Ogre entity
        entity = context.get_entity()

        # Remove Raging buff
        entity.remove_temp_buffs(["Raging"])

        # Recalculate stats
        if context.get_game_state() is not None:
            entity.update_stats(context.get_game_state())

    # Get Name
    # Gets the name of the current state
    # Params: None
    # Returns: str - state name
    def get_name(self):
        return "Raging"

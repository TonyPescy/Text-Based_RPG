"""
Author: Tony Pescatore
Major:  Computer Science
Creation Date: December 7, 2026
Due Date: Multiple Due Dates
Course: CPSC 520
Professor: Dr. Schwesinger
Assignment: Text Based RPG
Filename: ogre_state_manager.py
Purpose: Manages all ogre state classes and methods.
"""

# Imports
from entity_state_manager import EntityStateManager
from ogre_state import (
    OgreDefendingState,
    OgreAttackingState,
    RagingState,
)


# Ogre State Manager extends EntityStateManager
class OgreStateManager(EntityStateManager):

    # Supported Ogre behavioral states
    STATE_CLASSES = {
        "Defending": OgreDefendingState,
        "Attacking": OgreAttackingState,
        "Raging": RagingState,
    }

    # Valid Ogre behavioral state transitions
    VALID_TRANSITIONS = {
        "Defending": ("Attacking", "Raging"),
        "Attacking": ("Defending", "Raging"),
        "Raging": ("Attacking", "Defending"),
    }

    # Create State
    # Creates a supported Ogre behavioral state
    # Params: state_name - str - name of behavioral state
    # Returns: EntityState - newly created state
    @classmethod
    def create_state(cls, state_name):

        # Ogres cannot enter the fleeing state
        if state_name == "Fleeing":
            raise ValueError("Ogres cannot enter the Fleeing state!")

        return super().create_state(state_name)

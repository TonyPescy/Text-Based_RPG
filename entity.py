"""
Author: Tony Pescatore
Major:  Computer Science
Creation Date: September 19, 2026
Due Date: Multiple Due Dates
Course: CPSC 520
Professor: Dr. Schwesinger
Assignment: Text Based RPG
Filename: entity.py
Purpose: Houses all functions necessary for proper entity handling and logic in the game
"""

# imports
from copy import deepcopy
import domain_library as dl
from equipment import Equipment
from dataclasses import dataclass
from entity_state_manager import EntityStateManager
import equipment
from entity_state_manager import EntityStateManager
from ogre_state_manager import OgreStateManager


# Data class for entity stats
@dataclass
class EntityInfo:
    id: int
    e_type: str
    position: tuple
    health: int
    max_health: int
    attack: int
    defence: int
    speed: int
    inventory: tuple
    active_modifiers: tuple  # tuple of two dictionaries - flat and percent modifiers
    backpack: tuple
    attack_type: str
    temp_buffs: tuple
    state_manager: str


# Entity class with all methods needed for entities
class Entity:

    # Base Modifiers for all Entities
    # BASE_MODIFIERS = {"Flat_modifiers": {}, "Percent_modifiers": {}}

    # Backpack Size
    BACKPACK_SIZE = 5

    # Initialize Entity Class with id, type, position, health, attack, defence, speed, inventory, active_modifiers
    def __init__(
        self,
        id,
        e_type,
        position,
        health,
        max_health,
        attack,
        defence,
        speed,
        inventory,
        active_modifiers,
        backpack,
        attack_type,
    ):
        self.__id = id
        self.__e_type = e_type
        self.__position = deepcopy(position)
        self.__health = health
        self.__max_health = max_health
        self.__attack = attack
        self.__defence = defence
        self.__speed = speed
        self.__inventory = list(inventory)
        self.__active_modifiers = deepcopy(active_modifiers)
        self.__backpack = []

        # Add existing equipment
        for item in backpack:
            self.add_item_to_backpack(item)

        self.__attack_type = attack_type
        self.__temp_buffs = []  # temp buffs list of dictionarys
        self.__state_manager = None

        # Temp Buffs Structure
        """
        {
            "Name": consumable.name,
            "Effects": consumable.over_time_effects,
            "Turns": consumable.duration,
        } x number of temp buffs
        """

    # Get State Manager Class
    # Gets the state manager class associated with this entity
    # Params: None
    # Returns: type/None - state manager class
    def get_state_manager_class(self):
        return None

    # Get Info
    # Gets all relevant info of the entity and returns them
    # Params: None
    # Returns: EntityInfo - all info for current entity
    def get_info(self):
        if self.__state_manager is not None:
            temp_state_manager = self.__state_manager.get_current_state_name()
        else:
            temp_state_manager = None

        return EntityInfo(
            id=self.__id,
            e_type=self.__e_type,
            position=tuple(self.__position),
            health=self.__health,
            max_health=self.__max_health,
            attack=self.__attack,
            defence=self.__defence,
            speed=self.__speed,
            inventory=tuple(item.get_info() for item in self.__inventory),
            active_modifiers=tuple(
                (
                    (
                        "Flat_modifiers",
                        tuple(self.__active_modifiers["Flat_modifiers"].items()),
                    ),
                    (
                        "Percent_modifiers",
                        tuple(self.__active_modifiers["Percent_modifiers"].items()),
                    ),
                )
            ),
            backpack=tuple(item.get_info() for item in self.__backpack),
            attack_type=self.__attack_type,
            temp_buffs=tuple(
                (
                    ("Name", buff["Name"]),
                    (
                        "Effects",
                        (
                            (
                                "Flat_modifiers",
                                tuple(buff["Effects"]["Flat_modifiers"].items()),
                            ),
                            (
                                "Percent_modifiers",
                                tuple(buff["Effects"]["Percent_modifiers"].items()),
                            ),
                        ),
                    ),
                    ("Turns", buff["Turns"]),
                )
                for buff in self.__temp_buffs
            ),
            state_manager=temp_state_manager,
        )

    # Get Stats End

    # Get Stat
    # Gets given stat value of entity
    # Only called on real objects within this file - editing the actual entity
    # Params:   stat - string - stat to get
    # Return:   value - int - stat value
    def get_stat(self, stat):
        match stat:
            case "Health":
                return self.__health

                """case "Max Health":
                return self.__max_health"""

            case "Attack":
                return self.__attack
            case "Defence":
                return self.__defence
            case "Speed":
                return self.__speed

    # Reset Stats Start
    # Resets entities stats to base values
    # Params: None
    # Return: None
    def reset_stats(self):
        self.__health = self.BASE_STATS["Health"]
        self.__max_health = self.BASE_STATS["Health"]
        self.__attack = self.BASE_STATS["Attack"]
        self.__defence = self.BASE_STATS["Defence"]
        self.__speed = self.BASE_STATS["Speed"]

    # Reset Stats End

    # Update Stats Start
    # Calculates final stats and updates entities stats based on their bases and modifiers
    # Called when inventory is changed or if unit is positioned on a tile that modifies stats
    # Params: game_state - game state instance - Current active game objects/features
    # Return: None
    def update_stats(self, game_state):

        # Preserve current health
        starting_health = self.get_stat("Health")

        # Preserve current mana if entity is a Mage
        is_mage = self.__e_type.lower() == "mage"
        starting_mana = None

        if is_mage:
            starting_mana = self.get_stat("Mana")

        # Clear active modifiers to prevent double counting
        self.__active_modifiers["Flat_modifiers"] = {}
        self.__active_modifiers["Percent_modifiers"] = {}

        # Handle equipped inventory modifiers
        for item in self.__inventory:

            for stat, modifier in item.effects.items():

                # Ignore Mage-exclusive stats for other entities
                if stat in ("Mana", "Spell_power") and not is_mage:
                    continue

                self.handle_modifiers(stat, modifier)

        # Get current tile
        x = self.__position[0]
        y = self.__position[1]

        tile = game_state.get_game_tile_info(x, y)

        # Handle tile modifiers
        for stat, modifier in tile.modifiers:

            # Ignore Mage-exclusive stats for other entities
            if stat in ("Mana", "Spell_power") and not is_mage:
                continue

            self.handle_modifiers(stat, modifier)

        # Handle temporary buffs
        for buff in self.__temp_buffs:

            for modifier_type, modifiers in buff["Effects"].items():

                for stat, amount in modifiers.items():

                    # Ignore Mage-exclusive stats for other entities
                    if stat in ("Mana", "Spell_power") and not is_mage:
                        continue

                    # Convert modifier to expected format
                    if modifier_type == "Flat_modifiers":
                        modifier = str(amount)

                    elif modifier_type == "Percent_modifiers":
                        modifier = str(amount) + "%"

                    else:
                        continue

                    self.handle_modifiers(stat, modifier)

        # Reset stats to their base values
        self.reset_stats()

        # Calculate final combat stats
        self.calculate_final_stats()

        # Calculate maximum health and mana
        self.calculate_max_stats()

        # Get updated maximum values
        entity_info = self.get_info()

        # Restore current health within its new maximum
        self.update_single_stat(
            "Health",
            max(0, min(starting_health, entity_info.max_health)),
        )

        # Restore current mana within its new maximum
        if is_mage:
            self.update_single_stat(
                "Mana",
                max(0, min(starting_mana, entity_info.max_mana)),
            )

    # Update Stats End

    # Handle Modifiers Start
    # Handles the flat and percent modifier split for the update_stats method
    # Updates active modifier of current unit
    # Params: stat - string - Stat that is to be modified
    #           modifier - string - modifier to be parsed and applied to given stat
    # Return: None
    def handle_modifiers(self, stat, modifier):
        # Determine if the modifier is percent based or a flat modifier and add it active modifiers accordingly
        if (
            modifier[len((modifier)) - 1] != "%"
        ):  # All percent based modifiers will end with "%"
            # Flat modifier
            # If a stat is already being modified by a flat modifier
            if stat in self.__active_modifiers["Flat_modifiers"]:
                self.__active_modifiers["Flat_modifiers"][stat] += int(modifier)
            else:  # Stat is not already modified by a flat modifier
                self.__active_modifiers["Flat_modifiers"][stat] = int(modifier)

        else:  # Is a percent modifier
            # Percent modifier
            # If a stat is already being modified by a percent modifier
            if stat in self.__active_modifiers["Percent_modifiers"]:
                self.__active_modifiers["Percent_modifiers"][stat] += int(
                    modifier[: len(modifier) - 1]
                )
            else:  # Stat is not already being modified by a percent modifier
                self.__active_modifiers["Percent_modifiers"][stat] = int(
                    modifier[: len(modifier) - 1]
                )

    # Handle Modifiers End

    # Calculate Max Values
    # Calculates the max health and/or mana of entity
    # Params: None
    # Returns:  None
    def calculate_max_stats(self):
        # Stats to be checked
        stats = ["Health"]
        # Iterate through all stats and add flat modifiers first, then calculate multiplicative modifiers
        for stat in stats:
            temp_value = self.BASE_STATS.get(stat, 0)
            # If flat values exist
            if stat in self.__active_modifiers["Flat_modifiers"]:
                temp_value += self.__active_modifiers["Flat_modifiers"][stat]
            # If percent modifiers exist
            if stat in self.__active_modifiers["Percent_modifiers"]:
                temp_percent_value = self.__active_modifiers["Percent_modifiers"][stat]
                temp_value += temp_value * (temp_percent_value / 100)
            # Update max stats
            if stat == "Health":
                self.__max_health = temp_value

    # Calculate Final Stats Start
    # Handles stat calculation for entities and updates them
    # Params: None
    # Return: None
    def calculate_final_stats(self):
        # Stats to be checked - Health removed to repeated healing of entity
        stats = ("Attack", "Defence", "Speed")
        # Iterate through all stats and add flat modifiers first, then calculate multiplicative modifiers
        for stat in stats:
            temp_value = self.get_stat(stat)
            # If flat values exist
            if stat in self.__active_modifiers["Flat_modifiers"]:
                temp_value += self.__active_modifiers["Flat_modifiers"][stat]
            # If percent modifiers exist
            if stat in self.__active_modifiers["Percent_modifiers"]:
                temp_percent_value = self.__active_modifiers["Percent_modifiers"][stat]
                temp_value += temp_value * (temp_percent_value / 100)
            # Update entities stats with new stat before continuing to next stat
            self.update_single_stat(stat.lower(), temp_value)

    # Calculate Final Stats End

    # Equip Item
    # Equips an existing equipment instance to the specified slot
    # Params:   item - Equipment or None - Item to equip
    #           slot - str - Equipment slot
    # Returns:  item - Equipment - Previously equipped item
    def equip_item(self, item, slot):

        # Inventory slot indexes
        slots = {
            "weapon": 0,
            "armor": 1,
            "accessory": 2,
        }

        # Empty equipment classes
        empty_slots = {
            "weapon": equipment.NoneWeapon,
            "armor": equipment.NoneArmor,
            "accessory": equipment.NoneAccessory,
        }

        # Validate slot
        slot = slot.lower()

        if slot not in slots:
            raise ValueError("Invalid equipment slot!")

        # Create empty equipment placeholder when unequipping
        if item is None:
            item = empty_slots[slot]()

        # Validate equipment instance
        if not isinstance(item, Equipment):
            raise TypeError("Invalid equipment instance!")

        # Prevent consumables from being equipped
        if isinstance(item, equipment.Consumable):
            raise ValueError("Cannot equip a consumable!")

        # Ensure equipment matches the specified slot
        if item.slot.lower() != slot:
            raise ValueError("Equipment does not match slot!")

        # Prevent invalid item IDs
        if item.item_id < 0:
            raise ValueError("Invalid item ID!")

        # Validate empty equipment placeholders
        if item.item_id == 0:
            if not isinstance(item, empty_slots[slot]):
                raise ValueError("Invalid empty equipment!")

        # Prevent items from existing in both storage locations
        if self.get_item_from_backpack(item.item_id) is not None:
            raise ValueError("Remove item from backpack before equipping!")

        # Store previously equipped item
        previous_item = self.__inventory[slots[slot]]

        # Equip provided item
        self.__inventory[slots[slot]] = item

        # Return previously equipped item
        return previous_item

    # Update Temp Buffs
    # Updates temp buffs with their duration due to CLI tick process
    # Params: None
    # Returns: buffs_to_be_removed - list - list of buff names to be removed
    def update_temp_buffs(self):

        # Init to be removed list
        buffs_to_be_removed = []

        # Check for empty temp_buffs
        if self.__temp_buffs == []:
            return buffs_to_be_removed

        # Iterate through temporary buffs
        for buff in self.__temp_buffs:

            # Skip permanent buffs
            if buff["Turns"] == -1:
                continue

            # Process turn passing
            buff["Turns"] -= 1

            # Check for "Turns" = 0
            if buff["Turns"] == 0:

                # Mark for removal
                buffs_to_be_removed.append(buff["Name"])

        # Return list of buffs
        return buffs_to_be_removed

    # Remove Temp Buffs
    # Removes buffs from entity that are in list provided
    # List is checked beforehand and should be clean/valid
    # Params: to_be_removed - list - List of buff names to be removed
    # Returns: bool - bool - true if current entity should be removed from board
    def remove_temp_buffs(self, to_be_removed):

        # Iterate through list of names to be removed
        for buff_name in to_be_removed:
            # For each name iterate through list of temp buffs
            for buff in self.__temp_buffs:
                # If name matches one to be removed - remove it
                if buff_name == buff["Name"]:
                    # Check for dead status for special case handling
                    if buff["Name"] == "Dead":
                        self.__temp_buffs.remove(buff)
                        return True

                    self.__temp_buffs.remove(buff)
                    print(f'Buff Removed: {buff["Name"]}!')
                    break
        return False

    # Process Tick on Entity
    # Processes turn tick on entity - temp buffs updates, ...
    # Only temp buffs right now, may need updates in future with new functionality
    # Params: None
    # Returns: bool - True if entity is to be removed
    def process_tick_on_entity(self):
        # Update temporary buff timers
        self.update_temp_buffs()

        # Initialize remaining buffs and removal status
        remaining_buffs = []
        should_remove = False

        # Iterate through temporary buffs
        for buff in self.__temp_buffs:

            # Check if buff has expired
            if buff["Turns"] == 0:

                # Check for expired death status
                if buff["Name"] == "Dead":
                    should_remove = True

                # Display expired buff message
                else:
                    print(f'Buff Removed: {buff["Name"]}!')

            # Preserve active and permanent buffs
            else:
                remaining_buffs.append(buff)

        # Replace temporary buffs with remaining buffs
        self.__temp_buffs = remaining_buffs

        # Return whether entity should be removed
        return should_remove

    # Add Item To Backpack
    # Adds an existing equipment instance to the backpack
    # Params: item - Equipment - Item to add
    # Returns: None
    def add_item_to_backpack(self, item):

        # Validate equipment instance
        if not isinstance(item, Equipment):
            raise TypeError("Invalid equipment instance!")

        # Prevent empty equipment placeholders
        if item.item_id <= 0:
            raise ValueError("Invalid item ID!")

        # Prevent duplicate item IDs
        if self.get_item_from_backpack(item.item_id) is not None:
            raise ValueError("Item already exists in backpack!")

        # Prevent equipped items from also existing in backpack
        if any(
            equipped_item.item_id == item.item_id for equipped_item in self.__inventory
        ):
            raise ValueError("Item is currently equipped!")

        # Check backpack capacity
        if len(self.__backpack) >= self.BACKPACK_SIZE:
            raise ValueError("Backpack is full!")

        # Add existing equipment instance
        self.__backpack.append(item)

    # Remove Item From Backpack
    # Removes provided item from the backpack
    # Params: item_id - id - ID of the item to be removed from the backpack
    # Returns: equipment removed or none
    def remove_item_from_backpack(self, item_id):
        # Search for matching item ID
        for index, item in enumerate(self.__backpack):
            if item.item_id == item_id:
                return self.__backpack.pop(index)

        return None

    # Get Item From Backpack
    # Retrieves a specific equipment instance from the backpack
    # Params: item_id - int - ID of item to retrieve
    # Returns: Matching equipment or None
    def get_item_from_backpack(self, item_id):

        # Search for matching item ID
        for item in self.__backpack:
            if item.item_id == item_id:
                return item

        return None

    # Get Equipped Item
    # Retrieves the equipment occupying a given inventory slot
    # Params: slot - str - Equipment slot
    # Returns: Equipment - Currently equipped item
    def get_equipped_item(self, slot):

        # Inventory slot indexes
        slots = {
            "weapon": 0,
            "armor": 1,
            "accessory": 2,
        }

        # Validate slot
        slot = slot.lower()

        if slot not in slots:
            raise ValueError("Invalid equipment slot!")

        return self.__inventory[slots[slot]]

    # Handle Death
    # Handles death of entity in combat
    # Params:   None
    # Returns:  None
    def handle_death(self):
        # self.__health = 0
        # Assign "Dead" to temp_buffs
        self.__temp_buffs.append(dl.DEAD_STATUS.copy())

    # Move To
    # Moves entity to given coordinates
    # Params:   x, y - ints - coordinates
    # Returns:  None
    def move_to(self, x, y):
        self.__position = [x, y]

    # Attack Entity
    # Current entity attacks given entity
    # Called after all variables and entities have been validated
    # Params:   self - Entity - One who is attacking
    #           target - Entity - One being attacked
    # Return:   damage - int - damage dealt to the defender
    def attack_entity(self, target):
        # Get damage dealt
        damage = max(1, (self.__attack - target.__defence))
        # Decide on what the damage should be - based on if damage will kill the entity or not
        if damage > target.__health:
            return_damage = target.__health
        else:
            return_damage = damage
        # Subtract health from defender with max at 0 - prevents underflow
        target.__health = max(0, (target.__health - damage))
        # Handle target death
        if target.__health == 0:
            target.handle_death()
        # return damage for success message
        return return_damage

    # Is Alive
    # Checks entity to see if they are alive
    # used for CLI command checks
    # Params: None
    # Retunrs: Bool - bool - True if entity is alive / False if entity is dead
    def is_alive(self):
        # check temp buffs for "Dead" status
        for buff in self.__temp_buffs:
            if buff["Name"] == "Dead":
                return False
        return True

    # Is Alive From Info
    # Checks entity info temp buffs to see if they are alive
    # Protects entity from being modified by CLI commands - is_alive still has use
    # in functions where entity is being modified and is not just being checked by CLI commands
    # Params: None
    # Retunrs: Bool - bool - True if entity is alive / False if entity is dead
    def is_alive_from_info(entity_info):
        # check temp buffs for "Dead" status
        for buff in entity_info.temp_buffs:
            buff_info = dict(buff)
            if buff_info["Name"] == "Dead":
                return False
        return True

    # Update Single Stat
    # Updates a single stat of the entity with given value
    # Params:   stat - string - stat to be updated
    #           value - int - value to be set to the stat
    # Return:   None
    def update_single_stat(self, stat, value):
        match stat.lower():
            case "health":
                self.__health = value
            case "max_health":
                self.__max_health = value
            case "attack":
                self.__attack = value
            case "defence":
                self.__defence = value
            case "speed":
                self.__speed = value

    # Add Temp Buff
    # Adds temp buff to entity
    # Params:   buff - dict - includes all buff attributes (name, effects, duration)
    # Return:   None
    def add_temp_buff(self, buff):
        self.__temp_buffs.append(buff)

    # Memento DataClass for backpack
    @dataclass(frozen=True)
    class BackpackMemento:
        items: tuple

    # Memento DataClass for inventory
    @dataclass(frozen=True)
    class InventoryMemento:
        data: object

    # Memento DataClass for position
    @dataclass(frozen=True)
    class PositionMemento:
        data: object

    # Memento DataClass for active modifiers
    @dataclass(frozen=True)
    class ActiveModifiersMemento:
        data: object

    # Memento DataClass for temporary buffs
    @dataclass(frozen=True)
    class TempBuffsMemento:
        data: object

    # Memento DataClass for Entity State Manager
    @dataclass(frozen=True)
    class StateManagerMemento:
        state_name: str | None
        can_retreat: bool = True

    # Create State Manager Memento
    # Saves the current behavioral state of the entity
    # Params: None
    # Returns: StateManagerMemento
    def create_state_manager_memento(self):
        return Entity.StateManagerMemento(
            state_name=self.get_entity_state_name(),
            can_retreat=(
                self.__state_manager.can_retreat() if self.__state_manager else True
            ),
        )

    # Restore State Manager
    # Restores the entity's behavioral state
    # Params: memento - StateManagerMemento - saved state information
    #         game_state - GameState - current game state
    # Returns: None
    def restore_state_manager(self, memento, game_state):
        # Ensure memento is valid
        if not isinstance(memento, Entity.StateManagerMemento):
            raise TypeError("Invalid State Manager memento")

        # Get appropriate state manager class
        manager_class = self.get_state_manager_class()

        # No behavioral state was saved
        if memento.state_name is None:

            # Enemy entities must have behavioral states
            if manager_class is not None:
                raise ValueError("Enemy entity is missing behavioral state")

            self.__state_manager = None
            return

        # Player entities cannot have behavioral states
        if manager_class is None:
            raise ValueError("Player entity cannot have behavioral state")

        # Reconstruct appropriate behavioral state
        state = manager_class.create_state(memento.state_name)

        # Reconstruct appropriate state manager
        self.__state_manager = manager_class(
            self,
            game_state,
            state,
            restoring=True,
        )
        self.__state_manager.set_retreat_available(memento.can_retreat)

    # Initialize Entity State Manager
    # Creates appropriate state manager for enemy entities
    # Params: game_state - GameState - current game state
    # Returns: None
    def initialize_state_manager(self, game_state):

        # Get appropriate state manager class
        manager_class = self.get_state_manager_class()

        # Entity does not support behavioral states
        if manager_class is None:
            return

        # Create state manager if one does not exist
        if self.__state_manager is None:

            # Create initial state
            initial_state = manager_class.create_state("Defending")

            # Initialize state manager
            self.__state_manager = manager_class(
                self,
                game_state,
                initial_state,
            )

        else:

            # Reconnect existing manager to GameState
            self.__state_manager.set_game_state(game_state)

    # Get Entity State Name
    # Gets the current behavioral state of the entity
    # Params: None
    # Returns: str/None - current state name or None
    def get_entity_state_name(self):
        if self.__state_manager is None:
            return None

        return self.__state_manager.get_current_state_name()

    # Update Entity State
    # Processes the entity's current behavioral state
    # Params: None
    # Returns: object - result of the state update
    def update_entity_state(self):
        if self.__state_manager is None:
            return None

        return self.__state_manager.update()

    # Create Inventory Memento
    # Creates a memento of the entity's inventory
    # Params: None
    # Returns: InventoryMemento
    def create_inventory_memento(self):

        inventory_mementos = []
        # Create equipment mementos
        for item in self.__inventory:
            inventory_mementos.append(item.create_memento())

        return Entity.InventoryMemento(data=tuple(inventory_mementos))

    # Restore Inventory
    # Restores the entity's inventory based on its memento
    # Params: memento - InventoryMemento - saved inventory data
    # Returns: None
    def restore_inventory(self, memento):

        # Validate memento
        if not isinstance(memento, Entity.InventoryMemento):
            raise TypeError("Invalid Inventory memento")

        # Expected inventory slots
        slots = ("Weapon", "Armor", "Accessory")

        # Validate inventory size
        if len(memento.data) != len(slots):
            raise ValueError("Invalid inventory size!")

        # Restore equipment instances
        restored_inventory = []
        restored_ids = set()

        for slot, item_memento in zip(slots, memento.data):

            # Reconstruct equipment
            item = equipment.restore_equipment_from_memento(item_memento)

            # Validate equipment slot
            if item.slot.lower() != slot.lower():
                raise ValueError("Invalid restored equipment slot!")

            # Prevent consumables from being equipped
            if isinstance(item, equipment.Consumable):
                raise ValueError("Invalid equipped consumable!")

            # Validate item ID
            if item.item_id < 0:
                raise ValueError("Invalid restored item ID!")

            # Check duplicate IDs, excluding empty placeholders
            if item.item_id > 0:
                if item.item_id in restored_ids:
                    raise ValueError("Duplicate restored item ID!")

                restored_ids.add(item.item_id)

            restored_inventory.append(item)

        # Replace equipped inventory
        self.__inventory = restored_inventory

    # Create Position Memento
    # Creates a memento of the entity's position
    # Params: None
    # Returns: PositionMemento
    def create_position_memento(self):
        return Entity.PositionMemento(data=deepcopy(self.__position))

    # Restore Position
    # Restores the entity's position based on its memento
    # Params: memento - PositionMemento - saved position data
    # Returns: None
    def restore_position(self, memento):
        if not isinstance(memento, Entity.PositionMemento):
            raise TypeError("Invalid Position memento")

        self.__position = deepcopy(memento.data)

    # Create Active Modifiers Memento
    # Creates a memento of the entity's active modifiers
    # Params: None
    # Returns: ActiveModifiersMemento
    def create_active_modifiers_memento(self):
        return Entity.ActiveModifiersMemento(data=deepcopy(self.__active_modifiers))

    # Restore Active Modifiers
    # Restores the entity's active modifiers based on its memento
    # Params: memento - ActiveModifiersMemento - saved modifier data
    # Returns: None
    def restore_active_modifiers(self, memento):
        if not isinstance(memento, Entity.ActiveModifiersMemento):
            raise TypeError("Invalid Active Modifiers memento")

        self.__active_modifiers = deepcopy(memento.data)

    # Create Temp Buffs Memento
    # Creates a memento of the entity's temporary buffs
    # Params: None
    # Returns: TempBuffsMemento
    def create_temp_buffs_memento(self):
        return Entity.TempBuffsMemento(data=deepcopy(self.__temp_buffs))

    # Restore Temp Buffs
    # Restores the entity's temporary buffs based on its memento
    # Params: memento - TempBuffsMemento - saved temporary buff data
    # Returns: None
    def restore_temp_buffs(self, memento):
        if not isinstance(memento, Entity.TempBuffsMemento):
            raise TypeError("Invalid Temp Buffs memento")

        self.__temp_buffs = deepcopy(memento.data)

    # Create Backpack Memento
    # Creates a memento of the entity's backpack
    # Params: None
    # Returns: BackpackMemento
    def create_backpack_memento(self):

        backpack_mementos = []
        # Create equipment mementos
        for item in self.__backpack:
            backpack_mementos.append(item.create_memento())

        return Entity.BackpackMemento(items=tuple(backpack_mementos))

    # Restore Backpack
    # Restores the entity's backpack based on its memento
    # Params: memento - BackpackMemento - saved backpack data
    # Returns: None
    def restore_backpack(self, memento):
        # Validate memento
        if not isinstance(memento, Entity.BackpackMemento):
            raise TypeError("Invalid Backpack memento")

        # Validate backpack capacity
        if len(memento.items) > self.BACKPACK_SIZE:
            raise ValueError("Invalid restored backpack size!")

        # Store equipped item IDs
        equipped_ids = {item.item_id for item in self.__inventory if item.item_id > 0}

        # Restore equipment instances
        restored_backpack = []
        restored_ids = set()

        for item_memento in memento.items:

            # Reconstruct equipment
            item = equipment.restore_equipment_from_memento(item_memento)

            # Prevent empty equipment placeholders
            if item.item_id <= 0:
                raise ValueError("Invalid restored item ID!")

            # Prevent duplicate item IDs
            if item.item_id in restored_ids:
                raise ValueError("Duplicate restored item ID!")

            # Prevent equipped items from existing in backpack
            if item.item_id in equipped_ids:
                raise ValueError("Restored item is already equipped!")

            restored_ids.add(item.item_id)
            restored_backpack.append(item)

        # Replace backpack
        self.__backpack = restored_backpack

    # Memento DataClass
    @dataclass(frozen=True)
    class Memento:
        entity_id: int
        e_type: str
        position: object
        health: int
        max_health: int
        attack: int
        defence: int
        speed: int
        inventory: object
        active_modifiers: object
        backpack: object
        attack_type: object
        temp_buffs: object
        state_manager: object

    # Create Memento
    # Create entity memento
    # Params:   None
    # Returns Entity Memento
    def create_memento(self):
        return Entity.Memento(
            entity_id=self.__id,
            e_type=self.__e_type,
            position=self.create_position_memento(),
            health=self.__health,
            max_health=self.__max_health,
            attack=self.__attack,
            defence=self.__defence,
            speed=self.__speed,
            inventory=self.create_inventory_memento(),
            active_modifiers=self.create_active_modifiers_memento(),
            backpack=self.create_backpack_memento(),
            attack_type=deepcopy(self.__attack_type),
            temp_buffs=self.create_temp_buffs_memento(),
            state_manager=self.create_state_manager_memento(),
        )

    # Restore
    # Restores entity based on memento
    # Params: Memento - Memento - entity info pulled from save file
    # Returns: None
    def restore(self, memento):
        if not isinstance(memento, Entity.Memento):
            raise TypeError("Invalid Entity memento")
        self.__id = memento.entity_id
        self.__e_type = memento.e_type
        self.restore_position(memento.position)
        self.__health = memento.health
        self.__max_health = memento.max_health
        self.__attack = memento.attack
        self.__defence = memento.defence
        self.__speed = memento.speed
        self.restore_inventory(memento.inventory)
        self.restore_active_modifiers(memento.active_modifiers)
        self.restore_backpack(memento.backpack)
        self.__attack_type = memento.attack_type
        self.restore_temp_buffs(memento.temp_buffs)
        self.restore_state_manager(memento.state_manager, None)

        if self.__backpack is None:
            raise ValueError(f"Backpack was not restored for entity {self.__id}")

    # Restore State Manager After Entity Restore
    # Reconnects behavioral state after loading an entity
    # Params: game_state - GameState - restored game state
    # Returns: None
    def reconnect_state_manager(self, game_state):
        self.initialize_state_manager(game_state)

    # Transition Entity State
    # Changes entity state using its existing state manager
    # Params: new_state - EntityState - state to transition into
    # Returns: None
    def transition_entity_state(self, new_state):
        if self.__state_manager is None:
            raise ValueError("Entity has no state manager!")

        self.__state_manager.transition_to(new_state)

    # Create Entity State
    # Creates a behavioral state supported by the entity
    # Params: state_name - str - name of behavioral state
    # Returns: EntityState - newly created state
    def create_entity_state(self, state_name):

        # Ensure entity has a state manager
        if self.__state_manager is None:
            raise ValueError("Entity has no state manager!")

        # Create state using the entity's state manager
        return self.__state_manager.create_state(state_name)

    # Restore Previous Entity State
    # Restores the entity's previous behavioral state
    # Params: previous_state - EntityState - previous state
    # Returns: None
    def restore_previous_entity_state(self, previous_state):

        # Ensure entity has a state manager
        if self.__state_manager is None:
            raise ValueError("Entity has no state manager!")

        # Restore previous behavioral state
        self.__state_manager.restore_previous_state(previous_state)


# Warrior Class extend from Entity class
# Uses all functions without any changes
class Warrior(Entity):

    # Warrior Constants
    BASE_STATS = {
        "Health": 120,
        "Attack": 15,
        "Defence": 10,
        "Speed": 5,
    }

    # Initialize warrior class with entity class attributes
    def __init__(self, id, position, active_modifiers=None, backpack=None):
        if active_modifiers is None:
            active_modifiers = {"Flat_modifiers": {}, "Percent_modifiers": {}}

        if backpack is None:
            backpack = []

        # Inherit init from Entity super class
        super().__init__(
            id,
            "warrior",
            position,
            self.BASE_STATS["Health"],
            self.BASE_STATS["Health"],
            self.BASE_STATS["Attack"],
            self.BASE_STATS["Defence"],
            self.BASE_STATS["Speed"],
            dl.create_base_inventory(),
            active_modifiers,
            backpack,
            dl.AttackTypes.MELEE,
        )
        # Initialize entity state manager


# Skeleton Class extend from Entity class
# Uses all functions without any changes
class Skeleton(Entity):

    # Skeleton Constants
    BASE_STATS = {
        "Health": 60,
        "Attack": 10,
        "Defence": 8,
        "Speed": 4,
    }

    # Initialize skeleton class with entity class attributes
    def __init__(self, id, position, active_modifiers=None, backpack=None):
        if active_modifiers is None:
            active_modifiers = {"Flat_modifiers": {}, "Percent_modifiers": {}}

        if backpack is None:
            backpack = []
        # Inherit init from Entity super class
        super().__init__(
            id,
            "skeleton",
            position,
            self.BASE_STATS["Health"],
            self.BASE_STATS["Health"],
            self.BASE_STATS["Attack"],
            self.BASE_STATS["Defence"],
            self.BASE_STATS["Speed"],
            dl.create_base_inventory(),
            active_modifiers,
            backpack,
            dl.AttackTypes.RANGED,
        )
        # Initialize entity state manager
        self.initialize_state_manager(None)

    # Get State Manager Class
    # Gets the Skeletons's behavioral state manager class
    # Params: None
    # Returns: type - EntityStateManager
    def get_state_manager_class(self):
        return EntityStateManager


# Goblin Class extend from Entity class
# Uses all functions without any changes
class Goblin(Entity):

    # Goblin Constants
    BASE_STATS = {
        "Health": 45,
        "Attack": 12,
        "Defence": 3,
        "Speed": 6,
    }

    # Initialize goblin class with entity class attributes
    def __init__(self, id, position, active_modifiers=None, backpack=None):
        if active_modifiers is None:
            active_modifiers = {"Flat_modifiers": {}, "Percent_modifiers": {}}

        if backpack is None:
            backpack = []

        # Inherit init from Entity super class
        super().__init__(
            id,
            "goblin",
            position,
            self.BASE_STATS["Health"],
            self.BASE_STATS["Health"],
            self.BASE_STATS["Attack"],
            self.BASE_STATS["Defence"],
            self.BASE_STATS["Speed"],
            dl.create_base_inventory(),
            active_modifiers,
            backpack,
            dl.AttackTypes.MELEE,
        )
        # Initialize entity state manager
        self.initialize_state_manager(None)

    # Get State Manager Class
    # Gets the Goblin's behavioral state manager class
    # Params: None
    # Returns: type - EntityStateManager
    def get_state_manager_class(self):
        return EntityStateManager


# Ogre Class extends Entity class
# High health and attack, low defence and speed
# Uses all functions without any changes
class Ogre(Entity):

    # Ogre Constants
    BASE_STATS = {
        "Health": 150,
        "Attack": 20,
        "Defence": 1,
        "Speed": 3,
    }

    # Initialize Ogre class with entity class attributes
    def __init__(self, id, position, active_modifiers=None, backpack=None):
        if active_modifiers is None:
            active_modifiers = {"Flat_modifiers": {}, "Percent_modifiers": {}}

        if backpack is None:
            backpack = []

        # Inherit init from Entity super class
        super().__init__(
            id,
            "ogre",
            position,
            self.BASE_STATS["Health"],
            self.BASE_STATS["Health"],
            self.BASE_STATS["Attack"],
            self.BASE_STATS["Defence"],
            self.BASE_STATS["Speed"],
            dl.create_base_inventory(),
            active_modifiers,
            backpack,
            dl.AttackTypes.MELEE,
        )

        # Initialize entity state manager
        self.initialize_state_manager(None)

    # Get State Manager Class
    # Gets the Ogre's behavioral state manager class
    # Params: None
    # Returns: type - OgreStateManager
    def get_state_manager_class(self):
        return OgreStateManager


# Data class for Mage stats
@dataclass
class MageInfo:
    id: int
    e_type: str
    position: tuple
    health: int
    max_health: int
    mana: int
    max_mana: int
    spell_power: int
    attack: int
    defence: int
    speed: int
    inventory: tuple
    active_modifiers: tuple  # tuple of two dictionaries - flat and percent modifiers
    backpack: tuple
    attack_type: str
    temp_buffs: tuple


# Mage Class extend from Entity class
class Mage(Entity):
    # Mage Constants
    BASE_STATS = {
        "Health": 70,
        "Attack": 8,
        "Defence": 4,
        "Speed": 5,
        "Mana": 100,
        "Spell_power": 25,
    }

    # Initialize mage class with entity class attributes + new ones: mana and spell power
    def __init__(self, id, position, active_modifiers=None, backpack=None):
        if active_modifiers is None:
            active_modifiers = {"Flat_modifiers": {}, "Percent_modifiers": {}}

        if backpack is None:
            backpack = []
        # Inherit init from Entity super class
        super().__init__(
            id,
            "mage",
            position,
            self.BASE_STATS["Health"],
            self.BASE_STATS["Health"],
            self.BASE_STATS["Attack"],
            self.BASE_STATS["Defence"],
            self.BASE_STATS["Speed"],
            dl.create_base_inventory(),
            active_modifiers,
            backpack,
            dl.AttackTypes.MELEE,  # When not using spells using staff to attack physically
        )
        # New attributes
        self.__mana = self.BASE_STATS["Mana"]
        self.__max_mana = self.BASE_STATS["Mana"]
        self.__spell_power = self.BASE_STATS["Spell_power"]
        # self.__temp_buffs = []  # temp buffs list of dictionarys

    # Get Info
    # Gets all relevant info of the entity and returns them
    # Params: None
    # Returns: MageStats - all info for current mage
    def get_info(self):
        entity_info = super().get_info()
        return MageInfo(
            id=entity_info.id,
            e_type=entity_info.e_type,
            position=entity_info.position,
            health=entity_info.health,
            max_health=entity_info.max_health,
            mana=self.__mana,
            max_mana=self.__max_mana,
            spell_power=self.__spell_power,
            attack=entity_info.attack,
            defence=entity_info.defence,
            speed=entity_info.speed,
            inventory=entity_info.inventory,
            active_modifiers=entity_info.active_modifiers,
            backpack=entity_info.backpack,
            attack_type=entity_info.attack_type,
            temp_buffs=entity_info.temp_buffs,
        )

    # Mage Memento
    @dataclass(frozen=True)
    class Memento:
        entity_memento: Entity.Memento
        mana: int
        max_mana: int
        spell_power: int

    # Create Memento
    # Create mage memento
    # Params:   None
    # Returns Mage Memento
    def create_memento(self):
        return Mage.Memento(
            entity_memento=super().create_memento(),
            mana=self.__mana,
            max_mana=self.__max_mana,
            spell_power=self.__spell_power,
        )

    # Restore
    # Restores mage based on memento
    # Params: Memento - Memento - mage info pulled from save file
    # Returns: None
    def restore(self, memento):
        if not isinstance(memento, Mage.Memento):
            raise TypeError("Invalid Mage memento")

        # Restore inherited Entity state
        super().restore(memento.entity_memento)

        # Restore Mage-specific state
        self.__mana = memento.mana
        self.__max_mana = memento.max_mana
        self.__spell_power = memento.spell_power

    # Get Stats End

    # Reset Stats Start
    # Resets entities stats to base values
    # Params: None
    # Return: None
    def reset_stats(self):
        # Reset inherited Entity stats
        super().reset_stats()

        # Reset Mage exclusive stats
        self.__mana = self.BASE_STATS["Mana"]
        self.__max_mana = self.BASE_STATS["Mana"]
        self.__spell_power = self.BASE_STATS["Spell_power"]

    # Reset Stats End

    # Calculate Final Stats Start
    # Handles stat calculation for entities and updates them
    # Params: None
    # Return: None
    def calculate_final_stats(self):
        # Stats to be checked - Health removed due to repeated healing of mage
        stats = ("Attack", "Defence", "Speed", "Mana", "Spell_power")
        # Iterate through all stats and add flat modifiers first, then calculate multiplicative modifiers
        for stat in stats:
            temp_value = self.get_stat(stat)
            # If flat values exist
            if stat in self._Entity__active_modifiers["Flat_modifiers"]:
                temp_value += self._Entity__active_modifiers["Flat_modifiers"][stat]
            # If percent modifiers exist
            if stat in self._Entity__active_modifiers["Percent_modifiers"]:
                temp_percent_value = self._Entity__active_modifiers[
                    "Percent_modifiers"
                ][stat]
                temp_value += temp_value * (temp_percent_value / 100)
            # Update entities stats with new stat before continuing to next stat
            self.update_single_stat(stat.lower(), temp_value)

    # Calculate Final Stats End

    # Update Stats Start
    # Calculates final stats and updates entities stats based on their bases and modifiers
    # Called when inventory is changed or if unit is positioned on a tile that modifies stats
    # Params: game_state - Game state from cli - Current active game objects/features
    # Return: None
    def update_stats(self, game_state):
        super().update_stats(game_state)

    # Update Stats End

    # Calculate Max Values
    # Calculates the max health and/or mana of entity
    # Params: cli - cli instance - Current active game objects/features
    # Returns:  None
    def calculate_max_stats(self):
        # Calculate inherited maximum health
        super().calculate_max_stats()

        # Get base mana
        temp_value = self.BASE_STATS["Mana"]

        # Get active modifiers
        modifiers = self._Entity__active_modifiers

        # Apply flat mana modifiers
        if "Mana" in modifiers["Flat_modifiers"]:
            temp_value += modifiers["Flat_modifiers"]["Mana"]

        # Apply percentage mana modifiers
        if "Mana" in modifiers["Percent_modifiers"]:
            temp_value += temp_value * (modifiers["Percent_modifiers"]["Mana"] / 100)

        # Update maximum mana
        self.__max_mana = temp_value

    # Update Single Stat
    # Updates a single stat of the entity with given value
    # Params:   stat - string - stat to be updated
    #           value - int - value to be set to the stat
    # Return:   None
    def update_single_stat(self, stat, value):
        # Match given stat
        match stat.lower():

            case "mana":
                self.__mana = value

            case "max_mana":
                self.__max_mana = value

            case "spell_power":
                self.__spell_power = value

            case _:
                super().update_single_stat(stat, value)

    # Get Stat
    # Gets given stat value of entity
    # Only called on real objects within this file - editing the actual entity
    # Params:   stat - string - stat to get
    # Return:   value - int - stat value
    def get_stat(self, stat):
        # Match given stat
        match stat:
            case "Mana":
                return self.__mana

            case "Spell_power":
                return self.__spell_power

            case _:
                return super().get_stat(stat)


# Entities Factory
# Create Entity
# Creates entity with base stats and values based on the entity
# Holds base stats for all of the entities
# Params:   e_type - str - Type of entity to create
#           x, y - int - Coordinates to spawn entity at
#           e_id - int - ID generated for entity
# Returns:  Entity instance of the specified type, or None if invalid
def create_entity(e_type, x, y, e_id):
    # Ensure correct typing
    try:
        e_type = str(e_type).lower()
        x = int(x)
        y = int(y)
    except (TypeError, ValueError):
        print(f"error: spawn_failed x ({x}) and/or y ({y}) are not integers!")
        return None

    # Create entity based on type
    match e_type:
        case "warrior":
            entity = Warrior(e_id, [x, y])

        case "mage":
            entity = Mage(e_id, [x, y])

        case "skeleton":
            entity = Skeleton(e_id, [x, y])

        case "goblin":
            entity = Goblin(e_id, [x, y])

        case "ogre":
            entity = Ogre(e_id, [x, y])

        case _:
            # Invalid entity type
            return None

    # Correct entity information before returning to game state
    entity.__temp_buffs = []

    return entity

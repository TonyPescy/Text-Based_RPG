"""
Author: Tony Pescatore
Major:  Computer Science
Creation Date: September 3, 2026
Due Date: Multiple Due Dates
Course: CPSC 520
Professor: Dr. Schwesinger
Assignment: Text Based RPG
Filename: equipment.py
Purpose: Houses all functions necessary for proper equipment handling and logic in the game
"""

# Imports
from dataclasses import dataclass
import random as rand

# Equipment Rarity Configurations
RARITY_CONFIG = {
    "Common": {
        "additional_effects": 0,
        "min_bonus": 0,
        "max_bonus": 0,
    },
    "Uncommon": {
        "additional_effects": 0,
        "min_bonus": 1,
        "max_bonus": 5,
    },
    "Rare": {
        "additional_effects": 0,
        "min_bonus": 4,
        "max_bonus": 10,
    },
    "Epic": {
        "additional_effects": 1,
        "min_bonus": 4,
        "max_bonus": 10,
    },
    "Ancient": {
        "additional_effects": 1,
        "min_bonus": 10,
        "max_bonus": 15,
    },
    "Unique": {
        "additional_effects": 2,
        "min_bonus": 9,
        "max_bonus": 13,
    },
    "Legendary": {
        "additional_effects": 3,
        "min_bonus": 9,
        "max_bonus": 13,
    },
    "Exotic": {
        "additional_effects": 4,
        "min_bonus": 14,
        "max_bonus": 20,
    },
}

# Possible additional equipment effects
ROLLABLE_STATS = (
    "Attack",
    "Defence",
    "Speed",
    "Spell_power",
    "Mana",
    "Health",
)  # Max_Health/Max_Mana affected by health/mana


# Roll Equipment Effects
# Generates rarity bonuses and additional equipment effects
# Params: base_effects - dict - Original equipment effects
#         rarity - str - Rarity of equipment
# Returns: rolled_effects - dict - Rolled equipment effects
def roll_equipment_effects(base_effects, rarity):

    # Normalize rarity
    rarity = rarity.capitalize()

    # Validate rarity
    if rarity not in RARITY_CONFIG:
        raise ValueError("Invalid equipment rarity!")

    # Common equipment has no randomized effects
    if rarity == "Common":
        return {}

    # Get rarity configuration
    config = RARITY_CONFIG[rarity]

    rolled_effects = {}

    # Roll bonuses for existing positive effects
    for stat, effect in base_effects.items():

        # Do not increase negative effects
        if str(effect).startswith("-"):
            continue

        rolled_effects[stat] = rand.randint(
            config["min_bonus"],
            config["max_bonus"],
        )

    # Get stats not already affected by equipment
    available_stats = [stat for stat in ROLLABLE_STATS if stat not in base_effects]

    # Determine number of additional effects
    additional_count = min(
        config["additional_effects"],
        len(available_stats),
    )

    # Select unique additional effects
    additional_stats = rand.sample(
        available_stats,
        additional_count,
    )

    # Roll bonuses for additional effects
    for stat in additional_stats:
        rolled_effects[stat] = rand.randint(
            config["min_bonus"],
            config["max_bonus"],
        )

    return rolled_effects


# Calculate Equipment Effects
# Calculates equipment final stats by combining base equipment effects with rolled effects
# Params: base_effects - dict - Original equipment effects
#         rolled_effects - dict - Random equipment effects
# Returns: final_effects - dict - Final equipment effects
def calculate_equipment_effects(base_effects, rolled_effects):

    # Copy original effects
    final_effects = dict(base_effects)

    for stat, bonus in rolled_effects.items():

        # Existing equipment effect
        if stat in final_effects:

            base_value = str(final_effects[stat])

            # Determine whether effect is percentage based
            is_percentage = base_value.endswith("%")

            # Convert base effect to integer
            base_amount = int(base_value.rstrip("%"))

            # Apply rarity bonus
            final_amount = base_amount + bonus

            # Preserve original modifier type
            if is_percentage:
                final_effects[stat] = f"{final_amount:+d}%"
            else:
                final_effects[stat] = f"{final_amount:+d}"

        # Additional equipment effect
        else:
            final_effects[stat] = f"{bonus:+d}"

    return final_effects


# Scale Consumable Effects
# Increases existing consumable effects based on rarity
# Params: effects - dict - Original consumable effects
#         rarity - str - Consumable rarity
# Returns: dict - Scaled consumable effects
def scale_consumable_effects(effects, rarity):

    # Normalize rarity
    rarity = rarity.capitalize()

    # Validate rarity
    if rarity not in RARITY_CONFIG:
        raise ValueError("Invalid consumable rarity!")

    config = RARITY_CONFIG[rarity]

    scaled_effects = {}

    # Iterate through modifier types
    for modifier_type, modifiers in effects.items():

        scaled_effects[modifier_type] = {}

        # Iterate through existing effects
        for stat, amount in modifiers.items():

            base_amount = int(amount)

            # Only increase positive effects
            if base_amount > 0:
                bonus = rand.randint(
                    config["min_bonus"],
                    config["max_bonus"],
                )

                base_amount += bonus

            # Preserve existing value format
            scaled_effects[modifier_type][stat] = str(base_amount)

    return scaled_effects


# Restore Equipment From Memento - Helper Function for external use
# Reconstructs an equipment or consumable instance from a memento
# Params: memento - EquipmentMemento or ConsumableMemento
# Returns: Equipment instance
def restore_equipment_from_memento(memento):

    # Restore consumable
    if isinstance(memento, ConsumableMemento):

        # Get inherited equipment memento
        equipment_memento = memento.equipment_memento

        # Reconstruct consumable with its saved effects
        item = create_equipment(
            equipment_name=equipment_memento.name,
            item_id=equipment_memento.item_id,
            rarity=equipment_memento.rarity,
            instant_effects={
                effect_type: dict(effects)
                for effect_type, effects in memento.instant_effects
            },
            over_time_effects={
                effect_type: dict(effects)
                for effect_type, effects in memento.over_time_effects
            },
        )

    # Restore regular equipment
    elif isinstance(memento, EquipmentMemento):

        equipment_name = memento.name

        # Handle empty equipment slots
        if equipment_name == "None":
            empty_equipment_names = {
                "Weapon": "none_wep",
                "Armor": "none_armor",
                "Accessory": "none_acc",
            }

            equipment_name = empty_equipment_names.get(memento.slot)

            if equipment_name is None:
                raise ValueError("Invalid empty equipment slot!")

        # Reconstruct equipment with its saved rolled effects
        item = create_equipment(
            equipment_name=equipment_name,
            item_id=memento.item_id,
            rarity=memento.rarity,
            rolled_effects=dict(memento.rolled_effects),
        )

    # Invalid memento
    else:
        raise TypeError("Invalid Equipment Memento")

    # Ensure equipment was successfully created
    if item is None:
        raise ValueError("Equipment could not be restored!")

    # Restore remaining equipment state
    item.restore(memento)

    return item


# Data Classes for equipment and all equipment classes
@dataclass
class EquipmentInfo:
    item_id: int
    name: str
    slot: str
    rarity: str
    effects: tuple
    base_effects: tuple
    rolled_effects: tuple


@dataclass
class ConsumableInfo:
    item_id: int
    name: str
    rarity: str
    instant_effects: tuple
    over_time_effects: tuple
    duration: int


# Equipment Memento Data Class
@dataclass
class EquipmentMemento:
    item_id: int
    name: str
    slot: str
    rarity: str
    rolled_effects: tuple[
        tuple[str, int], ...
    ]  # Tuple of tuples: [ [stat_effected, effect_value] ]


# Equipment class with all methods needed for equipment
class Equipment:
    # Initialize equipment with base and rolled effects
    def __init__(
        self,
        item_id,
        name,
        slot,
        effects,
        rarity="Common",
        rolled_effects=None,
    ):
        # Normalize rarity
        rarity = rarity.capitalize()

        # Validate rarity
        if rarity not in RARITY_CONFIG:
            raise ValueError("Invalid equipment rarity!")

        self.__item_id = item_id
        self.__name = name
        self.__slot = slot
        self.__effects = dict(effects)
        self.__rarity = rarity

        # Store rolled equipment effects
        self.__rolled_effects = (
            dict(rolled_effects) if rolled_effects is not None else {}
        )

    # Get Info
    # Returns a EquipmentInfo object of the equipment's information
    # Params: None
    # Returns: EquipmentInfo - Equipment information
    def get_info(self):
        return EquipmentInfo(
            item_id=self.__item_id,
            name=self.__name,
            slot=self.__slot,
            rarity=self.__rarity,
            effects=tuple(self.effects.items()),
            base_effects=tuple(self.__effects.items()),
            rolled_effects=tuple(self.__rolled_effects.items()),
        )

    # Effects
    # Returns equipment effects including rarity bonuses
    # Params: None
    # Returns: dict - Final equipment effects
    @property
    def effects(self):
        return calculate_equipment_effects(
            self.__effects,
            self.__rolled_effects,
        )

    # Base Effects
    # Returns equipment base effects
    # Params: None
    # Returns: dict - Final equipment effects
    @property
    def base_effects(self):
        return self.__effects.copy()

    # Rolled Effects
    # Returns equipment effects rolled rarity effects
    # Params: None
    # Returns: dict - Final equipment effects
    @property
    def rolled_effects(self):
        return self.__rolled_effects.copy()

    # Rarity
    # Returns equipment rarity
    # Params: None
    # Returns: dict - Final equipment effects
    @property
    def rarity(self):
        return self.__rarity

    # Name
    # Solves issues with accessing name of consumble which inherits from equipment
    # Params: None
    # Returns: name of consumble/equipment
    @property
    def name(self):
        return self.__name

    # Slot
    # Solves issues with accessing slot of consumble which inherits from equipment
    # Params: None
    # Returns: slot of consumble/equipment
    @property
    def slot(self):
        return self.__slot

    # Effects
    # Solves issues with accessing effects of consumble which inherits from equipment
    # Params: None
    # Returns: effect of consumble/equipment
    @property
    def effects(self):
        return self.__effects

    # item_id
    # Solves issues with accessing item id of consumables which inherits from equipment
    # Params: None
    # Returns: Item ID
    @property
    def item_id(self):
        return self.__item_id

    # Create Memento
    # Creates equipment memento from equipment
    # Params: None
    # Returns: equipment_memento - EquipmentMemento
    def create_memento(self):
        return EquipmentMemento(
            item_id=self.__item_id,
            name=self.__name,
            slot=self.__slot,
            rarity=self.__rarity,
            rolled_effects=tuple(self.__rolled_effects.items()),
        )

    # Restore Memento
    # Restores equipment state from a memento
    # Params: memento - EquipmentMemento
    # Returns: None
    def restore(self, memento):
        # Validate memento type
        if not isinstance(memento, EquipmentMemento):
            raise TypeError("Invalid Equipment Memento")

        # Restore equipment properties
        self.__item_id = memento.item_id
        self.__name = memento.name
        self.__slot = memento.slot
        self.__rarity = memento.rarity

        # Restore randomized equipment effects
        self.__rolled_effects = dict(memento.rolled_effects)


# None Equipment Classes
# None weapons have the special ID of 0 as they will be treated differently from normal items
# None Weapon Class - Inherits from equipment
class NoneWeapon(Equipment):
    # Initialize with "base" stats
    def __init__(self):
        super().__init__(0, "None", "Weapon", {})


# None Weapon Class - Inherits from equipment
class NoneArmor(Equipment):
    # Initialize with "base" stats
    def __init__(self):
        super().__init__(0, "None", "Armor", {})


# None Weapon Class - Inherits from equipment
class NoneAccessory(Equipment):
    # Initialize with "base" stats
    def __init__(self):
        super().__init__(0, "None", "Accessory", {})


# Weapon Classes
# Iron Sword Class - inherits from equipment
class IronSword(Equipment):
    # Base Stats
    BASE_EFFECTS = {
        "Attack": "+12",
    }

    # Initialize with base and rolled effects
    def __init__(
        self,
        item_id,
        rarity="Common",
        rolled_effects=None,
    ):
        super().__init__(
            item_id,
            "IronSword",
            "Weapon",
            self.BASE_EFFECTS,
            rarity,
            rolled_effects,
        )


# Cursed Dagger Class - inherits from equipment
class CursedDagger(Equipment):
    # Base Stats
    BASE_EFFECTS = {
        "Attack": "+18",
        "Defence": "-5",
    }

    # Initialize with base and rolled effects
    def __init__(
        self,
        item_id,
        rarity="Common",
        rolled_effects=None,
    ):
        super().__init__(
            item_id,
            "CursedDagger",
            "Weapon",
            self.BASE_EFFECTS,
            rarity,
            rolled_effects,
        )


# Mage Staff Class - inherits from equipment
class MageStaff(Equipment):
    # Base Stats
    BASE_EFFECTS = {
        "Attack": "+18",
        "Defence": "-5",
    }

    # Initialize with base and rolled stats
    def __init__(self, item_id, rarity="Common", rolled_effects=None):
        super().__init__(
            item_id, "MageStaff", "Weapon", self.BASE_EFFECTS, rarity, rolled_effects
        )


# Armor Classes
# Iron Chestplate Class - inherits from equipment
class IronChestplate(Equipment):
    # Base Stats
    BASE_EFFECTS = {"Attack": "+15", "Speed": "-2"}

    # Initialize with base and rolled stats
    def __init__(self, item_id, rarity="Common", rolled_effects=None):
        super().__init__(
            item_id,
            "IronChestplate",
            "Armor",
            self.BASE_EFFECTS,
            rarity,
            rolled_effects,
        )


# Leather Tunic Class - inherits from equipment
class LeatherTunic(Equipment):
    # Base Stats
    BASE_EFFECTS = {"Defence": "+5"}

    # Initialize with base and rolled stats
    def __init__(self, item_id, rarity="Common", rolled_effects=None):
        super().__init__(
            item_id, "LeatherTunic", "Armor", self.BASE_EFFECTS, rarity, rolled_effects
        )


# Scout Armor Class - inherits from equipment
class ScoutArmor(Equipment):
    # Base Stats
    BASE_EFFECTS = {"Defence": "+3", "Speed": "+10%"}

    # Initialize with base and rolled stats
    def __init__(self, item_id, rarity="Common", rolled_effects=None):
        super().__init__(
            item_id, "ScoutArmor", "Armor", self.BASE_EFFECTS, rarity, rolled_effects
        )


# Accessory Classes
# Ring of the Sorcerer Class - inherits from equipment
class RingOfTheSorcerer(Equipment):
    # Base Stats
    BASE_EFFECTS = {"Spell_power": "+5", "Mana": "+15%"}

    # Initialize with base and rolled effects
    def __init__(self, item_id, rarity="Common", rolled_effects=None):
        super().__init__(
            item_id,
            "RingOfTheSorcerer",
            "Accessory",
            self.BASE_EFFECTS,
            rarity,
            rolled_effects,
        )


# Amulet of Vitality Class - inherits from equipment
class AmuletOfVitality(Equipment):
    # Base Stats
    BASE_EFFECTS = {"Health": "+10%", "Defence": "+3"}

    # Initialize with base and rolled stats
    def __init__(self, item_id, rarity="Common", rolled_effects=None):
        super().__init__(
            item_id,
            "AmuletOfVitality",
            "Accessory",
            self.BASE_EFFECTS,
            rarity,
            rolled_effects,
        )


# Ring of Haste Class - inherits from equipment
class RingOfHaste(Equipment):
    # Base Stats
    BASE_EFFECTS = {"Speed": "+2"}

    # Initialize with base and rolled stats
    def __init__(self, item_id, rarity="Common", rolled_effects=None):
        super().__init__(
            item_id,
            "RingOfHaste",
            "Accessory",
            self.BASE_EFFECTS,
            rarity,
            rolled_effects,
        )


# Consumable Memento Data Class
@dataclass(frozen=True)
class ConsumableMemento:
    equipment_memento: EquipmentMemento
    instant_effects: tuple[
        tuple[str, tuple[tuple[str, int | float], ...]], ...
    ]  # Tuples cubed:  [ flat_effects: [stat_effected, effect_value], percent_effects: [stat_effected, effect_value] ]
    over_time_effects: tuple[
        tuple[str, tuple[tuple[str, int | float], ...]], ...
    ]  # Tuples cubed:  [ flat_effects: [stat_effected, effect_value], percent_effects: [stat_effected, effect_value] ]
    duration: int


# Consumable Class - Inherits from Equipment
# Has different effect types - instant/over_time as well as percent/flat modifiers
class Consumable(Equipment):
    def __init__(
        self,
        item_id,
        name,
        instant_effects=None,
        over_time_effects=None,
        duration=0,
        rarity="Common",
    ):
        super().__init__(
            item_id,
            name,
            "Consumable",
            {},
            rarity,
            {},
        )

        if instant_effects is None:
            instant_effects = {
                "Flat_modifiers": {},
                "Percent_modifiers": {},
            }

        if over_time_effects is None:
            over_time_effects = {
                "Flat_modifiers": {},
                "Percent_modifiers": {},
            }

        self.__instant_effects = {
            effect_type: dict(modifiers)
            for effect_type, modifiers in instant_effects.items()
        }

        self.__over_time_effects = {
            effect_type: dict(modifiers)
            for effect_type, modifiers in over_time_effects.items()
        }

        self.__duration = duration

    # Get Info
    # Returns a ConsumableInfo object of the consumable's information
    # Params: None
    # Returns: ConsumableInfo - Consumable information
    def get_info(self):
        equipment_info = super().get_info()
        consumable_rarity = equipment_info.rarity
        return ConsumableInfo(
            item_id=self.item_id,
            name=self.name,
            rarity=consumable_rarity,
            instant_effects=(
                (
                    "Flat_modifiers",
                    tuple(self.__instant_effects["Flat_modifiers"].items()),
                ),
                (
                    "Percent_modifiers",
                    tuple(self.__instant_effects["Percent_modifiers"].items()),
                ),
            ),
            over_time_effects=(
                (
                    "Flat_modifiers",
                    tuple(self.__over_time_effects["Flat_modifiers"].items()),
                ),
                (
                    "Percent_modifiers",
                    tuple(self.__over_time_effects["Percent_modifiers"].items()),
                ),
            ),
            duration=self.__duration,
        )

    # Use Consumable
    # Uses the current consumable - Inputs cleaned in CLI - MAKE SURE ITEM IN BACKPACK
    # Params:   consumable - Consumable instance - Consumable to be used
    #           entity - Entity instance - entity using the item
    #           game_state - GameState instance - current game state for entity and item management
    # Return: None
    def use_consumable(
        consumable,
        entity,
        game_state,
    ):
        entity_info = entity.get_info()
        # Apply instant effects
        for modifier_type, modifiers in consumable.__instant_effects.items():

            # Flat modifiers
            if modifier_type == "Flat_modifiers":
                for stat, amount in modifiers.items():
                    stat = stat.lower()
                    # Convert modifier amount to int
                    amount = int(amount)
                    print(amount)
                    # Check if entity has the stat
                    if not hasattr(entity_info, stat.lower()):
                        continue
                    # Get current stat
                    current_value = getattr(entity_info, stat.lower())
                    # Calculate new stat
                    new_value = current_value + amount
                    # Debug health values
                    print(f"DEBUG - Current health: {entity_info.health}")
                    print(f"DEBUG - Potion amount: {amount}")
                    print(f"DEBUG - Calculated health: {new_value}")
                    # Prevent oveflow of health/mana
                    # max
                    max_stat = None
                    if stat == "health":
                        max_stat = entity_info.max_health
                    elif stat == "mana":
                        max_stat = getattr(entity_info, "max_mana", None)
                    # Prevent overflow
                    if max_stat is not None:
                        new_value = min(new_value, max_stat)

                    # Apply the new value
                    game_state.update_single_entity_stat(
                        entity_info.id, stat.lower(), new_value
                    )

            # Percent modifiers
            elif modifier_type == "Percent_modifiers":
                for stat, amount in modifiers.items():
                    stat = stat.lower()
                    # Convert percentage to int
                    amount = int(amount)
                    print(amount)
                    # Get current stat
                    current_value = getattr(entity_info, stat.lower())
                    # Calculate percentage change
                    modifier = current_value * (amount / 100)
                    # Calculate new stat
                    new_value = int(current_value + modifier)
                    # Debug health values
                    print(f"DEBUG - Current health: {entity_info.health}")
                    print(f"DEBUG - Potion amount: {amount}")
                    print(f"DEBUG - Calculated health: {new_value}")
                    # Prevent overflow of health/mana
                    # max
                    max_stat = None
                    if stat == "health":
                        max_stat = entity_info.max_health

                    elif stat == "mana":
                        max_stat = getattr(entity_info, "max_mana", None)
                    # Prevent stat from exceeding its maximum
                    if max_stat is not None:
                        new_value = min(new_value, max_stat)

                    # Apply the new value
                    game_state.update_single_entity_stat(
                        entity_info.id, stat.lower(), new_value
                    )
            entity_info = entity.get_info()
            print(f"DEBUG - Updated health: {entity_info.health}")

            # Add over time effects as a temp buff
            if consumable.__over_time_effects and consumable.__duration > 0:
                # Create formatted buff
                buff = {
                    "Name": consumable.name,
                    "Effects": consumable.__over_time_effects,
                    "Turns": consumable.__duration,
                }
                # Store temp buff
                game_state.add_temp_buff_to_entity(entity_info.id, buff)
                """entity.__temp_buffs.append(
                    {
                        "Name": consumable.__name,
                        "Effects": consumable.__over_time_effects,
                        "Turns": consumable.__duration,
                    }
                )"""

    # Create Consumable Memento
    # Saves the current consumable state
    # Params: None
    # Returns: ConsumableMemento
    def create_memento(self):
        return ConsumableMemento(
            equipment_memento=super().create_memento(),
            instant_effects=(
                (
                    "Flat_modifiers",
                    tuple(self.__instant_effects["Flat_modifiers"].items()),
                ),
                (
                    "Percent_modifiers",
                    tuple(self.__instant_effects["Percent_modifiers"].items()),
                ),
            ),
            over_time_effects=(
                (
                    "Flat_modifiers",
                    tuple(self.__over_time_effects["Flat_modifiers"].items()),
                ),
                (
                    "Percent_modifiers",
                    tuple(self.__over_time_effects["Percent_modifiers"].items()),
                ),
            ),
            duration=self.__duration,
        )

    # Restore Consumable Memento
    # Restores consumable state from a memento
    # Params: memento - ConsumableMemento
    # Returns: None
    def restore(self, memento):
        # Validate memento type
        if not isinstance(memento, ConsumableMemento):
            raise TypeError("Invalid Consumable Memento")

        # Restore inherited equipment state
        super().restore(memento.equipment_memento)

        # Restore instant effects
        self.__instant_effects = {
            effect_type: dict(effects)
            for effect_type, effects in memento.instant_effects
        }

        # Restore over time effects
        self.__over_time_effects = {
            effect_type: dict(effects)
            for effect_type, effects in memento.over_time_effects
        }

        # Restore duration
        self.__duration = memento.duration


# Small Health Potion Class - Inherits from Consumable Class
class SmallHealthPotion(Consumable):
    # Base Stats
    BASE_INSTANT_EFFECTS = {
        "Flat_modifiers": {"Health": "20"},
        "Percent_modifiers": {},
    }

    BASE_OVER_TIME_EFFECTS = {
        "Flat_modifiers": {},
        "Percent_modifiers": {},
    }

    BASE_DURATION = 0

    # Init with base and rolled stats
    def __init__(
        self,
        item_id,
        rarity="Common",
        instant_effects=None,
        over_time_effects=None,
    ):
        super().__init__(
            item_id,
            "SmallHealthPotion",
            instant_effects=(
                self.BASE_INSTANT_EFFECTS
                if instant_effects is None
                else instant_effects
            ),
            over_time_effects=(
                self.BASE_OVER_TIME_EFFECTS
                if over_time_effects is None
                else over_time_effects
            ),
            duration=self.BASE_DURATION,
            rarity=rarity,
        )


# Greater Health Potion Class - Inherits from Consumable Class
class GreaterHealthPotion(Consumable):
    # Base Stats
    BASE_INSTANT_EFFECTS = {
        "Flat_modifiers": {"Health": "50"},
        "Percent_modifiers": {},
    }

    BASE_OVER_TIME_EFFECTS = {
        "Flat_modifiers": {},
        "Percent_modifiers": {},
    }

    BASE_DURATION = 0

    # Init with base stat and rolled stats
    def __init__(
        self,
        item_id,
        rarity="Common",
        instant_effects=None,
        over_time_effects=None,
    ):
        super().__init__(
            item_id,
            "GreaterHealthPotion",
            instant_effects=(
                self.BASE_INSTANT_EFFECTS
                if instant_effects is None
                else instant_effects
            ),
            over_time_effects=(
                self.BASE_OVER_TIME_EFFECTS
                if over_time_effects is None
                else over_time_effects
            ),
            duration=self.BASE_DURATION,
            rarity=rarity,
        )


# Greater Health Potion Class - Inherits from Consumable Class
class SuperiorHealthPotion(Consumable):
    # Base Stats
    BASE_INSTANT_EFFECTS = {
        "Flat_modifiers": {"Health": "100"},
        "Percent_modifiers": {},
    }

    BASE_OVER_TIME_EFFECTS = {
        "Flat_modifiers": {},
        "Percent_modifiers": {},
    }

    BASE_DURATION = 0

    # Init with base and rolled stats
    def __init__(
        self,
        item_id,
        rarity="Common",
        instant_effects=None,
        over_time_effects=None,
    ):
        super().__init__(
            item_id,
            "SuperiorHealthPotion",
            instant_effects=(
                self.BASE_INSTANT_EFFECTS
                if instant_effects is None
                else instant_effects
            ),
            over_time_effects=(
                self.BASE_OVER_TIME_EFFECTS
                if over_time_effects is None
                else over_time_effects
            ),
            duration=self.BASE_DURATION,
            rarity=rarity,
        )


# Mana Potion Class - Inherits from Consumable Class
class ManaPotion(Consumable):
    # Base Stats
    BASE_INSTANT_EFFECTS = {
        "Flat_modifiers": {"Mana": "50"},
        "Percent_modifiers": {},
    }

    BASE_OVER_TIME_EFFECTS = {
        "Flat_modifiers": {},
        "Percent_modifiers": {},
    }

    BASE_DURATION = 0

    # Init with base and rolled stats
    def __init__(
        self,
        item_id,
        rarity="Common",
        instant_effects=None,
        over_time_effects=None,
    ):
        super().__init__(
            item_id,
            "ManaPotion",
            instant_effects=(
                self.BASE_INSTANT_EFFECTS
                if instant_effects is None
                else instant_effects
            ),
            over_time_effects=(
                self.BASE_OVER_TIME_EFFECTS
                if over_time_effects is None
                else over_time_effects
            ),
            duration=self.BASE_DURATION,
            rarity=rarity,
        )


# Greater Health Potion Class - Inherits from Consumable Class
class TurtleMasterPotion(Consumable):
    # Base Stats
    BASE_INSTANT_EFFECTS = {
        "Flat_modifiers": {},
        "Percent_modifiers": {"Health": "10"},
    }

    BASE_OVER_TIME_EFFECTS = {
        "Flat_modifiers": {"Speed": "-3", "Defence": "10"},
        "Percent_modifiers": {"Health": "10", "Defence": "20"},
    }

    BASE_DURATION = 5

    # Init with base and rolled stats
    def __init__(
        self,
        item_id,
        rarity="Common",
        instant_effects=None,
        over_time_effects=None,
    ):
        super().__init__(
            item_id,
            "TurtleMasterPotion",
            instant_effects=(
                self.BASE_INSTANT_EFFECTS
                if instant_effects is None
                else instant_effects
            ),
            over_time_effects=(
                self.BASE_OVER_TIME_EFFECTS
                if over_time_effects is None
                else over_time_effects
            ),
            duration=self.BASE_DURATION,
            rarity=rarity,
        )


# Create Equipment
# Creates equipment with rarity-based randomized effects
# Params: equipment_name - str - Type of equipment
#         item_id - int - Unique item ID
#         rarity - str - Equipment rarity
#         rolled_effects - dict or None - Saved rolled effects          - Weapons/Armor/Acc
#         instant_effects - dict or None - Saved instant effects        - Consumables
#         over_time_effects - dict or None - Saved over time effects    - Consumables
# Returns: Equipment or None
def create_equipment(
    equipment_name,
    item_id,
    rarity="Common",
    rolled_effects=None,
    instant_effects=None,
    over_time_effects=None,
):
    # Normalize inputs
    equipment_name = equipment_name.lower()
    rarity = rarity.capitalize()

    # Validate rarity
    if rarity not in RARITY_CONFIG:
        raise ValueError("Invalid equipment rarity!")

    # Empty equipment classes
    empty_classes = {
        "none_wep": NoneWeapon,
        "none_armor": NoneArmor,
        "none_acc": NoneAccessory,
    }

    # Equipment classes
    equipment_classes = {
        "ironsword": IronSword,
        "curseddagger": CursedDagger,
        "magestaff": MageStaff,
        "ironchestplate": IronChestplate,
        "leathertunic": LeatherTunic,
        "scoutarmor": ScoutArmor,
        "ringofthesorcerer": RingOfTheSorcerer,
        "amuletofvitality": AmuletOfVitality,
        "ringofhaste": RingOfHaste,
    }

    # Consumable classes
    consumable_classes = {
        "smallhealthpotion": SmallHealthPotion,
        "greaterhealthpotion": GreaterHealthPotion,
        "superiorhealthpotion": SuperiorHealthPotion,
        "manapotion": ManaPotion,
        "turtlemasterpotion": TurtleMasterPotion,
    }

    # Create empty equipment
    if equipment_name in empty_classes:
        return empty_classes[equipment_name]()

    # Create regular equipment
    if equipment_name in equipment_classes:

        equipment_class = equipment_classes[equipment_name]

        # Generate effects if not previously provided
        if rolled_effects is None:
            rolled_effects = roll_equipment_effects(
                equipment_class.BASE_EFFECTS,
                rarity,
            )

        return equipment_class(
            item_id,
            rarity,
            rolled_effects,
        )

    # Create consumable
    if equipment_name in consumable_classes:

        consumable_class = consumable_classes[equipment_name]

        # Scale instant effects
        if instant_effects is None:
            instant_effects = scale_consumable_effects(
                consumable_class.BASE_INSTANT_EFFECTS,
                rarity,
            )

        # Scale over time effects
        if over_time_effects is None:
            over_time_effects = scale_consumable_effects(
                consumable_class.BASE_OVER_TIME_EFFECTS,
                rarity,
            )

        return consumable_class(
            item_id,
            rarity,
            instant_effects,
            over_time_effects,
        )

    # Invalid equipment name
    return None


# Get Equipment Names
# Gets all valid equipment names
# Params: None
# Returns: tuple - All valid equipment names
def get_equipment_names():
    return (
        "ironsword",
        "curseddagger",
        "magestaff",
        "ironchestplate",
        "leathertunic",
        "scoutarmor",
        "ringofthesorcerer",
        "amuletofvitality",
        "ringofhaste",
        "none_wep",
        "none_armor",
        "none_acc",
        "smallhealthpotion",
        "greaterhealthpotion",
        "superiorhealthpotion",
        "manapotion",
        "turtlemasterpotion",
    )

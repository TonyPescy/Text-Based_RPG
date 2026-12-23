"""
Author: Tony Pescatore
Major:  Computer Science
Creation Date: September 21, 2026
Due Date: Multiple Due Dates
Course: CPSC 520
Professor: Dr. Schwesinger
Assignment: Text Based RPG
Filename: test_domain_library.py
Purpose: Utilizes unittest to test all of the classes and methods in domain_library.py file
"""

"""
NOTE: These commands are written with the idea that they will only be called with
the correct typing or the expected correct parameters from the CLIs process command. 
As such this testing may lack certain cases. This is handled in the CLI, which is
why the CLI test file is far larger than any other test file. To avoid the extra 
redundant code in this file as well as the grid.py, we will only be looking at 
cases that can be tested without an entire refactor of all of the entire game logic.

TLDR: This will primarily test only success cases as any and all error handling of 
these functions are handled within the CLI prior to calling this function.
"""

# imports
import unittest
from decimal import Decimal
from fractions import Fraction
import domain_library as dl
from equipment import equipment


class TestDomainLibrary(unittest.TestCase):
    def assert_enum_values(self, enum_class, expected):
        self.assertEqual(tuple(member.value for member in enum_class), expected)
        for member in enum_class:
            with self.subTest(member=member):
                self.assertIs(enum_class(member.value), member)

    def assert_validation_cases(self, validator, cases, expected):
        for value in cases:
            with self.subTest(value=value):
                self.assertIs(validator(value), expected)

    def test_integer_valid_arguments(self):
        for values in [
            (0,),
            (-1,),
            (10**100,),
            ("12",),
            (" -12 ",),
            ("+0",),
            ("001",),
            ("1_000",),
            ("１２",),
            (0, "1", -2, "3"),
            tuple(range(100)),
        ]:
            with self.subTest(values=values):
                self.assertIs(dl.are_valid_ints(*values), True)

    def test_integer_invalid_arguments(self):
        for value in [
            None,
            "",
            " ",
            "1.0",
            "1e2",
            "0x10",
            "abc",
            [],
            {},
            (),
            set(),
            complex(1, 0),
            float("inf"),
            float("-inf"),
            float("nan"),
            Decimal("NaN"),
            Decimal("Infinity"),
            object(),
        ]:
            for values in [(value,), (value, 1), (1, value), (1, value, 2)]:
                with self.subTest(values=values):
                    self.assertIs(dl.are_valid_ints(*values), False)

    def test_integer_no_arguments(self):
        self.assertIs(dl.are_valid_ints(), False)

    def test_integer_conversion_semantics(self):
        # The current contract is int conversion, not strict integer typing.
        self.assert_validation_cases(
            dl.are_valid_ints,
            [True, False, 1.9, -1.9, b"12", Decimal("2.5"), Fraction(3, 2)],
            True,
        )

    def test_base_inventory(self):
        inventory = dl.create_base_inventory()
        self.assertIsInstance(inventory, list)
        self.assertEqual(len(inventory), 3)
        for item, cls, slot in zip(
            inventory,
            (equipment.NoneWeapon, equipment.NoneArmor, equipment.NoneAccessory),
            ("Weapon", "Armor", "Accessory"),
        ):
            with self.subTest(slot=slot):
                self.assertIs(type(item), cls)
                self.assertEqual(item.name, "None")
                self.assertEqual(item.slot, slot)
                self.assertEqual(item.item_id, 0)
                self.assertEqual(item.rarity, "Common")
                self.assertEqual(item.effects, {})
                self.assertEqual(item.base_effects, {})
                self.assertEqual(item.rolled_effects, {})

    def test_base_inventory_independence(self):
        first = dl.create_base_inventory()
        second = dl.create_base_inventory()
        self.assertIsNot(first, second)
        for a, b in zip(first, second):
            self.assertIsNot(a, b)
            self.assertEqual(a.get_info(), b.get_info())
        first.pop()
        self.assertEqual(len(second), 3)
        self.assertEqual(len(dl.create_base_inventory()), 3)

    def test_equipment_slot_values(self):
        self.assert_enum_values(dl.EquipmentSlot, ("Weapon", "Armor", "Accessory"))
        self.assert_enum_values(dl.EquipmentSlotIndex, (0, 1, 2))

    def test_slot_indexes_match_inventory(self):
        inventory = dl.create_base_inventory()
        for slot in dl.EquipmentSlot:
            with self.subTest(slot=slot):
                self.assertEqual(
                    inventory[dl.EquipmentSlotIndex[slot.name].value].slot, slot.value
                )

    def test_valid_entities(self):
        for name in ("warrior", "mage", "skeleton", "goblin", "ogre"):
            self.assert_validation_cases(
                dl.is_valid_entity,
                (name, name.upper(), name.title(), name[0].upper() + name[1:]),
                True,
            )

    def test_invalid_entities(self):
        self.assert_validation_cases(
            dl.is_valid_entity,
            (
                "",
                " ",
                " warrior",
                "mage ",
                "goblins",
                "dragon",
                "fireball",
                "ogre\x00",
                None,
                1,
                True,
                [],
                {},
                b"mage",
                object(),
            ),
            False,
        )

    def test_valid_spells(self):
        for name in ("fireball", "heal", "frostbolt"):
            self.assert_validation_cases(
                dl.is_valid_spell,
                (name, name.upper(), name.title(), name[0].upper() + name[1:]),
                True,
            )

    def test_invalid_spells(self):
        self.assert_validation_cases(
            dl.is_valid_spell,
            (
                "",
                " ",
                " heal",
                "heal ",
                "fire ball",
                "frost",
                "warrior",
                "heal\x00",
                None,
                1,
                True,
                [],
                {},
                b"heal",
                object(),
            ),
            False,
        )

    def test_attack_types(self):
        self.assert_enum_values(dl.AttackTypes, ("Melee", "Ranged"))

    def test_attack_ranges(self):
        self.assertEqual(dl.MELEE_RANGE, 1)
        self.assertEqual(dl.RANGED_RANGE, 3)
        self.assertGreater(dl.RANGED_RANGE, dl.MELEE_RANGE)

    def test_spell_types(self):
        self.assert_enum_values(dl.SpellTypes, ("Offensive", "Support", "Control"))

    def test_spell_effects(self):
        self.assert_enum_values(dl.SpellEffects, ("Frostbolt",))
        self.assertEqual(dl.SpellEffects.FROSTBOLT.name, "FROSTBOLT")

    def test_invalid_enum_values(self):
        for cls, value in [
            (dl.EquipmentSlot, "weapon"),
            (dl.EquipmentSlotIndex, -1),
            (dl.EquipmentSlotIndex, 3),
            (dl.AttackTypes, "Magic"),
            (dl.SpellTypes, "Unknown"),
            (dl.SpellEffects, "Heal"),
        ]:
            with self.subTest(cls=cls, value=value), self.assertRaises(ValueError):
                cls(value)

    def test_dead_status(self):
        self.assertEqual(
            dl.DEAD_STATUS,
            {
                "Name": "Dead",
                "Effects": {"Flat_modifiers": {}, "Percent_modifiers": {}},
                "Turns": 3,
            },
        )


if __name__ == "__main__":
    unittest.main()

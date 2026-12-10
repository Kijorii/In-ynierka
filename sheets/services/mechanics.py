import math
import random
from dataclasses import dataclass
from typing import Dict, List, Tuple, Any


@dataclass
class DiceRollResult:
    rolls: List[int]
    total: int
    is_critical: bool = False
    is_fumble: bool = False
    special_note: str = ""


class DnDMechanicsEngine:
    """Silnik obliczeniowy mechaniki Dungeons & Dragons 5e (SRD 2014)."""

    XP_THRESHOLDS = [
        0, 300, 900, 2700, 6500, 14000, 23000, 34000, 48000, 64000,
        85000, 100000, 120000, 140000, 165000, 195000, 225000, 265000, 305000, 355000
    ]

    CLASS_SAVES = {
        'Barbarian': ['str', 'con'], 'Bard': ['dex', 'cha'], 'Cleric': ['wis', 'cha'],
        'Druid': ['int', 'wis'], 'Fighter': ['str', 'con'], 'Monk': ['str', 'dex'],
        'Paladin': ['wis', 'cha'], 'Ranger': ['str', 'dex'], 'Rogue': ['dex', 'int'],
        'Sorcerer': ['con', 'cha'], 'Warlock': ['wis', 'cha'], 'Wizard': ['int', 'wis']
    }

    FULL_CASTER_SLOTS = {
        1: [2,0,0,0,0,0,0,0,0], 2: [3,0,0,0,0,0,0,0,0], 3: [4,2,0,0,0,0,0,0,0],
        4: [4,3,0,0,0,0,0,0,0], 5: [4,3,2,0,0,0,0,0,0], 6: [4,3,3,0,0,0,0,0,0],
        7: [4,3,3,1,0,0,0,0,0], 8: [4,3,3,2,0,0,0,0,0], 9: [4,3,3,3,1,0,0,0,0],
        10: [4,3,3,3,2,0,0,0,0], 11: [4,3,3,3,2,1,0,0,0], 12: [4,3,3,3,2,1,0,0,0],
        13: [4,3,3,3,2,1,1,0,0], 14: [4,3,3,3,2,1,1,0,0], 15: [4,3,3,3,2,1,1,1,0],
        16: [4,3,3,3,2,1,1,1,0], 17: [4,3,3,3,2,1,1,1,1], 18: [4,3,3,3,3,1,1,1,1],
        19: [4,3,3,3,3,2,1,1,1], 20: [4,3,3,3,3,2,2,1,1]
    }

    HALF_CASTER_SLOTS = {
        1: [0,0,0,0,0,0,0,0,0], 2: [2,0,0,0,0,0,0,0,0], 3: [3,0,0,0,0,0,0,0,0],
        4: [3,0,0,0,0,0,0,0,0], 5: [4,2,0,0,0,0,0,0,0], 6: [4,2,0,0,0,0,0,0,0],
        7: [4,3,0,0,0,0,0,0,0], 8: [4,3,0,0,0,0,0,0,0], 9: [4,3,2,0,0,0,0,0,0],
        10: [4,3,2,0,0,0,0,0,0], 11: [4,3,3,0,0,0,0,0,0], 12: [4,3,3,0,0,0,0,0,0],
        13: [4,3,3,1,0,0,0,0,0], 14: [4,3,3,1,0,0,0,0,0], 15: [4,3,3,2,0,0,0,0,0],
        16: [4,3,3,2,0,0,0,0,0], 17: [4,3,3,3,1,0,0,0,0], 18: [4,3,3,3,1,0,0,0,0],
        19: [4,3,3,3,2,0,0,0,0], 20: [4,3,3,3,2,0,0,0,0]
    }

    WARLOCK_SLOTS = {
        1: (1, 1), 2: (2, 1), 3: (2, 2), 4: (2, 2), 5: (2, 3), 6: (2, 3),
        7: (2, 4), 8: (2, 4), 9: (2, 5), 10: (2, 5), 11: (3, 5), 12: (3, 5),
        13: (3, 5), 14: (3, 5), 15: (3, 5), 16: (3, 5), 17: (4, 5), 18: (4, 5),
        19: (4, 5), 20: (4, 5)
    }

    @staticmethod
    def ability_modifier(score: int) -> int:
        return math.floor((score - 10) / 2)

    @staticmethod
    def format_modifier(mod: int) -> str:
        return f"+{mod}" if mod >= 0 else str(mod)

    @staticmethod
    def proficiency_bonus(level: int) -> int:
        return 2 + (max(1, level) - 1) // 4

    @classmethod
    def get_all_modifiers(cls, sheet) -> Dict[str, int]:
        return {
            'str': cls.ability_modifier(sheet.str_score),
            'dex': cls.ability_modifier(sheet.dex_score),
            'con': cls.ability_modifier(sheet.con_score),
            'int': cls.ability_modifier(sheet.int_score),
            'wis': cls.ability_modifier(sheet.wis_score),
            'cha': cls.ability_modifier(sheet.cha_score),
        }

    @classmethod
    def calculate_ac(cls, sheet, all_equipment: List[Dict[str, Any]]) -> int:
        mods = cls.get_all_modifiers(sheet)
        base_ac = 10 + mods['dex']
        is_unarmored = True
        shield_bonus = 2 if sheet.equipped_shield and sheet.equipped_shield != 'none' else 0

        if sheet.equipped_armor and sheet.equipped_armor != 'none':
            armor_obj = next((a for a in all_equipment if a.get('name') == sheet.equipped_armor), None)
            if armor_obj and 'armor_class' in armor_obj:
                is_unarmored = False
                ac_base = armor_obj['armor_class'].get('base', 10)
                cat = armor_obj.get('armor_category', '')
                if cat == 'Light':
                    base_ac = ac_base + mods['dex']
                elif cat == 'Medium':
                    base_ac = ac_base + min(2, mods['dex'])
                elif cat == 'Heavy':
                    base_ac = ac_base

        if is_unarmored:
            if sheet.char_class == 'Barbarian':
                base_ac = 10 + mods['dex'] + mods['con']
            elif sheet.char_class == 'Monk' and shield_bonus == 0:
                base_ac = 10 + mods['dex'] + mods['wis']

        return base_ac + shield_bonus

    @classmethod
    def calculate_carrying_capacity(cls, str_score: int) -> int:
        return max(1, str_score) * 15

    @classmethod
    def calculate_coin_weight(cls, cp: int, sp: int, ep: int, gp: int, pp: int) -> float:
        return (cp + sp + ep + gp + pp) / 50.0

    @classmethod
    def get_magic_stat(cls, char_class: str) -> str:
        if char_class in ['Cleric', 'Druid', 'Ranger']:
            return 'wis'
        if char_class in ['Bard', 'Paladin', 'Sorcerer', 'Warlock']:
            return 'cha'
        return 'int'

    @classmethod
    def get_spell_slots_for_class(cls, char_class: str, level: int) -> List[int]:
        if char_class in ['Bard', 'Cleric', 'Druid', 'Sorcerer', 'Wizard']:
            return cls.FULL_CASTER_SLOTS.get(level, [0] * 9)
        if char_class in ['Paladin', 'Ranger']:
            return cls.HALF_CASTER_SLOTS.get(level, [0] * 9)
        return [0] * 9

    @classmethod
    def next_level_xp(cls, level: int) -> Any:
        return cls.XP_THRESHOLDS[level] if 1 <= level < 20 else "MAX"

    @classmethod
    def can_level_up(cls, level: int, current_xp: int) -> bool:
        if level >= 20:
            return False
        return current_xp >= cls.XP_THRESHOLDS[level]

    @staticmethod
    def roll_ability_scores_4d6_drop_lowest() -> List[int]:
        rolls = []
        for _ in range(6):
            dice = [random.randint(1, 6) for _ in range(4)]
            dice.remove(min(dice))
            rolls.append(sum(dice))
        rolls.sort(reverse=True)
        return rolls


class VampireV5Engine:
    """Silnik mechaniki Wampir: Maskarada Edycja 5 (V5)."""

    BLOOD_POTENCY_TABLE = {
        0: {'surge': '+1 kość', 'mend': '1 Powierzchowne', 'power_bonus': 'Brak', 'reroll': 'Brak', 'penalty': 'Brak', 'bane': '0'},
        1: {'surge': '+2 kości', 'mend': '1 Powierzchowne', 'power_bonus': 'Brak', 'reroll': 'Poziom 1', 'penalty': 'Brak', 'bane': '2'},
        2: {'surge': '+2 kości', 'mend': '2 Powierzchowne', 'power_bonus': '+1 kość', 'reroll': 'Poziom 1', 'penalty': 'Zwierzęta i worki: -1 Głodu', 'bane': '2'},
        3: {'surge': '+3 kości', 'mend': '2 Powierzchowne', 'power_bonus': '+1 kość', 'reroll': 'Poziom 2 i niższe', 'penalty': 'Zwierzęta i worki: brak zaspokojenia', 'bane': '3'},
        4: {'surge': '+3 kości', 'mend': '3 Powierzchowne', 'power_bonus': '+2 kości', 'reroll': 'Poziom 2 i niższe', 'penalty': 'Ludzie dają o 1 Głodu mniej', 'bane': '3'},
        5: {'surge': '+4 kości', 'mend': '3 Powierzchowne', 'power_bonus': '+2 kości', 'reroll': 'Poziom 3 i niższe', 'penalty': 'Ludzie dają o 1 Głodu mniej; bez zabicia maks. 2 Głód', 'bane': '4'},
    }

    @staticmethod
    def calculate_health_max(stamina: int, modifier: int = 0) -> int:
        return max(1, stamina + 3 + modifier)

    @staticmethod
    def calculate_willpower_max(composure: int, resolve: int, modifier: int = 0) -> int:
        return max(1, composure + resolve + modifier)

    @classmethod
    def get_blood_potency_stats(cls, potency: int) -> Dict[str, str]:
        clamped = max(0, min(5, potency))
        return cls.BLOOD_POTENCY_TABLE[clamped]

    @staticmethod
    def evaluate_dice_pool(normal_rolls: List[int], hunger_rolls: List[int]) -> Dict[str, Any]:
        """Oblicza sukcesy, Krwawe Krytyki (Messy Critical) oraz Bestialskie Porażki."""
        normal_tens = sum(1 for d in normal_rolls if d == 10)
        hunger_tens = sum(1 for d in hunger_rolls if d == 10)
        hunger_ones = sum(1 for d in hunger_rolls if d == 1)
        regular_successes = sum(1 for d in (normal_rolls + hunger_rolls) if 6 <= d <= 9)

        total_tens = normal_tens + hunger_tens
        crit_pairs = total_tens // 2
        total_successes = regular_successes + total_tens + (crit_pairs * 2)

        is_messy_critical = crit_pairs > 0 and hunger_tens > 0
        is_bestial_failure = total_successes == 0 and hunger_ones > 0

        return {
            'successes': total_successes,
            'crit_pairs': crit_pairs,
            'is_messy_critical': is_messy_critical,
            'is_bestial_failure': is_bestial_failure,
        }
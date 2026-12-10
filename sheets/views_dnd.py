import json
import os
import random
import math
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.conf import settings
from django.http import HttpResponse
from .models import DnDCharacter, DnDCompendiumEntry
from .services.mechanics import DnDMechanicsEngine
from .services.pdf_exporter import build_dnd_pdf_buffer

SPELLS_KNOWN = {
    'Bard': [0, 4, 5, 6, 7, 8, 9, 10, 11, 12, 14, 15, 15, 16, 18, 19, 19, 20, 22, 22, 22],
    'Sorcerer': [0, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 12, 13, 13, 14, 14, 15, 15, 15, 15],
    'Warlock': [0, 2, 3, 4, 5, 6, 7, 8, 9, 10, 10, 11, 11, 12, 12, 13, 13, 14, 14, 15, 15],
    'Ranger': [0, 0, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7, 7, 8, 8, 9, 9, 10, 10, 11, 11]
}

SRD_SUBCLASSES = {
    'Barbarian': ['Path of the Berserker'], 'Bard': ['College of Lore'], 'Cleric': ['Life Domain'],
    'Druid': ['Circle of the Land'], 'Fighter': ['Champion'], 'Monk': ['Way of the Open Hand'],
    'Paladin': ['Oath of Devotion'], 'Ranger': ['Hunter'], 'Rogue': ['Thief'],
    'Sorcerer': ['Draconic Bloodline'], 'Warlock': ['The Fiend'], 'Wizard': ['School of Evocation']
}

SRD_FEATS = [
    {"name": "Alert", "desc": "+5 do Inicjatywy, nie możesz być zaskoczony."},
    {"name": "Athlete", "desc": "Wstawanie kosztuje 5 stóp ruchu. Wspinaczka nie kosztuje dodatkowego ruchu."},
    {"name": "Actor", "desc": "Ułatwienie w Oszustwie i Występach przy udawaniu kogoś innego."},
    {"name": "Crossbow Expert", "desc": "Ignorujesz ładowanie kusz. Strzał w zwarciu nie ma Utrudnienia."},
    {"name": "Dual Wielder", "desc": "+1 do AC przy walce dwiema broniami. Możesz używać cięższych broni."},
    {"name": "Great Weapon Master", "desc": "Zadeklaruj -5 do ataku, aby dostać +10 do obrażeń bronią dwuręczną."},
    {"name": "Healer", "desc": "Zestawy lecznicze przywracają 1k6+4 PŻ oraz ilość PŻ równą poziomowi postaci."},
    {"name": "Lucky", "desc": "Masz 3 punkty Szczęścia na Długi Odpoczynek, by przerzucać d20."},
    {"name": "Mage Slayer", "desc": "Atak okazyjny na wroga rzucającego czar obok ciebie. Masz Ułatwienie na rzuty przeciwko jego czarom."},
    {"name": "Magic Initiate", "desc": "Wybierz klasę: uczysz się od niej 2 sztuczek i jednego czaru 1. poziomu."},
    {"name": "Mobile", "desc": "Szybkość +10 stóp. Atak w zwarciu ignoruje ataki okazyjne od tego wroga."},
    {"name": "Observant", "desc": "+5 do Pasywnej Percepcji i Pasywnego Śledztwa. Umiesz czytać z ruchu warg."},
    {"name": "Polearm Master", "desc": "Gdy używasz broni drzewcowej, możesz zaatakować obuchem jako akcją bonusową (1k4)."},
    {"name": "Resilient", "desc": "Zyskujesz biegłość w wybranym Rzucie Obronnym."},
    {"name": "Sentinel", "desc": "Trafienie atakiem okazyjnym zmniejsza szybkość wroga do 0 na tę turę."},
    {"name": "Sharpshooter", "desc": "Atak na długi dystans nie ma Utrudnienia. -5 do ataku za +10 do obrażeń dystansowych."},
    {"name": "Shield Master", "desc": "Jeśli wykonasz akcję ataku, możesz użyć akcji bonusowej, by popchnąć wroga tarczą."},
    {"name": "Skulker", "desc": "Ukrywanie się z Ułatwieniem. Chybienie atakiem dystansowym nie ujawnia twojej pozycji."},
    {"name": "Tough", "desc": "Zyskujesz +2 PŻ za każdy posiadany poziom."},
    {"name": "War Caster", "desc": "Ułatwienie w rzutach na koncentrację. Możesz rzucać czary w ramach ataku okazyjnego."}
]


def get_asi_levels(char_class):
    if char_class == 'Fighter':
        return [4, 6, 8, 12, 14, 16, 19]
    if char_class == 'Rogue':
        return [4, 8, 10, 12, 16, 19]
    return [4, 8, 12, 16, 19]


def get_all_feats():
    feats = list(SRD_FEATS)
    for e in DnDCompendiumEntry.objects.filter(category='feat'):
        feats.append({"name": e.name, "desc": e.description or e.mechanics or "Brak opisu."})
    return feats


def load_json_data(filename):
    path = os.path.join(settings.BASE_DIR, 'srd_data', 'src', '2014', filename)
    base_data = []
    if os.path.exists(path):
        with open(path, 'r', encoding='utf-8') as f:
            base_data = json.load(f)

    if filename == 'spells.json':
        for e in DnDCompendiumEntry.objects.filter(category='spell'):
            lvl = next((int(d) for d in e.subtitle if d.isdigit()), 1)
            base_data.append({
                'name': e.name, 'level': lvl,
                'casting_time': e.subtitle or '1 akcja',
                'range': e.mechanics or '60 ft.',
                'desc': [e.description or e.mechanics or 'Brak opisu.'],
                'classes': [{'name': c} for c in ['Bard', 'Cleric', 'Druid', 'Paladin', 'Ranger', 'Sorcerer', 'Warlock', 'Wizard']]
            })
    elif filename == 'races.json':
        for e in DnDCompendiumEntry.objects.filter(category='race'):
            base_data.append({
                'name': e.name, 'speed': 30, 'size': e.subtitle or 'Średni',
                'traits': [{'name': e.mechanics}] if e.mechanics else [],
                'languages': [{'name': 'Common'}], 'ability_bonuses': []
            })
    elif filename == 'classes.json':
        for e in DnDCompendiumEntry.objects.filter(category='class'):
            hd = int(''.join(filter(str.isdigit, e.subtitle)) or 8)
            base_data.append({
                'name': e.name, 'hit_die': hd, 'proficiencies': [],
                'starting_equipment': [], 'starting_equipment_options': []
            })
    elif filename == 'backgrounds.json':
        for e in DnDCompendiumEntry.objects.filter(category='background'):
            base_data.append({
                'name': e.name,
                'feature': {'name': e.subtitle or e.name, 'desc': [e.description or e.mechanics or '']},
                'starting_proficiencies': [], 'starting_equipment': []
            })
    elif filename == 'equipment.json':
        for e in DnDCompendiumEntry.objects.filter(category__in=['weapon', 'armor', 'gear']):
            item_dict = {'name': e.name, 'weight': 1}
            if e.category == 'weapon':
                item_dict['equipment_category'] = {'index': 'weapon', 'name': 'Weapon'}
                item_dict['weapon_range'] = 'Melee'
                item_dict['damage'] = {'damage_dice': e.subtitle or '1d6', 'damage_type': {'name': e.mechanics or 'physical'}}
            elif e.category == 'armor':
                ac_num = int(''.join(filter(str.isdigit, e.subtitle)) or 12)
                item_dict['equipment_category'] = {'index': 'armor', 'name': 'Armor'}
                item_dict['armor_category'] = 'Medium'
                item_dict['armor_class'] = {'base': ac_num, 'dex_bonus': True}
            else:
                item_dict['equipment_category'] = {'index': 'adventuring-gear', 'name': e.subtitle or 'Gear'}
            base_data.append(item_dict)

    return base_data


# --- HUB I KOMPENDIUM D&D 5e ---
def dnd5e_hub_view(request):
    return render(request, 'dnd5e_hub.html')


def spells_list_view(request):
    return render(request, 'spells_list.html', {'spells': load_json_data('spells.json')[:50]})


def classes_list_view(request):
    return render(request, 'classes_list.html', {'classes': load_json_data('classes.json')})


def races_list_view(request):
    return render(request, 'races_list.html', {'races': load_json_data('races.json')})


def equipment_list_view(request):
    data = load_json_data('equipment.json')
    weapons, armors, gear = [], [], []
    for item in data:
        if 'name' not in item:
            continue
        cat = item.get('equipment_category', {}).get('index')
        if cat == 'weapon':
            weapons.append(item)
        elif cat == 'armor':
            armors.append(item)
        else:
            gear.append(item)
    return render(request, 'equipment_list.html', {'weapons': weapons, 'armors': armors, 'gear': gear})


# --- ZARZĄDZANIE KARTĄ D&D 5e ---
@login_required(login_url='/admin/')
def create_dnd_sheet_view(request):
    sheet = DnDCharacter.objects.create(user=request.user, name="Nowa Postać D&D", used_spell_slots=[0] * 9)
    return redirect('dnd_editor', id=sheet.id)


@login_required(login_url='/admin/')
def delete_dnd_sheet_view(request, id):
    sheet = get_object_or_404(DnDCharacter, id=id, user=request.user)
    if request.method == "POST" and request.POST.get('confirm_name') == sheet.name:
        sheet.delete()
    return redirect('dashboard')


@login_required(login_url='/admin/')
def dnd_editor_view(request, id):
    sheet = get_object_or_404(DnDCharacter, id=id, user=request.user)

    if request.method == "POST":
        action = request.POST.get('action', 'save')

        sheet.str_score = int(request.POST.get('str') or 10)
        sheet.dex_score = int(request.POST.get('dex') or 10)
        sheet.con_score = int(request.POST.get('con') or 10)
        sheet.int_score = int(request.POST.get('int') or 10)
        sheet.wis_score = int(request.POST.get('wis') or 10)
        sheet.cha_score = int(request.POST.get('cha') or 10)

        sheet.current_hp = int(request.POST.get('current_hp') or 0)
        sheet.temp_hp = int(request.POST.get('temp_hp') or 0)
        sheet.exp = int(request.POST.get('exp') or 0)
        sheet.spent_hd = int(request.POST.get('spent_hd') or 0)
        sheet.inspiration = bool(request.POST.get('inspiration'))
        sheet.alignment = request.POST.get('alignment', 'Neutralny')

        sheet.saves = request.POST.getlist('saves')
        sheet.skills = request.POST.getlist('skills')
        sheet.equipment = request.POST.get('equipment', '')
        if 'invocations' in request.POST:
            sheet.invocations = request.POST.get('invocations', '')

        sheet.cp = int(request.POST.get('coin_cp') or 0)
        sheet.sp = int(request.POST.get('coin_sp') or 0)
        sheet.ep = int(request.POST.get('coin_ep') or 0)
        sheet.gp = int(request.POST.get('coin_gp') or 0)
        sheet.pp = int(request.POST.get('coin_pp') or 0)

        sheet.proficiencies_lang = request.POST.get('proficiencies_lang', '')
        sheet.features_traits = request.POST.get('features_traits', '')
        sheet.personality_traits = request.POST.get('personality_traits', '')
        sheet.ideals = request.POST.get('ideals', '')
        sheet.bonds = request.POST.get('bonds', '')
        sheet.flaws = request.POST.get('flaws', '')
        sheet.attacks_notes = request.POST.get('attacks_notes', '')

        sheet.age = request.POST.get('age', '')
        sheet.height = request.POST.get('height', '')
        sheet.weight = request.POST.get('weight', '')
        sheet.eyes = request.POST.get('eyes', '')
        sheet.skin = request.POST.get('skin', '')
        sheet.hair = request.POST.get('hair', '')
        sheet.appearance = request.POST.get('appearance', '')
        sheet.backstory = request.POST.get('backstory', '')
        sheet.allies = request.POST.get('allies', '')
        sheet.faction_name = request.POST.get('faction_name', '')
        sheet.additional_features = request.POST.get('additional_features', '')
        sheet.treasure = request.POST.get('treasure', '')

        sheet.equipped_armor = request.POST.get('equipped_armor', 'none')
        sheet.equipped_shield = request.POST.get('equipped_shield', 'none')
        sheet.main_weapon = request.POST.get('main_weapon', 'none')
        sheet.off_weapon = request.POST.get('off_weapon', 'none')

        sheet.used_spell_slots = [int(request.POST.get(f'slot_{i}') or 0) for i in range(1, 10)]
        sheet.used_warlock_slots = int(request.POST.get('warlock_slots') or 0)
        sheet.used_resources = {key[4:]: int(val or 0) for key, val in request.POST.items() if key.startswith('res_')}
        sheet.death_successes = sum(1 for i in range(1, 4) if request.POST.get(f'ds_s{i}'))
        sheet.death_failures = sum(1 for i in range(1, 4) if request.POST.get(f'ds_f{i}'))

        if action == 'long_rest':
            sheet.current_hp = sheet.max_hp
            sheet.temp_hp = 0
            sheet.spent_hd = max(0, sheet.spent_hd - max(1, sheet.level // 2))
            sheet.used_spell_slots = [0] * 9
            sheet.used_warlock_slots = 0
            sheet.used_resources = {k: 0 for k in sheet.used_resources.keys()}
        elif action == 'short_rest':
            hd_to_spend = int(request.POST.get('hd_to_spend') or 0)
            if hd_to_spend > 0:
                con_mod = DnDMechanicsEngine.ability_modifier(sheet.con_score)
                class_info = next((c for c in load_json_data('classes.json') if c['name'] == sheet.char_class), None)
                hd_val = class_info.get('hit_die', 8) if class_info else 8
                healing = sum(max(1, random.randint(1, hd_val) + con_mod) for _ in range(hd_to_spend))
                sheet.current_hp = min(sheet.max_hp, sheet.current_hp + healing)
                sheet.spent_hd += hd_to_spend
            sheet.used_warlock_slots = 0
            short_rest_resources = ['Action Surge', 'Second Wind', 'Punkty Ki', 'Dziki Kształt', 'Channel Divinity']
            if sheet.level >= 5:
                short_rest_resources.append('Inspiracja Barda')
            for res in short_rest_resources:
                if res in sheet.used_resources:
                    sheet.used_resources[res] = 0

        if sheet.current_hp > 0:
            sheet.death_successes = 0
            sheet.death_failures = 0

        sheet.save()
        return redirect('dnd_editor', id=sheet.id)

    stat_mods = DnDMechanicsEngine.get_all_modifiers(sheet)
    fmt = DnDMechanicsEngine.format_modifier
    prof_bonus = DnDMechanicsEngine.proficiency_bonus(sheet.level)

    saves = sheet.saves if sheet.saves else DnDMechanicsEngine.CLASS_SAVES.get(sheet.char_class, [])
    saves_data = [("str", "Siła"), ("dex", "Zręczność"), ("con", "Kondycja"), ("int", "Inteligencja"), ("wis", "Mądrość"), ("cha", "Charyzma")]
    saves_list = [{'id': s_id, 'name': s_name, 'is_checked': s_id in saves} for s_id, s_name in saves_data]

    skills_data = [
        ("Acrobatics", "Akrobatyka", "dex"), ("Animal Handling", "Opieka nad zw.", "wis"), ("Arcana", "Wiedza tajemna", "int"),
        ("Athletics", "Atletyka", "str"), ("Deception", "Oszustwo", "cha"), ("History", "Historia", "int"),
        ("Insight", "Wnikliwość", "wis"), ("Intimidation", "Zastraszanie", "cha"), ("Investigation", "Śledztwo", "int"),
        ("Medicine", "Medycyna", "wis"), ("Nature", "Natura", "int"), ("Perception", "Percepcja", "wis"),
        ("Performance", "Występy", "cha"), ("Persuasion", "Perswazja", "cha"), ("Religion", "Religia", "int"),
        ("Sleight of Hand", "Zwinne dłonie", "dex"), ("Stealth", "Ukrywanie się", "dex"), ("Survival", "Sztuka przetrwania", "wis")
    ]
    skills_list = [{'id': en, 'name': pl, 'stat': stat, 'stat_upper': stat.upper(), 'is_checked': en in sheet.skills} for en, pl, stat in skills_data]

    class_info = next((c for c in load_json_data('classes.json') if c['name'] == sheet.char_class), None)
    hit_die_val = class_info.get('hit_die', 8) if class_info else 8
    magic_stat = DnDMechanicsEngine.get_magic_stat(sheet.char_class)

    all_eq = [e for e in load_json_data('equipment.json') if 'name' in e]
    all_eq.sort(key=lambda x: len(x['name']), reverse=True)
    item_weights_dict = {item['name'].lower(): item.get('weight', 0) for item in all_eq}
    owned_weapons, owned_armors, owned_shields = [], [], []
    if sheet.equipment:
        for line in sheet.equipment.split('\n'):
            for item in all_eq:
                if item['name'].lower() in line.lower():
                    cat = item.get('equipment_category', {}).get('index')
                    if cat == 'weapon' and item not in owned_weapons:
                        owned_weapons.append(item)
                    elif cat == 'armor':
                        if item.get('armor_category') == 'Shield' and item not in owned_shields:
                            owned_shields.append(item)
                        elif item not in owned_armors:
                            owned_armors.append(item)
                    break

    max_slots = DnDMechanicsEngine.get_spell_slots_for_class(sheet.char_class, sheet.level)
    used_slots = sheet.used_spell_slots if len(sheet.used_spell_slots) == 9 else [0] * 9
    spell_slots = [{'level': i + 1, 'max': max_slots[i], 'used': used_slots[i]} for i in range(9) if max_slots[i] > 0]
    warlock_slots_max, warlock_slots_level = (
        DnDMechanicsEngine.WARLOCK_SLOTS.get(sheet.level, (0, 0)) if sheet.char_class == 'Warlock' else (0, 0)
    )

    resources = []
    def add_res(name, m_val):
        if m_val > 0:
            resources.append({'name': name, 'max': m_val, 'used': sheet.used_resources.get(name, 0)})

    lvl = sheet.level
    if sheet.char_class == 'Barbarian':
        add_res('Szał (Rage)', 2 if lvl < 3 else (3 if lvl < 6 else (4 if lvl < 12 else (5 if lvl < 17 else 6))))
    elif sheet.char_class == 'Fighter':
        add_res('Action Surge', 1 if 2 <= lvl < 17 else (2 if lvl >= 17 else 0))
        add_res('Second Wind', 1)
    elif sheet.char_class == 'Monk':
        add_res('Punkty Ki', lvl if lvl >= 2 else 0)
    elif sheet.char_class == 'Paladin':
        add_res('Lay on Hands', lvl * 5)
    elif sheet.char_class == 'Sorcerer':
        add_res('Punkty Czarostwa', lvl if lvl >= 2 else 0)
    elif sheet.char_class == 'Druid':
        add_res('Dziki Kształt', 2 if lvl >= 2 else 0)
    elif sheet.char_class == 'Bard':
        add_res('Inspiracja Barda', max(1, stat_mods['cha']))
    if sheet.char_class == 'Cleric' and lvl >= 2:
        add_res('Channel Divinity', 1 if lvl < 6 else (2 if lvl < 18 else 3))
    if sheet.char_class == 'Paladin' and lvl >= 3:
        add_res('Channel Divinity', 1)

    available_hd = max(0, sheet.level - sheet.spent_hd)
    all_feats = get_all_feats()
    feats_detailed = [{'name': f, 'desc': next((item['desc'] for item in all_feats if item['name'] == f), "Brak opisu.")} for f in sheet.feats]

    char = {
        'name': sheet.name, 'level': sheet.level, 'class': sheet.char_class, 'subclass': sheet.subclass,
        'race': sheet.race, 'background': sheet.background, 'alignment': sheet.alignment,
        'inspiration': sheet.inspiration, 'exp': sheet.exp,
        'next_exp': DnDMechanicsEngine.next_level_xp(sheet.level),
        'can_level_up': DnDMechanicsEngine.can_level_up(sheet.level, sheet.exp),
        'str': sheet.str_score, 'dex': sheet.dex_score, 'con': sheet.con_score,
        'int': sheet.int_score, 'wis': sheet.wis_score, 'cha': sheet.cha_score,
        'str_mod': fmt(stat_mods['str']), 'dex_mod': fmt(stat_mods['dex']),
        'con_mod': fmt(stat_mods['con']), 'int_mod': fmt(stat_mods['int']),
        'wis_mod': fmt(stat_mods['wis']), 'cha_mod': fmt(stat_mods['cha']),
        'proficiency': fmt(prof_bonus), 'prof_val': prof_bonus,
        'initiative': fmt(stat_mods['dex']),
        'passive_perception': 10 + stat_mods['wis'] + (prof_bonus if 'Perception' in sheet.skills else 0),
        'max_hp': sheet.max_hp, 'current_hp': sheet.current_hp, 'temp_hp': sheet.temp_hp,
        'spent_hd': sheet.spent_hd, 'hd_val': hit_die_val, 'hit_dice': f"{sheet.level}d{hit_die_val}",
        'available_hd': available_hd, 'available_hd_range': range(1, available_hd + 1),
        'death_successes': sheet.death_successes, 'death_failures': sheet.death_failures,
        'saves_list': saves_list, 'skills_list': skills_list, 'feats_list': feats_detailed,
        'equipment': sheet.equipment, 'invocations': sheet.invocations,
        'money': {'cp': sheet.cp, 'sp': sheet.sp, 'ep': sheet.ep, 'gp': sheet.gp, 'pp': sheet.pp},
        'proficiencies_lang': sheet.proficiencies_lang, 'features_traits': sheet.features_traits,
        'personality_traits': sheet.personality_traits, 'ideals': sheet.ideals,
        'bonds': sheet.bonds, 'flaws': sheet.flaws, 'attacks_notes': sheet.attacks_notes,
        'age': sheet.age, 'height': sheet.height, 'weight': sheet.weight,
        'eyes': sheet.eyes, 'skin': sheet.skin, 'hair': sheet.hair,
        'appearance': sheet.appearance, 'backstory': sheet.backstory,
        'allies': sheet.allies, 'faction_name': sheet.faction_name,
        'additional_features': sheet.additional_features, 'treasure': sheet.treasure,
        'equipped_armor': sheet.equipped_armor, 'equipped_shield': sheet.equipped_shield,
        'main_weapon': sheet.main_weapon, 'off_weapon': sheet.off_weapon,
        'spells_list': sheet.spells_list, 'spell_stat_name': magic_stat.upper(),
        'spell_attack': fmt(stat_mods[magic_stat] + prof_bonus),
        'spell_dc': 8 + prof_bonus + stat_mods[magic_stat],
        'spell_slots': spell_slots, 'warlock_slots_max': warlock_slots_max,
        'warlock_slots_level': warlock_slots_level, 'used_warlock_slots': sheet.used_warlock_slots,
        'resources': resources,
    }

    return render(request, 'editor.html', {
        'char': char, 'sheet_id': sheet.id,
        'weapons_json': json.dumps(owned_weapons), 'armors_json': json.dumps(owned_armors),
        'shields_json': json.dumps(owned_shields), 'item_weights_json': json.dumps(item_weights_dict)
    })


@login_required(login_url='/admin/')
def level_up_view(request, id):
    sheet = get_object_or_404(DnDCharacter, id=id, user=request.user)
    new_level = sheet.level + 1
    old_con_mod = DnDMechanicsEngine.ability_modifier(sheet.con_score)
    hd_val = next((c.get('hit_die', 8) for c in load_json_data('classes.json') if c['name'] == sheet.char_class), 8)
    avg_hp_increase = (hd_val // 2) + 1 + old_con_mod

    allowed_spells = 0
    if sheet.char_class in SPELLS_KNOWN:
        allowed_spells = SPELLS_KNOWN[sheet.char_class][new_level] if new_level < len(SPELLS_KNOWN[sheet.char_class]) else SPELLS_KNOWN[sheet.char_class][-1]
    elif sheet.char_class in ['Cleric', 'Druid']:
        allowed_spells = max(1, new_level + DnDMechanicsEngine.ability_modifier(sheet.wis_score))
    elif sheet.char_class == 'Paladin':
        allowed_spells = max(1, (new_level // 2) + DnDMechanicsEngine.ability_modifier(sheet.cha_score))
    elif sheet.char_class == 'Wizard':
        allowed_spells = max(1, new_level + DnDMechanicsEngine.ability_modifier(sheet.int_score))

    needs_subclass = (new_level == 2 and sheet.char_class in ['Druid', 'Wizard']) or (new_level == 3 and sheet.char_class in ['Barbarian', 'Bard', 'Fighter', 'Monk', 'Paladin', 'Ranger', 'Rogue'])
    is_asi_level = new_level in get_asi_levels(sheet.char_class)

    if request.method == "POST":
        hp_choice = request.POST.get('hp_choice')
        chosen_spells = request.POST.getlist('spells')
        chosen_subclass = request.POST.get('subclass')
        retroactive_hp = 0

        if is_asi_level:
            asi_choice = request.POST.get('asi_choice')
            if asi_choice == 'stats':
                stat_map = {'Siła': 'str_score', 'Zręczność': 'dex_score', 'Kondycja': 'con_score', 'Inteligencja': 'int_score', 'Mądrość': 'wis_score', 'Charyzma': 'cha_score'}
                for s_key in [request.POST.get('asi_stat1'), request.POST.get('asi_stat2')]:
                    if s_key in stat_map:
                        setattr(sheet, stat_map[s_key], getattr(sheet, stat_map[s_key]) + 1)
                new_con_mod = DnDMechanicsEngine.ability_modifier(sheet.con_score)
                if new_con_mod > old_con_mod:
                    retroactive_hp = (new_con_mod - old_con_mod) * sheet.level
            elif asi_choice == 'feat':
                chosen_feat = request.POST.get('chosen_feat')
                if chosen_feat and chosen_feat not in sheet.feats:
                    sheet.feats.append(chosen_feat)

        new_con_mod = DnDMechanicsEngine.ability_modifier(sheet.con_score)
        hp_increase = max(1, (random.randint(1, hd_val) + new_con_mod) if hp_choice == 'roll' else ((hd_val // 2) + 1 + new_con_mod))

        sheet.level = new_level
        sheet.max_hp += hp_increase + retroactive_hp
        sheet.current_hp += hp_increase + retroactive_hp
        sheet.death_successes = 0
        sheet.death_failures = 0
        if chosen_spells:
            sheet.spells_list = [s for s in load_json_data('spells.json') if s['name'] in chosen_spells]
        if needs_subclass and chosen_subclass:
            sheet.subclass = chosen_subclass

        sheet.save()
        return redirect('dnd_editor', id=sheet.id)

    known_spells = [s['name'] for s in sheet.spells_list]
    spells_by_level = {}
    if sheet.char_class in ['Bard', 'Cleric', 'Druid', 'Paladin', 'Ranger', 'Sorcerer', 'Warlock', 'Wizard']:
        max_spell_level = (new_level // 2) if sheet.char_class in ['Paladin', 'Ranger'] else math.ceil(new_level / 2)
        for spell in load_json_data('spells.json'):
            if sheet.char_class in [c['name'] for c in spell.get('classes', [])] and spell.get('level') <= max_spell_level:
                spell['is_known'] = spell['name'] in known_spells
                spells_by_level.setdefault(spell.get('level'), []).append(spell)

    return render(request, 'level_up.html', {
        'char_name': sheet.name, 'char_class': sheet.char_class, 'new_level': new_level,
        'hd_val': hd_val, 'con_mod': old_con_mod, 'avg_hp': avg_hp_increase,
        'spells_grouped': dict(sorted(spells_by_level.items())), 'allowed_spells': allowed_spells,
        'needs_subclass': needs_subclass, 'subclass_options': SRD_SUBCLASSES.get(sheet.char_class, []),
        'is_asi_level': is_asi_level, 'feats_list': get_all_feats()
    })


# --- KREATOR POSTACI D&D 5e ---
@login_required(login_url='/admin/')
def wizard_step1(request):
    if request.method == 'POST':
        request.session['w_name'] = request.POST.get('name', 'Nieznany')
        request.session['w_race'] = request.POST.get('race', '')
        request.session['w_bg'] = request.POST.get('background', '')
        request.session['w_alignment'] = request.POST.get('alignment', 'Neutralny')
        for field in ['age', 'height', 'weight', 'eyes', 'skin', 'hair', 'appearance', 'personality_traits', 'ideals', 'bonds', 'flaws', 'backstory', 'faction_name', 'allies', 'additional_features', 'treasure']:
            request.session[f'w_{field}'] = request.POST.get(field, '')
        return redirect('wizard_step2')

    races_data = load_json_data('races.json')
    backgrounds_data = load_json_data('backgrounds.json')
    races_dict = {r['name']: {'speed': r.get('speed', 30), 'size': r.get('size', 'Średni'), 'traits': [t['name'] for t in r.get('traits', [])]} for r in races_data}
    bg_dict = {b['name']: {'feature': b.get('feature', {}).get('name', ''), 'feature_desc': "\n".join(b.get('feature', {}).get('desc', [])), 'proficiencies': [p['name'] for p in b.get('starting_proficiencies', [])]} for b in backgrounds_data}
    return render(request, 'step1.html', {'races': races_data, 'backgrounds': backgrounds_data, 'races_json': json.dumps(races_dict), 'bg_json': json.dumps(bg_dict)})


@login_required(login_url='/admin/')
def wizard_step2(request):
    if request.method == 'POST':
        request.session['w_class'] = request.POST.get('char_class')
        request.session['w_subclass'] = request.POST.get('subclass', '')
        return redirect('wizard_step3')
    return render(request, 'step2.html', {'classes': load_json_data('classes.json'), 'subclasses_json': json.dumps(SRD_SUBCLASSES)})


@login_required(login_url='/admin/')
def wizard_step3(request):
    if request.method == 'POST' and 'roll_dice' in request.POST:
        request.session['w_rolled_stats'] = DnDMechanicsEngine.roll_ability_scores_4d6_drop_lowest()
        return redirect('wizard_step3')
    if request.method == 'POST' and 'submit_stats' in request.POST:
        for stat in ['str', 'dex', 'con', 'int', 'wis', 'cha']:
            request.session[f'w_{stat}'] = request.POST.get(stat, 10)
        return redirect('wizard_step4')

    race_name = request.session.get('w_race', '')
    race_info = next((r for r in load_json_data('races.json') if r['name'] == race_name), None)
    race_bonuses = {'str': 0, 'dex': 0, 'con': 0, 'int': 0, 'wis': 0, 'cha': 0}
    bonuses_desc = []
    if race_info and 'ability_bonuses' in race_info:
        stat_names_pl = {'str': 'Siły', 'dex': 'Zręczności', 'con': 'Kondycji', 'int': 'Inteligencji', 'wis': 'Mądrości', 'cha': 'Charyzmy'}
        for ab in race_info['ability_bonuses']:
            if isinstance(ab.get('ability_score'), dict):
                stat_index = ab['ability_score'].get('index', '').lower()[:3]
                bonus_val = ab.get('bonus', 0)
                if stat_index in race_bonuses and bonus_val > 0:
                    race_bonuses[stat_index] = bonus_val
                    bonuses_desc.append(f"+{bonus_val} do {stat_names_pl.get(stat_index, stat_index)}")
    return render(request, 'step3_stats.html', {'rolled_stats': request.session.get('w_rolled_stats', []), 'race_name': race_name, 'race_bonuses': json.dumps(race_bonuses), 'bonuses_desc': ", ".join(bonuses_desc)})


@login_required(login_url='/admin/')
def wizard_step4(request):
    char_class = request.session.get('w_class')
    bg = request.session.get('w_bg')
    class_info = next((c for c in load_json_data('classes.json') if c['name'] == char_class), None)
    bg_info = next((b for b in load_json_data('backgrounds.json') if b['name'] == bg), None)
    bg_eq = [f"{i['equipment']['name']} (Ilość: {i['quantity']})" for i in bg_info.get('starting_equipment', [])] if bg_info else []
    class_eq = [f"{i['equipment']['name']} (Ilość: {i['quantity']})" for i in class_info.get('starting_equipment', [])] if class_info else []
    class_options = [opt['desc'] for opt in class_info.get('starting_equipment_options', []) if 'desc' in opt] if class_info else []

    if request.method == 'POST':
        chosen_items = request.POST.getlist('chosen_eq')
        final_eq = []
        if bg_eq:
            final_eq.extend(["--- Z POCHODZENIA ---"] + bg_eq)
        if class_eq or chosen_items:
            final_eq.extend(["--- Z KLASY ---"] + class_eq + chosen_items)
        request.session['w_equipment'] = final_eq
        if char_class in ['Bard', 'Cleric', 'Druid', 'Sorcerer', 'Warlock', 'Wizard']:
            return redirect('wizard_step5')
        return redirect('wizard_finish')

    all_eq = load_json_data('equipment.json')
    weapons = [e for e in all_eq if e.get('equipment_category', {}).get('index') == 'weapon']
    armors = [e for e in all_eq if e.get('equipment_category', {}).get('index') == 'armor']
    gear = [e for e in all_eq if e.get('equipment_category', {}).get('index') == 'adventuring-gear']
    return render(request, 'step4_eq.html', {'char_class': char_class, 'bg': bg, 'bg_eq': bg_eq, 'class_eq': class_eq, 'class_options': class_options, 'weapons': weapons, 'armors': armors, 'gear': gear})


@login_required(login_url='/admin/')
def wizard_step5(request):
    char_class = request.session.get('w_class')
    wis_mod = DnDMechanicsEngine.ability_modifier(int(request.session.get('w_wis', 10)))
    cleric_druid_prep = max(1, wis_mod + 1)
    SPELLCASTERS_LIMITS = {'Bard': {'cantrips': 2, 'spells': 4}, 'Cleric': {'cantrips': 3, 'spells': cleric_druid_prep}, 'Druid': {'cantrips': 2, 'spells': cleric_druid_prep}, 'Sorcerer': {'cantrips': 4, 'spells': 2}, 'Warlock': {'cantrips': 2, 'spells': 2}, 'Wizard': {'cantrips': 3, 'spells': 6}}
    if char_class not in SPELLCASTERS_LIMITS:
        return redirect('wizard_finish')
    if request.method == 'POST':
        request.session['w_spells'] = request.POST.getlist('cantrips') + request.POST.getlist('spells')
        request.session['w_invocations'] = request.POST.getlist('invocations')
        return redirect('wizard_finish')
    cantrips, level1_spells = [], []
    for spell in load_json_data('spells.json'):
        if char_class in [c['name'] for c in spell.get('classes', [])]:
            if spell.get('level') == 0:
                cantrips.append(spell)
            elif spell.get('level') == 1:
                level1_spells.append(spell)
    invocations_list = [{"name": "Agonizing Blast", "desc": "Dodajesz modyfikator Charyzmy do obrażeń zadawanych przez Eldritch Blast."}, {"name": "Armor of Shadows", "desc": "Mage Armor do woli."}] if char_class == 'Warlock' else []
    return render(request, 'step5_spells.html', {'char_class': char_class, 'allowance': SPELLCASTERS_LIMITS[char_class], 'cantrips': cantrips, 'level1_spells': level1_spells, 'invocations_list': invocations_list})


@login_required(login_url='/admin/')
def wizard_finish(request):
    w_class = request.session.get('w_class', '')
    w_race = request.session.get('w_race', '')
    w_bg = request.session.get('w_bg', '')

    class_info = next((c for c in load_json_data('classes.json') if c['name'] == w_class), None)
    race_info = next((r for r in load_json_data('races.json') if r['name'] == w_race), None)
    bg_info = next((b for b in load_json_data('backgrounds.json') if b['name'] == w_bg), None)

    langs = [l['name'] for l in race_info.get('languages', [])] if race_info else ['Common']
    profs = [p['name'] for p in class_info.get('proficiencies', []) if not p['name'].startswith('Saving Throw:')] if class_info else []
    if bg_info:
        profs.extend([p['name'] for p in bg_info.get('starting_proficiencies', [])])
    prof_lang_text = f"Języki: {', '.join(langs)}\nBiegłości: {', '.join(profs)}"

    traits = [t['name'] for t in race_info.get('traits', [])] if race_info else []
    features_list = []
    if traits:
        features_list.append(f"Cechy rasowe ({w_race}): {', '.join(traits)}")
    if bg_info and bg_info.get('feature'):
        features_list.append(f"Cecha pochodzenia ({bg_info['feature'].get('name', '')})")

    hd_val = class_info.get('hit_die', 8) if class_info else 8
    con_val = int(request.session.get('w_con', 10))
    start_hp = hd_val + DnDMechanicsEngine.ability_modifier(con_val)
    chosen_spell_names = request.session.get('w_spells', [])

    new_sheet = DnDCharacter.objects.create(
        user=request.user,
        name=request.session.get('w_name', 'Nieznany'),
        char_class=w_class,
        subclass=request.session.get('w_subclass', ''),
        race=w_race,
        background=w_bg,
        alignment=request.session.get('w_alignment', 'Neutralny'),
        str_score=int(request.session.get('w_str', 10)),
        dex_score=int(request.session.get('w_dex', 10)),
        con_score=con_val,
        int_score=int(request.session.get('w_int', 10)),
        wis_score=int(request.session.get('w_wis', 10)),
        cha_score=int(request.session.get('w_cha', 10)),
        max_hp=start_hp,
        current_hp=start_hp,
        saves=DnDMechanicsEngine.CLASS_SAVES.get(w_class, []),
        equipment="\n".join(request.session.get('w_equipment', [])),
        proficiencies_lang=prof_lang_text,
        features_traits="\n\n".join(features_list),
        personality_traits=request.session.get('w_personality_traits', ''),
        ideals=request.session.get('w_ideals', ''),
        bonds=request.session.get('w_bonds', ''),
        flaws=request.session.get('w_flaws', ''),
        age=request.session.get('w_age', ''),
        height=request.session.get('w_height', ''),
        weight=request.session.get('w_weight', ''),
        eyes=request.session.get('w_eyes', ''),
        skin=request.session.get('w_skin', ''),
        hair=request.session.get('w_hair', ''),
        appearance=request.session.get('w_appearance', ''),
        backstory=request.session.get('w_backstory', ''),
        faction_name=request.session.get('w_faction_name', ''),
        allies=request.session.get('w_allies', ''),
        additional_features=request.session.get('w_additional_features', ''),
        treasure=request.session.get('w_treasure', ''),
        spells_list=[s for s in load_json_data('spells.json') if s['name'] in chosen_spell_names],
        invocations="\n".join(request.session.get('w_invocations', [])),
        used_spell_slots=[0] * 9
    )

    for key in list(request.session.keys()):
        if key.startswith('w_'):
            del request.session[key]
    return redirect('dnd_editor', id=new_sheet.id)


# --- EKSPORT PDF D&D 5e ---
@login_required(login_url='/admin/')
def export_pdf_view(request, id):
    sheet = get_object_or_404(DnDCharacter, id=id, user=request.user)
    try:
        buffer = build_dnd_pdf_buffer(
            sheet=sheet,
            username=request.user.username,
            all_classes=load_json_data('classes.json'),
            all_races=load_json_data('races.json'),
            all_equipment=[e for e in load_json_data('equipment.json') if 'name' in e],
        )
    except FileNotFoundError as exc:
        return HttpResponse(str(exc), status=404)

    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{sheet.name.replace(" ", "_")}_Karta.pdf"'
    return response
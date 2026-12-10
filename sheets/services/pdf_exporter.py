import io
import os
from django.conf import settings
from pypdf import PdfWriter
from pypdf.generic import NameObject, TextStringObject, NumberObject
from .mechanics import DnDMechanicsEngine


def build_dnd_pdf_buffer(sheet, username: str, all_classes: list, all_races: list, all_equipment: list) -> io.BytesIO:
    pdf_path = os.path.join(settings.BASE_DIR, 'static', '5E_CharacterSheet_Fillable.pdf')
    if not os.path.exists(pdf_path):
        raise FileNotFoundError("Brak pliku szablonu '5E_CharacterSheet_Fillable.pdf' w folderze static.")

    mods = DnDMechanicsEngine.get_all_modifiers(sheet)
    fmt = DnDMechanicsEngine.format_modifier
    prof_bonus = DnDMechanicsEngine.proficiency_bonus(sheet.level)
    saves = sheet.saves if sheet.saves else DnDMechanicsEngine.CLASS_SAVES.get(sheet.char_class, [])

    class_info = next((c for c in all_classes if c.get('name') == sheet.char_class), None)
    race_info = next((r for r in all_races if r.get('name') == sheet.race), None)

    hd_val = class_info.get('hit_die', 8) if class_info else 8
    available_hd = max(0, sheet.level - sheet.spent_hd)
    speed_val = race_info.get('speed', 30) if race_info else 30
    ac_total = DnDMechanicsEngine.calculate_ac(sheet, all_equipment)

    features_parts = []
    if sheet.features_traits:
        features_parts.append(sheet.features_traits)
    if sheet.feats:
        features_parts.append("Atuty (Feats):\n" + "\n".join(f"- {f}" for f in sheet.feats))
    if sheet.invocations:
        features_parts.append(f"Inwokacje:\n{sheet.invocations}")

    fields_page1 = {
        'CharacterName': sheet.name,
        'ClassLevel': f"{sheet.char_class} {sheet.subclass} {sheet.level}".strip(),
        'Background': sheet.background,
        'PlayerName': username,
        'Race ': sheet.race,
        'Alignment': sheet.alignment,
        'XP': str(sheet.exp),
        'Inspiration': 'X' if sheet.inspiration else '',
        'STR': str(sheet.str_score), 'STRmod': fmt(mods['str']),
        'DEX': str(sheet.dex_score), 'DEXmod ': fmt(mods['dex']),
        'CON': str(sheet.con_score), 'CONmod': fmt(mods['con']),
        'INT': str(sheet.int_score), 'INTmod': fmt(mods['int']),
        'WIS': str(sheet.wis_score), 'WISmod': fmt(mods['wis']),
        'CHA': str(sheet.cha_score), 'CHamod': fmt(mods['cha']),
        'ProfBonus': fmt(prof_bonus),
        'AC': str(ac_total),
        'Initiative': fmt(mods['dex']),
        'Speed': f"{speed_val} ft.",
        'HPMax': str(sheet.max_hp),
        'HPCurrent': str(sheet.current_hp),
        'HPTemp': str(sheet.temp_hp) if sheet.temp_hp > 0 else '',
        'HDTotal': f"{sheet.level}d{hd_val}",
        'HD': f"{available_hd}d{hd_val}",
        'Passive': str(10 + mods['wis'] + (prof_bonus if 'Perception' in sheet.skills else 0)),
        'CP': str(sheet.cp), 'SP': str(sheet.sp), 'EP': str(sheet.ep), 'GP': str(sheet.gp), 'PP': str(sheet.pp),
        'Equipment': sheet.equipment,
        'ProficienciesLang': sheet.proficiencies_lang,
        'Features and Traits': "\n\n".join(features_parts),
        'PersonalityTraits ': sheet.personality_traits,
        'Ideals': sheet.ideals,
        'Bonds': sheet.bonds,
        'Flaws': sheet.flaws,
        'AttacksSpellcasting': sheet.attacks_notes,
    }

    saves_map = {
        'str': ('ST Strength', 'Check Box 11'), 'dex': ('ST Dexterity', 'Check Box 18'),
        'con': ('ST Constitution', 'Check Box 19'), 'int': ('ST Intelligence', 'Check Box 20'),
        'wis': ('ST Wisdom', 'Check Box 21'), 'cha': ('ST Charisma', 'Check Box 22')
    }
    for s_key, (pdf_field, cb_field) in saves_map.items():
        is_prof = s_key in saves
        fields_page1[pdf_field] = fmt(mods[s_key] + (prof_bonus if is_prof else 0))
        fields_page1[cb_field] = '/Yes' if is_prof else '/Off'

    skills_pdf_map = [
        ("Acrobatics", "Acrobatics", "dex", "Check Box 23"), ("Animal Handling", "Animal", "wis", "Check Box 24"),
        ("Arcana", "Arcana", "int", "Check Box 25"), ("Athletics", "Athletics", "str", "Check Box 26"),
        ("Deception", "Deception ", "cha", "Check Box 27"), ("History", "History ", "int", "Check Box 28"),
        ("Insight", "Insight", "wis", "Check Box 29"), ("Intimidation", "Intimidation", "cha", "Check Box 30"),
        ("Investigation", "Investigation ", "int", "Check Box 31"), ("Medicine", "Medicine", "wis", "Check Box 32"),
        ("Nature", "Nature", "int", "Check Box 33"), ("Perception", "Perception ", "wis", "Check Box 34"),
        ("Performance", "Performance", "cha", "Check Box 35"), ("Persuasion", "Persuasion", "cha", "Check Box 36"),
        ("Religion", "Religion", "int", "Check Box 37"), ("Sleight of Hand", "SleightofHand", "dex", "Check Box 38"),
        ("Stealth", "Stealth ", "dex", "Check Box 39"), ("Survival", "Survival", "wis", "Check Box 40"),
    ]
    for skill_id, pdf_field, stat_key, cb_field in skills_pdf_map:
        is_prof = skill_id in sheet.skills
        fields_page1[pdf_field] = fmt(mods[stat_key] + (prof_bonus if is_prof else 0))
        fields_page1[cb_field] = '/Yes' if is_prof else '/Off'

    for idx, box_name in enumerate(['Check Box 12', 'Check Box 13', 'Check Box 14'], start=1):
        fields_page1[box_name] = '/Yes' if sheet.death_successes >= idx else '/Off'
    for idx, box_name in enumerate(['Check Box 15', 'Check Box 16', 'Check Box 17'], start=1):
        fields_page1[box_name] = '/Yes' if sheet.death_failures >= idx else '/Off'

    attacks_rows = []
    def get_weapon_row(w_name, is_offhand=False):
        if not w_name or w_name == 'none':
            return None
        w = next((x for x in all_equipment if x.get('name') == w_name), None)
        if not w or 'damage' not in w:
            return None
        is_ranged = w.get('weapon_range') == 'Ranged'
        is_finesse = any(p.get('name') == 'Finesse' for p in w.get('properties', []))
        use_mod = max(mods['str'], mods['dex']) if is_finesse else (mods['dex'] if is_ranged else mods['str'])
        atk_bonus = use_mod + prof_bonus
        dmg_bonus = 0 if (is_offhand and use_mod > 0) else use_mod
        return (
            w['name'],
            fmt(atk_bonus),
            f"{w['damage'].get('damage_dice', '1d4')} {fmt(dmg_bonus)} {w['damage'].get('damage_type', {}).get('name', '')}".strip()
        )

    for w_n, off in [(sheet.main_weapon, False), (sheet.off_weapon, True)]:
        r = get_weapon_row(w_n, off)
        if r:
            attacks_rows.append(r)

    if len(attacks_rows) >= 1:
        fields_page1['Wpn Name'], fields_page1['Wpn1 AtkBonus'], fields_page1['Wpn1 Damage'] = attacks_rows[0]
    if len(attacks_rows) >= 2:
        fields_page1['Wpn Name 2'], fields_page1['Wpn2 AtkBonus '], fields_page1['Wpn2 Damage '] = attacks_rows[1]

    fields_page2 = {
        'CharacterName 2': sheet.name,
        'Age': sheet.age, 'Height': sheet.height, 'Weight': sheet.weight,
        'Eyes': sheet.eyes, 'Skin': sheet.skin, 'Hair': sheet.hair,
        'Allies': sheet.allies, 'FactionName': sheet.faction_name,
        'Backstory': sheet.backstory, 'Feat+Traits': sheet.additional_features,
        'Treasure': sheet.treasure,
    }

    fields_page3 = {}
    if sheet.spells_list or sheet.char_class in ['Bard', 'Cleric', 'Druid', 'Paladin', 'Ranger', 'Sorcerer', 'Warlock', 'Wizard']:
        magic_stat = DnDMechanicsEngine.get_magic_stat(sheet.char_class)
        fields_page3['Spellcasting Class 2'] = sheet.char_class
        fields_page3['SpellcastingAbility 2'] = magic_stat.upper()
        fields_page3['SpellSaveDC  2'] = str(8 + prof_bonus + mods[magic_stat])
        fields_page3['SpellAtkBonus 2'] = fmt(mods[magic_stat] + prof_bonus)

        spell_field_names = {
            0: ['Spells 1014', 'Spells 1016', 'Spells 1017', 'Spells 1018', 'Spells 1019', 'Spells 1020', 'Spells 1021', 'Spells 1022'],
            1: ['Spells 1015', 'Spells 1023', 'Spells 1024', 'Spells 1025', 'Spells 1026', 'Spells 1027', 'Spells 1028', 'Spells 1029', 'Spells 1030', 'Spells 1031', 'Spells 1032', 'Spells 1033'],
            2: ['Spells 1046', 'Spells 1034', 'Spells 1035', 'Spells 1036', 'Spells 1037', 'Spells 1038', 'Spells 1039', 'Spells 1040', 'Spells 1041', 'Spells 1042', 'Spells 1043', 'Spells 1044', 'Spells 1045'],
            3: ['Spells 1048', 'Spells 1047', 'Spells 1049', 'Spells 1050', 'Spells 1051', 'Spells 1052', 'Spells 1053', 'Spells 1054', 'Spells 1055', 'Spells 1056', 'Spells 1057', 'Spells 1058', 'Spells 1059'],
        }
        spells_by_lvl = {i: [] for i in range(10)}
        for sp in sheet.spells_list:
            spells_by_lvl.setdefault(sp.get('level', 0), []).append(sp.get('name', ''))
        for lvl, sp_names in spells_by_lvl.items():
            for idx, sp_name in enumerate(sp_names[:len(spell_field_names.get(lvl, []))]):
                fields_page3[spell_field_names[lvl][idx]] = sp_name

    writer = PdfWriter(clone_from=pdf_path)
    writer.set_need_appearances_writer(True)

    for page in writer.pages:
        if "/Annots" in page:
            for annot_ref in page["/Annots"]:
                annot = annot_ref.get_object()
                if annot.get("/T") == "CHARACTER IMAGE" and sheet.appearance:
                    annot[NameObject("/FT")] = NameObject("/Tx")
                    annot[NameObject("/Ff")] = NumberObject(4096)
                    annot[NameObject("/V")] = TextStringObject(sheet.appearance)
                    annot[NameObject("/DA")] = TextStringObject("/Helv 9 Tf 0 g")
                    if "/MK" in annot:
                        del annot["/MK"]
                if "/AP" in annot and annot.get("/FT") == "/Tx":
                    del annot["/AP"]

    writer.update_page_form_field_values(writer.pages[0], fields_page1, auto_regenerate=False)
    if len(writer.pages) > 1:
        writer.update_page_form_field_values(writer.pages[1], fields_page2, auto_regenerate=False)
    if len(writer.pages) > 2 and fields_page3:
        writer.update_page_form_field_values(writer.pages[2], fields_page3, auto_regenerate=False)

    buffer = io.BytesIO()
    writer.write(buffer)
    buffer.seek(0)
    return buffer


def build_vampire_pdf_buffer(sheet, skills_phys: list, skills_soc: list, skills_men: list) -> io.BytesIO:
    pdf_path = os.path.join(settings.BASE_DIR, 'static', 'Wampir_Maskarada_karta.pdf')
    if not os.path.exists(pdf_path):
        raise FileNotFoundError("Brak pliku 'Wampir_Maskarada_karta.pdf' w folderze static.")

    writer = PdfWriter(clone_from=pdf_path)
    writer.set_need_appearances_writer(True)

    fields_p1 = {
        'Imię': sheet.name, 'Koncepcja': sheet.concept, 'Drapieżnik': sheet.predator,
        'Kronika': sheet.chronicle, 'Ambicje': sheet.ambitions, 'Klan': sheet.clan,
        'Stwórca': sheet.sire, 'Pragnienia': sheet.desires, 'Pokolenie': sheet.generation,
        'Rezonans': sheet.resonance,
    }
    for sk in (skills_phys + skills_soc):
        fields_p1[sk] = sheet.specializations.get(sk, '')

    power_field_groups = [
        ['Moc', 'Moc1', 'Moc2', 'Moc3', 'Moc4'],
        ['Moc10', 'Moc11', 'Moc12', 'Moc13', 'Moc14'],
        ['Moc20', 'Moc21', 'Moc22', 'Moc23', 'Moc24'],
        ['Moc5', 'Moc6', 'Moc7', 'Moc8', 'Moc9'],
        ['Moc15', 'Moc16', 'Moc17', 'Moc18', 'Moc19'],
        ['Moc25', 'Moc26', 'Moc27', 'Moc28', 'Moc29'],
    ]
    for idx in range(6):
        d = sheet.disciplines[idx] if idx < len(sheet.disciplines) else {}
        fields_p1[f'Dyscyplina {idx + 1}'] = d.get('name', '')
        pows = d.get('powers', [])
        for p_idx, pdf_power_name in enumerate(power_field_groups[idx]):
            fields_p1[pdf_power_name] = pows[p_idx] if p_idx < len(pows) else ''

    fields_p2 = {
        'Założenia Kroniki': sheet.chronicle_tenets, 'Probierze i przekonania': sheet.touchstones,
        'Klątwa klanowa': sheet.clan_bane, 'Napływa krwi': sheet.blood_surge,
        'Wartość leczenia': sheet.mend_amount, 'Bonus mocy': sheet.power_bonus,
        'Przerzut pobudzenia': sheet.rouse_reroll, 'Kara dotycząca żerowania': sheet.feeding_penalty,
        'Siła klątwy': sheet.bane_severity, 'Suma doświadczenia': sheet.total_exp,
        'Wydane doświadczenie': sheet.spent_exp, 'Prawdziwy wiek': sheet.true_age,
        'Pozorny wiek': sheet.apparent_age, 'Data urodzenia': sheet.birth_date,
        'Data śmierci': sheet.death_date, 'Wygląd': sheet.appearance,
        'Wyróżniające cechy': sheet.distinguishing_features, 'Historia': sheet.history,
        'Notatki': sheet.notes,
    }
    for idx in range(11):
        mf = sheet.merits_flaws_list[idx] if idx < len(sheet.merits_flaws_list) else {}
        fields_p2[f'Atuty i wady {idx + 1}'] = mf.get('name', '')

    btn_states = {}
    attr_btn_map = [
        (sheet.strength, ['Siła.0.0', 'Siła.0.1', 'Siła.0.2', 'Siła.0.3', 'Siła.0.4']),
        (sheet.dexterity, ['Siła.1.1.0', 'Siła.1.1.1', 'Siła.1.2', 'Siła.1.3', 'Siła.1.4']),
        (sheet.stamina, ['Siła.2.0', 'Siła.2.1', 'Siła.2.2', 'Siła.2.3', 'Siła.2.4.0']),
        (sheet.charisma, ['Siła.2.4.1.0.0', 'Siła.2.4.1.0.1', 'Siła.2.4.1.0.2', 'Siła.2.4.1.0.3', 'Siła.2.4.1.0.4']),
        (sheet.manipulation, ['Siła.2.4.1.1.0', 'Siła.2.4.1.1.1', 'Siła.2.4.1.1.2', 'Siła.2.4.1.1.3', 'Siła.2.4.1.1.4']),
        (sheet.composure, ['Siła.2.4.1.2.0', 'Siła.2.4.1.2.1', 'Siła.2.4.1.2.2', 'Siła.2.4.1.2.3', 'Siła.2.4.1.2.4.0.0']),
        (sheet.intelligence, ['Siła.2.4.1.2.4.0.1.0.0', 'Siła.2.4.1.2.4.0.1.0.1', 'Siła.2.4.1.2.4.0.1.0.2', 'Siła.2.4.1.2.4.0.1.0.3', 'Siła.2.4.1.2.4.0.1.0.4']),
        (sheet.wits, ['Siła.2.4.1.2.4.0.1.1.0', 'Siła.2.4.1.2.4.0.1.1.1', 'Siła.2.4.1.2.4.0.1.1.2', 'Siła.2.4.1.2.4.0.1.1.3', 'Siła.2.4.1.2.4.0.1.1.4']),
        (sheet.resolve, ['Siła.2.4.1.2.4.0.1.2.0', 'Siła.2.4.1.2.4.0.1.2.1', 'Siła.2.4.1.2.4.0.1.2.2', 'Siła.2.4.1.2.4.0.1.2.3', 'Siła.2.4.1.2.4.0.1.2.4']),
    ]
    for val, names in attr_btn_map:
        for i, n in enumerate(names, start=1):
            btn_states[n] = '/Tak' if val >= i else '/Off'

    for col_idx, sk_list in enumerate([skills_phys, skills_soc, skills_men]):
        for row_idx, sk_name in enumerate(sk_list):
            val = sheet.skills.get(sk_name, 0)
            for dot_idx in range(5):
                btn_states[f'Umiejętności 1.{row_idx}.{col_idx}.{dot_idx}'] = '/Tak' if val >= (dot_idx + 1) else '/Off'

    disc_btn_groups = [
        ['Check Box9.0.0', 'Check Box9.0.1', 'Check Box9.0.2', 'Check Box9.0.3', 'Check Box9.0.4'],
        ['Check Box9.0.14', 'Check Box9.0.13', 'Check Box9.0.12', 'Check Box9.0.11', 'Check Box9.0.10'],
        ['Check Box9.0.9', 'Check Box9.0.8', 'Check Box9.0.7', 'Check Box9.0.6', 'Check Box9.0.5'],
        ['Check Box9.1.0', 'Check Box9.1.1', 'Check Box9.1.2', 'Check Box9.1.3', 'Check Box9.1.4'],
        ['Check Box9.1.14', 'Check Box9.1.13', 'Check Box9.1.12', 'Check Box9.1.11', 'Check Box9.1.10'],
        ['Check Box9.1.5', 'Check Box9.1.6', 'Check Box9.1.7', 'Check Box9.1.8', 'Check Box9.1.9'],
    ]
    for idx in range(6):
        lvl = sheet.disciplines[idx].get('level', 0) if idx < len(sheet.disciplines) else 0
        for d_i, b_name in enumerate(disc_btn_groups[idx], start=1):
            btn_states[b_name] = '/Tak' if lvl >= d_i else '/Off'

    for i in range(10):
        btn_states[f'Zdrowie.{i}'] = '/Tak' if sheet.health_boxes.get(f'dot_Zdrowie_box_{i + 1}', 0) > 0 else '/Off'
        btn_states[f'Siła Woli 1.{i}'] = '/Tak' if sheet.willpower_boxes.get(f'dot_SilaWoli_box_{i + 1}', 0) > 0 else '/Off'
        btn_states[f'Człowieczeństwo.{i}'] = '/Tak' if sheet.humanity >= (i + 1) else '/Off'

    for i in range(5):
        btn_states[f'Głód 1.{i}'] = '/Tak' if sheet.hunger >= (i + 1) else '/Off'

    for r_idx in range(11):
        lvl = sheet.merits_flaws_list[r_idx].get('level', 0) if r_idx < len(sheet.merits_flaws_list) else 0
        for d_i in range(5):
            btn_states[f'Atuty i wady kropki.{r_idx}.{d_i}'] = '/Tak' if lvl >= (d_i + 1) else '/Off'

    bp_btns = ['Moc krwi 1.0', 'Moc krwi 1.1', 'Moc krwi 1.2', 'Moc krwi 1.3', 'Moc krwi 1.4.0', 'Moc krwi 1.4.1', 'Moc krwi 1.4.2', 'Moc krwi 1.4.3', 'Moc krwi 1.4.4', 'Moc krwi 1.4.5']
    for i, b_name in enumerate(bp_btns, start=1):
        btn_states[b_name] = '/Tak' if sheet.blood_potency >= i else '/Off'

    def get_full_annot_name(annot):
        parts = []
        curr = annot
        while curr:
            if "/T" in curr:
                parts.insert(0, str(curr["/T"]))
            parent = curr.get("/Parent")
            curr = parent.get_object() if parent else None
        return ".".join(parts)

    mental_spec_annots = []
    for page_idx, page in enumerate(writer.pages):
        if "/Annots" not in page:
            continue
        for annot_ref in page["/Annots"]:
            annot = annot_ref.get_object()
            full_name = get_full_annot_name(annot)

            if full_name in btn_states:
                state = NameObject(btn_states[full_name])
                annot[NameObject("/V")] = state
                annot[NameObject("/AS")] = state

            if page_idx == 0 and full_name == "Rzemiosło":
                rect = [float(x) for x in annot.get("/Rect", [0, 0, 0, 0])]
                if rect[0] > 400:
                    mental_spec_annots.append((rect[1], annot))

            ft = annot.get("/FT")
            if not ft and "/Parent" in annot:
                ft = annot["/Parent"].get_object().get("/FT")
            if "/AP" in annot and ft in ("/Tx", "/Ch"):
                del annot["/AP"]

    mental_spec_annots.sort(key=lambda item: item[0], reverse=True)
    for idx, (_, annot) in enumerate(mental_spec_annots):
        if idx < len(skills_men):
            annot[NameObject("/V")] = TextStringObject(sheet.specializations.get(skills_men[idx], ''))

    writer.update_page_form_field_values(writer.pages[0], fields_p1, auto_regenerate=False)
    if len(writer.pages) > 1:
        writer.update_page_form_field_values(writer.pages[1], fields_p2, auto_regenerate=False)

    buffer = io.BytesIO()
    writer.write(buffer)
    buffer.seek(0)
    return buffer
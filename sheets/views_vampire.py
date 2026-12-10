import os
import io
from django.conf import settings
from django.http import HttpResponse
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from pypdf import PdfReader, PdfWriter
from pypdf.generic import NameObject, TextStringObject
from .models import VampireCharacter, VampireCompendiumEntry

V_SKILLS_PHYS = [
    "Broń biała", "Kradzież", "Krycie się", "Prowadzenie pojazdów", "Rzemiosło",
    "Strzelanie", "Sztuka przetrwania", "Walka wręcz", "Wysportowanie"
]
V_SKILLS_SOC = [
    "Cwaniactwo", "Etykieta", "Intuicja", "Perswazja", "Przebiegłość",
    "Rozumienie zwierząt", "Występy publiczne", "Zastraszanie", "Zdolności przywódcze"
]
V_SKILLS_MEN = [
    "Finanse", "Medycyna", "Nauka", "Okultyzm", "Polityka",
    "Spostrzegawczość", "Śledztwo", "Technika", "Wykształcenie"
]


def vampire_hub_view(request):
    return render(request, 'vampire_hub.html')


@login_required(login_url='/admin/')
def create_vampire_sheet_view(request):
    sheet = VampireCharacter.objects.create(user=request.user, name="Nieznany Wampir")
    return redirect('vampire_editor', id=sheet.id)


@login_required(login_url='/admin/')
def delete_vampire_sheet_view(request, id):
    sheet = get_object_or_404(VampireCharacter, id=id, user=request.user)
    if request.method == "POST" and request.POST.get('confirm_name') == sheet.name:
        sheet.delete()
    return redirect('dashboard')


@login_required(login_url='/admin/')
def vampire_editor_view(request, id):
    sheet = get_object_or_404(VampireCharacter, id=id, user=request.user)

    if request.method == "POST":
        # Nagłówek (Strona 1)
        sheet.name = request.POST.get("text_Imię", "").strip() or "Nieznany Wampir"
        sheet.concept = request.POST.get("text_Koncepcja", "")
        sheet.predator = request.POST.get("text_Drapieżnik", "")
        sheet.chronicle = request.POST.get("text_Kronika", "")
        sheet.ambitions = request.POST.get("text_Ambicje", "")
        sheet.clan = request.POST.get("text_Klan", "")
        sheet.sire = request.POST.get("text_Stwórca", "")
        sheet.desires = request.POST.get("text_Pragnienia", "")
        sheet.generation = request.POST.get("text_Pokolenie", "")
        sheet.resonance = request.POST.get("text_Rezonans", "")

        # Atrybuty (1-5)
        sheet.strength = int(request.POST.get("dot_Siła") or 1)
        sheet.dexterity = int(request.POST.get("dot_Zręczność") or 1)
        sheet.stamina = int(request.POST.get("dot_Kondycja") or 1)
        sheet.charisma = int(request.POST.get("dot_Charyzma") or 1)
        sheet.manipulation = int(request.POST.get("dot_Manipulacja") or 1)
        sheet.composure = int(request.POST.get("dot_Opanowanie") or 1)
        sheet.intelligence = int(request.POST.get("dot_Inteligencja") or 1)
        sheet.wits = int(request.POST.get("dot_Spryt") or 1)
        sheet.resolve = int(request.POST.get("dot_Determinacja") or 1)

        # Stan, Głód, Człowieczeństwo
        sheet.hunger = int(request.POST.get("dot_Glod") or 0)
        sheet.humanity = int(request.POST.get("dot_Czlowieczenstwo") or 7)
        sheet.health_mod = int(request.POST.get("dot_zdrowie_mod") or 0)
        sheet.willpower_mod = int(request.POST.get("dot_silaWoli_mod") or 0)

        h_boxes, w_boxes = {}, {}
        for key, val in request.POST.items():
            if key.startswith("dot_Zdrowie_box_"):
                h_boxes[key] = int(val or 0)
            elif key.startswith("dot_SilaWoli_box_"):
                w_boxes[key] = int(val or 0)
        sheet.health_boxes = h_boxes
        sheet.willpower_boxes = w_boxes

        # Umiejętności i specjalizacje
        skills_dict, specs_dict = {}, {}
        for sk in (V_SKILLS_PHYS + V_SKILLS_SOC + V_SKILLS_MEN):
            skills_dict[sk] = int(request.POST.get(f"dot_{sk}") or 0)
            specs_dict[sk] = request.POST.get(f"text_{sk}_spec", "")
        sheet.skills = skills_dict
        sheet.specializations = specs_dict

        # 6 Dyscyplin po 5 Mocy
        discs = []
        for i in range(6):
            d_name = request.POST.get(f"text_dysc_{i}", "").strip()
            d_val = int(request.POST.get(f"dot_dysc_{i}") or 0)
            powers = [request.POST.get(f"text_dysc_{i}_pow_{p}", "").strip() for p in range(5)]
            discs.append({"name": d_name, "level": d_val, "powers": powers})
        sheet.disciplines = discs

        # Strona 2 PDF: Kronika, Probierze, Klątwa, 11 wierszy Atutów/Wad
        sheet.chronicle_tenets = request.POST.get("text_ZalozeniaKroniki", "")
        sheet.touchstones = request.POST.get("text_Probierze", "")
        sheet.clan_bane = request.POST.get("text_KlatwaKlanowa", "")

        mf_list = []
        for i in range(11):
            mf_name = request.POST.get(f"text_mf_{i}", "").strip()
            mf_val = int(request.POST.get(f"dot_mf_{i}") or 0)
            mf_list.append({"name": mf_name, "level": mf_val})
        sheet.merits_flaws_list = mf_list

        # Tabela Mocy Krwi
        sheet.blood_potency = int(request.POST.get("dot_MocKrwi") or 0)
        sheet.blood_surge = request.POST.get("text_NaplywKrwi", "")
        sheet.mend_amount = request.POST.get("text_WartoscLeczenia", "")
        sheet.power_bonus = request.POST.get("text_BonusMocy", "")
        sheet.rouse_reroll = request.POST.get("text_PrzerzutPobudzenia", "")
        sheet.feeding_penalty = request.POST.get("text_KaraZerowania", "")
        sheet.bane_severity = request.POST.get("text_SilaKlatwy", "")

        # Doświadczenie, Biografia i Notatki
        sheet.total_exp = request.POST.get("text_SumaDosw", "")
        sheet.spent_exp = request.POST.get("text_WydaneDosw", "")
        sheet.true_age = request.POST.get("text_PrawdziwyWiek", "")
        sheet.apparent_age = request.POST.get("text_PozornyWiek", "")
        sheet.birth_date = request.POST.get("text_DataUrodzenia", "")
        sheet.death_date = request.POST.get("text_DataSmierci", "")
        sheet.appearance = request.POST.get("text_Wyglad", "")
        sheet.distinguishing_features = request.POST.get("text_WyrozniajaceCechy", "")
        sheet.history = request.POST.get("text_Historia", "")
        sheet.notes = request.POST.get("text_Notatki", "")

        sheet.save()
        return redirect('vampire_editor', id=sheet.id)

    attr_phys = [
        {'name': 'Siła', 'val': sheet.strength},
        {'name': 'Zręczność', 'val': sheet.dexterity},
        {'name': 'Kondycja', 'val': sheet.stamina},
    ]
    attr_soc = [
        {'name': 'Charyzma', 'val': sheet.charisma},
        {'name': 'Manipulacja', 'val': sheet.manipulation},
        {'name': 'Opanowanie', 'val': sheet.composure},
    ]
    attr_men = [
        {'name': 'Inteligencja', 'val': sheet.intelligence},
        {'name': 'Spryt', 'val': sheet.wits},
        {'name': 'Determinacja', 'val': sheet.resolve},
    ]

    skills_phys = [{'name': s, 'val': sheet.skills.get(s, 0), 'spec': sheet.specializations.get(s, '')} for s in V_SKILLS_PHYS]
    skills_soc = [{'name': s, 'val': sheet.skills.get(s, 0), 'spec': sheet.specializations.get(s, '')} for s in V_SKILLS_SOC]
    skills_men = [{'name': s, 'val': sheet.skills.get(s, 0), 'spec': sheet.specializations.get(s, '')} for s in V_SKILLS_MEN]

    discs = []
    for d in sheet.disciplines:
        pows = list(d.get('powers', []))
        while len(pows) < 5:
            pows.append("")
        discs.append({"name": d.get('name', ''), "level": d.get('level', 0), "powers": pows[:5]})
    while len(discs) < 6:
        discs.append({"name": "", "level": 0, "powers": ["", "", "", "", ""]})

    mf_rows = list(sheet.merits_flaws_list)
    while len(mf_rows) < 11:
        mf_rows.append({"name": "", "level": 0})

    all_boxes = {**sheet.health_boxes, **sheet.willpower_boxes}

    compendium = {
        'clans': VampireCompendiumEntry.objects.filter(category='clan'),
        'predators': VampireCompendiumEntry.objects.filter(category='predator'),
        'disciplines': VampireCompendiumEntry.objects.filter(category='discipline'),
        'powers': VampireCompendiumEntry.objects.filter(category='power'),
        'traits': VampireCompendiumEntry.objects.filter(category__in=['merit', 'flaw', 'loresheet']),
    }

    return render(request, 'vampire_editor.html', {
        'sheet': sheet,
        'attr_phys': attr_phys,
        'attr_soc': attr_soc,
        'attr_men': attr_men,
        'skills_phys': skills_phys,
        'skills_soc': skills_soc,
        'skills_men': skills_men,
        'disciplines': discs,
        'merits_flaws': mf_rows[:11],
        'all_boxes': all_boxes,
        'compendium': compendium,
    })


# =========================================================================
# EKSPORT KARTY POSTACI WAMPIRA V5 DO OFICJALNEGO PDF (2 STRONY)
# =========================================================================
@login_required(login_url='/admin/')
def export_vampire_pdf_view(request, id):
    sheet = get_object_or_404(VampireCharacter, id=id, user=request.user)
    pdf_path = os.path.join(settings.BASE_DIR, 'static', 'Wampir_Maskarada_karta.pdf')
    if not os.path.exists(pdf_path):
        return HttpResponse("Brak pliku 'Wampir_Maskarada_karta.pdf' w folderze static.", status=404)

    writer = PdfWriter(clone_from=pdf_path)
    writer.set_need_appearances_writer(True)

    fields_p1 = {
        'Imię': sheet.name,
        'Koncepcja': sheet.concept,
        'Drapieżnik': sheet.predator,
        'Kronika': sheet.chronicle,
        'Ambicje': sheet.ambitions,
        'Klan': sheet.clan,
        'Stwórca': sheet.sire,
        'Pragnienia': sheet.desires,
        'Pokolenie': sheet.generation,
        'Rezonans': sheet.resonance,
    }

    for sk in (V_SKILLS_PHYS + V_SKILLS_SOC):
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
        'Założenia Kroniki': sheet.chronicle_tenets,
        'Probierze i przekonania': sheet.touchstones,
        'Klątwa klanowa': sheet.clan_bane,
        'Napływa krwi': sheet.blood_surge,
        'Wartość leczenia': sheet.mend_amount,
        'Bonus mocy': sheet.power_bonus,
        'Przerzut pobudzenia': sheet.rouse_reroll,
        'Kara dotycząca żerowania': sheet.feeding_penalty,
        'Siła klątwy': sheet.bane_severity,
        'Suma doświadczenia': sheet.total_exp,
        'Wydane doświadczenie': sheet.spent_exp,
        'Prawdziwy wiek': sheet.true_age,
        'Pozorny wiek': sheet.apparent_age,
        'Data urodzenia': sheet.birth_date,
        'Data śmierci': sheet.death_date,
        'Wygląd': sheet.appearance,
        'Wyróżniające cechy': sheet.distinguishing_features,
        'Historia': sheet.history,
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

    skill_cols = [V_SKILLS_PHYS, V_SKILLS_SOC, V_SKILLS_MEN]
    for col_idx, sk_list in enumerate(skill_cols):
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
        h_val = sheet.health_boxes.get(f'dot_Zdrowie_box_{i + 1}', 0)
        btn_states[f'Zdrowie.{i}'] = '/Tak' if h_val > 0 else '/Off'
        w_val = sheet.willpower_boxes.get(f'dot_SilaWoli_box_{i + 1}', 0)
        btn_states[f'Siła Woli 1.{i}'] = '/Tak' if w_val > 0 else '/Off'
        btn_states[f'Człowieczeństwo.{i}'] = '/Tak' if sheet.humanity >= (i + 1) else '/Off'

    for i in range(5):
        btn_states[f'Głód 1.{i}'] = '/Tak' if sheet.hunger >= (i + 1) else '/Off'

    for r_idx in range(11):
        lvl = sheet.merits_flaws_list[r_idx].get('level', 0) if r_idx < len(sheet.merits_flaws_list) else 0
        for d_i in range(5):
            btn_states[f'Atuty i wady kropki.{r_idx}.{d_i}'] = '/Tak' if lvl >= (d_i + 1) else '/Off'

    bp_btns = [
        'Moc krwi 1.0', 'Moc krwi 1.1', 'Moc krwi 1.2', 'Moc krwi 1.3',
        'Moc krwi 1.4.0', 'Moc krwi 1.4.1', 'Moc krwi 1.4.2', 'Moc krwi 1.4.3', 'Moc krwi 1.4.4', 'Moc krwi 1.4.5'
    ]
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
        if idx < len(V_SKILLS_MEN):
            spec_text = sheet.specializations.get(V_SKILLS_MEN[idx], '')
            annot[NameObject("/V")] = TextStringObject(spec_text)

    writer.update_page_form_field_values(writer.pages[0], fields_p1, auto_regenerate=False)
    if len(writer.pages) > 1:
        writer.update_page_form_field_values(writer.pages[1], fields_p2, auto_regenerate=False)

    buffer = io.BytesIO()
    writer.write(buffer)
    buffer.seek(0)
    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{sheet.name.replace(" ", "_")}_Wampir_V5.pdf"'
    return response


# =========================================================================
# WIELOETAPOWY KREATOR POSTACI WAMPIRA V5
# =========================================================================
@login_required(login_url='/admin/')
def vampire_wizard_step1(request):
    clans = VampireCompendiumEntry.objects.filter(category='clan')
    predators = VampireCompendiumEntry.objects.filter(category='predator')

    if request.method == "POST":
        request.session['vw_name'] = request.POST.get('name', '').strip() or 'Nieznany Wampir'
        request.session['vw_concept'] = request.POST.get('concept', '')
        request.session['vw_chronicle'] = request.POST.get('chronicle', '')
        request.session['vw_clan'] = request.POST.get('clan', '')
        request.session['vw_predator'] = request.POST.get('predator', '')
        request.session['vw_sire'] = request.POST.get('sire', '')
        request.session['vw_generation'] = request.POST.get('generation', '13. Pokolenie')
        request.session['vw_ambitions'] = request.POST.get('ambitions', '')
        request.session['vw_desires'] = request.POST.get('desires', '')
        request.session['vw_clan_bane'] = request.POST.get('clan_bane', '')
        return redirect('vampire_wizard_step2')

    return render(request, 'vampire_wizard_step1.html', {
        'clans': clans,
        'predators': predators,
    })


@login_required(login_url='/admin/')
def vampire_wizard_step2(request):
    if request.method == "POST":
        for attr in ['strength', 'dexterity', 'stamina', 'charisma', 'manipulation', 'composure', 'intelligence', 'wits', 'resolve']:
            request.session[f'vw_{attr}'] = int(request.POST.get(attr) or 1)
        return redirect('vampire_wizard_step3')

    return render(request, 'vampire_wizard_step2.html')


@login_required(login_url='/admin/')
def vampire_wizard_step3(request):
    if request.method == "POST":
        skills_dict, specs_dict = {}, {}
        for sk in (V_SKILLS_PHYS + V_SKILLS_SOC + V_SKILLS_MEN):
            skills_dict[sk] = int(request.POST.get(f'skill_{sk}') or 0)
            spec = request.POST.get(f'spec_{sk}', '').strip()
            if spec:
                specs_dict[sk] = spec
        request.session['vw_skills'] = skills_dict
        request.session['vw_specs'] = specs_dict
        return redirect('vampire_wizard_step4')

    return render(request, 'vampire_wizard_step3.html', {
        'skills_phys': V_SKILLS_PHYS,
        'skills_soc': V_SKILLS_SOC,
        'skills_men': V_SKILLS_MEN,
    })


@login_required(login_url='/admin/')
def vampire_wizard_step4(request):
    disciplines_db = VampireCompendiumEntry.objects.filter(category='discipline')
    powers_db = VampireCompendiumEntry.objects.filter(category='power')
    traits_db = VampireCompendiumEntry.objects.filter(category__in=['merit', 'flaw', 'loresheet'])

    if request.method == "POST":
        discs = []
        for i in range(4):
            d_name = request.POST.get(f'disc_name_{i}', '').strip()
            d_lvl = int(request.POST.get(f'disc_lvl_{i}') or 0)
            p1 = request.POST.get(f'disc_pow1_{i}', '').strip()
            p2 = request.POST.get(f'disc_pow2_{i}', '').strip()
            if d_name or d_lvl > 0:
                discs.append({'name': d_name, 'level': d_lvl, 'powers': [p1, p2, '', '', '']})
        request.session['vw_disciplines'] = discs

        mf_list = []
        for i in range(6):
            mf_name = request.POST.get(f'mf_name_{i}', '').strip()
            mf_lvl = int(request.POST.get(f'mf_lvl_{i}') or 0)
            if mf_name or mf_lvl > 0:
                mf_list.append({'name': mf_name, 'level': mf_lvl})
        request.session['vw_merits_flaws'] = mf_list

        request.session['vw_chronicle_tenets'] = request.POST.get('chronicle_tenets', '')
        request.session['vw_touchstones'] = request.POST.get('touchstones', '')
        request.session['vw_appearance'] = request.POST.get('appearance', '')
        request.session['vw_history'] = request.POST.get('history', '')
        return redirect('vampire_wizard_finish')

    return render(request, 'vampire_wizard_step4.html', {
        'disciplines': disciplines_db,
        'powers': powers_db,
        'traits': traits_db,
    })


@login_required(login_url='/admin/')
def vampire_wizard_finish(request):
    sheet = VampireCharacter.objects.create(
        user=request.user,
        name=request.session.get('vw_name', 'Nieznany Wampir'),
        concept=request.session.get('vw_concept', ''),
        chronicle=request.session.get('vw_chronicle', ''),
        clan=request.session.get('vw_clan', ''),
        predator=request.session.get('vw_predator', ''),
        sire=request.session.get('vw_sire', ''),
        generation=request.session.get('vw_generation', ''),
        ambitions=request.session.get('vw_ambitions', ''),
        desires=request.session.get('vw_desires', ''),
        clan_bane=request.session.get('vw_clan_bane', ''),
        strength=request.session.get('vw_strength', 1),
        dexterity=request.session.get('vw_dexterity', 1),
        stamina=request.session.get('vw_stamina', 1),
        charisma=request.session.get('vw_charisma', 1),
        manipulation=request.session.get('vw_manipulation', 1),
        composure=request.session.get('vw_composure', 1),
        intelligence=request.session.get('vw_intelligence', 1),
        wits=request.session.get('vw_wits', 1),
        resolve=request.session.get('vw_resolve', 1),
        skills=request.session.get('vw_skills', {}),
        specializations=request.session.get('vw_specs', {}),
        disciplines=request.session.get('vw_disciplines', []),
        merits_flaws_list=request.session.get('vw_merits_flaws', []),
        chronicle_tenets=request.session.get('vw_chronicle_tenets', ''),
        touchstones=request.session.get('vw_touchstones', ''),
        appearance=request.session.get('vw_appearance', ''),
        history=request.session.get('vw_history', ''),
        hunger=1,
        humanity=7,
        blood_potency=1,
    )

    for key in list(request.session.keys()):
        if key.startswith('vw_'):
            del request.session[key]

    return redirect('vampire_editor', id=sheet.id)
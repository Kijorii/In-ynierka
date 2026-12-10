from django.db import models
from django.contrib.auth.models import User


class DnDCharacter(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='dnd_characters')
    
    # Podstawowe informacje
    name = models.CharField(max_length=100, default="Nowa Postać")
    char_class = models.CharField(max_length=50, blank=True, default="")
    subclass = models.CharField(max_length=50, blank=True, default="")
    race = models.CharField(max_length=50, blank=True, default="")
    background = models.CharField(max_length=50, blank=True, default="")
    alignment = models.CharField(max_length=50, default="Neutralny")
    level = models.IntegerField(default=1)
    exp = models.IntegerField(default=0)
    inspiration = models.BooleanField(default=False)

    # Atrybuty główne
    str_score = models.IntegerField(default=10)
    dex_score = models.IntegerField(default=10)
    con_score = models.IntegerField(default=10)
    int_score = models.IntegerField(default=10)
    wis_score = models.IntegerField(default=10)
    cha_score = models.IntegerField(default=10)

    # Walka, Zdrowie i Zasoby
    max_hp = models.IntegerField(default=10)
    current_hp = models.IntegerField(default=10)
    temp_hp = models.IntegerField(default=0)
    spent_hd = models.IntegerField(default=0)
    death_successes = models.IntegerField(default=0)
    death_failures = models.IntegerField(default=0)

    # Ekwipunek i Założony Rynsztunek
    equipped_armor = models.CharField(max_length=100, default="none")
    equipped_shield = models.CharField(max_length=100, default="none")
    main_weapon = models.CharField(max_length=100, default="none")
    off_weapon = models.CharField(max_length=100, default="none")
    equipment = models.TextField(blank=True, default="")

    # Waluta
    cp = models.IntegerField(default=0)
    sp = models.IntegerField(default=0)
    ep = models.IntegerField(default=0)
    gp = models.IntegerField(default=0)
    pp = models.IntegerField(default=0)

    # Biegłości, Cechy i Osobowość
    saves = models.JSONField(default=list, blank=True)
    skills = models.JSONField(default=list, blank=True)
    feats = models.JSONField(default=list, blank=True)
    proficiencies_lang = models.TextField(blank=True, default="")
    features_traits = models.TextField(blank=True, default="")
    personality_traits = models.TextField(blank=True, default="")
    ideals = models.TextField(blank=True, default="")
    bonds = models.TextField(blank=True, default="")
    flaws = models.TextField(blank=True, default="")
    attacks_notes = models.TextField(blank=True, default="")
    invocations = models.TextField(blank=True, default="")

    # Biografia, Wygląd i Historia
    age = models.CharField(max_length=50, blank=True, default="")
    height = models.CharField(max_length=50, blank=True, default="")
    weight = models.CharField(max_length=50, blank=True, default="")
    eyes = models.CharField(max_length=50, blank=True, default="")
    skin = models.CharField(max_length=50, blank=True, default="")
    hair = models.CharField(max_length=50, blank=True, default="")
    appearance = models.TextField(blank=True, default="")
    backstory = models.TextField(blank=True, default="")
    faction_name = models.CharField(max_length=100, blank=True, default="")
    allies = models.TextField(blank=True, default="")
    additional_features = models.TextField(blank=True, default="")
    treasure = models.TextField(blank=True, default="")

    # Magia i Sloty
    spells_list = models.JSONField(default=list, blank=True)
    used_spell_slots = models.JSONField(default=list, blank=True)
    used_warlock_slots = models.IntegerField(default=0)
    used_resources = models.JSONField(default=dict, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Karta Postaci D&D 5e"
        verbose_name_plural = "Karty Postaci D&D 5e"

    def __str__(self):
        return f"{self.name} (D&D 5e - {self.char_class} {self.level})"


class VampireCharacter(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='vampire_characters')

    # Nagłówek karty (Strona 1 PDF)
    name = models.CharField(max_length=100, default="Nieznany Wampir")
    concept = models.CharField(max_length=100, blank=True, default="")
    predator = models.CharField(max_length=50, blank=True, default="")
    chronicle = models.CharField(max_length=100, blank=True, default="")
    ambitions = models.CharField(max_length=200, blank=True, default="")
    clan = models.CharField(max_length=50, blank=True, default="")
    sire = models.CharField(max_length=100, blank=True, default="")
    desires = models.CharField(max_length=200, blank=True, default="")
    generation = models.CharField(max_length=50, blank=True, default="")

    # Atrybuty Fizyczne, Społeczne i Umysłowe (1-5)
    strength = models.IntegerField(default=1)
    dexterity = models.IntegerField(default=1)
    stamina = models.IntegerField(default=1)
    charisma = models.IntegerField(default=1)
    manipulation = models.IntegerField(default=1)
    composure = models.IntegerField(default=1)
    intelligence = models.IntegerField(default=1)
    wits = models.IntegerField(default=1)
    resolve = models.IntegerField(default=1)

    # Stan, Głód, Człowieczeństwo
    hunger = models.IntegerField(default=1)
    humanity = models.IntegerField(default=7)
    resonance = models.CharField(max_length=100, blank=True, default="")
    health_mod = models.IntegerField(default=0)
    willpower_mod = models.IntegerField(default=0)
    health_boxes = models.JSONField(default=dict, blank=True)
    willpower_boxes = models.JSONField(default=dict, blank=True)

    # Umiejętności i specjalizacje
    skills = models.JSONField(default=dict, blank=True)
    specializations = models.JSONField(default=dict, blank=True)

    # Dyscypliny (6 slotów, każdy ma 'name', 'level' oraz listę 'powers' [5 pozycji])
    disciplines = models.JSONField(default=list, blank=True)

    # Strona 2 PDF: Kronika, Probierze, Klątwa, Atuty/Wady (11 wierszy z kropkami)
    chronicle_tenets = models.TextField(blank=True, default="")
    touchstones = models.TextField(blank=True, default="")
    clan_bane = models.TextField(blank=True, default="")
    merits_flaws_list = models.JSONField(default=list, blank=True)  # [{"name": "...", "level": 2}, ...]

    # Strona 2 PDF: Moc Krwi i Tabela Krwi
    blood_potency = models.IntegerField(default=1)
    blood_surge = models.CharField(max_length=50, blank=True, default="")
    mend_amount = models.CharField(max_length=50, blank=True, default="")
    power_bonus = models.CharField(max_length=50, blank=True, default="")
    rouse_reroll = models.CharField(max_length=50, blank=True, default="")
    feeding_penalty = models.CharField(max_length=100, blank=True, default="")
    bane_severity = models.CharField(max_length=50, blank=True, default="")

    # Strona 2 PDF: Doświadczenie, Biografia i Notatki
    total_exp = models.CharField(max_length=50, blank=True, default="")
    spent_exp = models.CharField(max_length=50, blank=True, default="")
    true_age = models.CharField(max_length=50, blank=True, default="")
    apparent_age = models.CharField(max_length=50, blank=True, default="")
    birth_date = models.CharField(max_length=50, blank=True, default="")
    death_date = models.CharField(max_length=50, blank=True, default="")
    appearance = models.TextField(blank=True, default="")
    distinguishing_features = models.TextField(blank=True, default="")
    history = models.TextField(blank=True, default="")
    notes = models.TextField(blank=True, default="")

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Karta Postaci Wampir V5"
        verbose_name_plural = "Karty Postaci Wampir V5"

    def __str__(self):
        return f"{self.name} (Wampir V5 - {self.clan})"


class DnDCompendiumEntry(models.Model):
    CATEGORY_CHOICES = [
        ('weapon', 'Broń (Weapon)'),
        ('armor', 'Pancerz / Tarcza (Armor)'),
        ('gear', 'Przedmiot / Ekwipunek (Gear)'),
        ('spell', 'Czar / Sztuczka (Spell)'),
        ('race', 'Rasa (Race)'),
        ('class', 'Klasa (Class)'),
        ('background', 'Pochodzenie (Background)'),
        ('feat', 'Atut (Feat)'),
    ]

    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, db_index=True, verbose_name="Kategoria")
    name = models.CharField(max_length=120, verbose_name="Nazwa")
    subtitle = models.CharField(max_length=150, blank=True, default="", verbose_name="Parametr główny (np. Poziom czaru, Obrażenia 1d8, Bazowe AC 14, Kość HP 10)")
    mechanics = models.TextField(blank=True, default="", verbose_name="Mechanika / Właściwości / Waga")
    description = models.TextField(blank=True, default="", verbose_name="Opis")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['category', 'name']
        verbose_name = "Wpis Kompendium D&D 5e"
        verbose_name_plural = "Kompendium D&D 5e (Przedmioty, Czary, Rasy...)"

    def __str__(self):
        return f"[D&D • {self.get_category_display()}] {self.name}"


class VampireCompendiumEntry(models.Model):
    CATEGORY_CHOICES = [
        ('clan', 'Klan'),
        ('predator', 'Typ Drapieżnika'),
        ('discipline', 'Dyscyplina'),
        ('power', 'Moc Dyscypliny'),
        ('merit', 'Atut / Przewaga'),
        ('flaw', 'Wada'),
        ('loresheet', 'Karta Wiedzy (Loresheet)'),
    ]

    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, db_index=True, verbose_name="Kategoria")
    name = models.CharField(max_length=120, verbose_name="Nazwa")
    subtitle = models.CharField(max_length=150, blank=True, default="", verbose_name="Podtytuł (np. Dyscypliny klanowe, Poziom mocy, Koszt kropek)")
    mechanics = models.TextField(blank=True, default="", verbose_name="Mechanika (Klątwa, Bonusy, Pula kości, Koszt krwi)")
    description = models.TextField(blank=True, default="", verbose_name="Opis z podręcznika")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['category', 'name']
        verbose_name = "Wpis Kompendium Wampir V5"
        verbose_name_plural = "Kompendium Wampir V5 (Klany, Drapieżniki, Dyscypliny...)"

    def __str__(self):
        return f"[V5 • {self.get_category_display()}] {self.name}"
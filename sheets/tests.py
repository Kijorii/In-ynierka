import os
from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from django.conf import settings
from sheets.models import DnDCharacter, VampireCharacter, DnDCompendiumEntry, VampireCompendiumEntry
from sheets.services.mechanics import DnDMechanicsEngine, VampireV5Engine


class DnDMechanicsTests(TestCase):
    """Testy jednostkowe silnika mechaniki D&D 5e."""

    def setUp(self):
        self.user = User.objects.create_user(username='test_player', password='password123')
        self.sheet = DnDCharacter.objects.create(
            user=self.user,
            name='Thorin',
            char_class='Fighter',
            race='Dwarf',
            level=5,
            exp=6500,
            str_score=18,
            dex_score=14,
            con_score=16,
            int_score=10,
            wis_score=12,
            cha_score=8,
            max_hp=44,
            current_hp=44,
            equipped_armor='Chain Mail',
            equipped_shield='Shield',
            cp=50, sp=20, ep=5, gp=100, pp=2
        )

    def test_ability_modifiers(self):
        self.assertEqual(DnDMechanicsEngine.ability_modifier(18), 4)
        self.assertEqual(DnDMechanicsEngine.ability_modifier(10), 0)
        self.assertEqual(DnDMechanicsEngine.ability_modifier(8), -1)
        self.assertEqual(DnDMechanicsEngine.format_modifier(4), "+4")
        self.assertEqual(DnDMechanicsEngine.format_modifier(-1), "-1")

    def test_proficiency_bonus_progression(self):
        self.assertEqual(DnDMechanicsEngine.proficiency_bonus(1), 2)
        self.assertEqual(DnDMechanicsEngine.proficiency_bonus(5), 3)
        self.assertEqual(DnDMechanicsEngine.proficiency_bonus(9), 4)
        self.assertEqual(DnDMechanicsEngine.proficiency_bonus(17), 6)

    def test_armor_class_calculation(self):
        mock_equipment = [
            {'name': 'Chain Mail', 'armor_category': 'Heavy', 'armor_class': {'base': 16}},
            {'name': 'Leather Armor', 'armor_category': 'Light', 'armor_class': {'base': 11}},
            {'name': 'Half Plate', 'armor_category': 'Medium', 'armor_class': {'base': 15}},
        ]
        # Heavy armor (16) + Shield (+2) = 18
        self.assertEqual(DnDMechanicsEngine.calculate_ac(self.sheet, mock_equipment), 18)

        # Medium armor (15) + DEX (+2 max) + Shield (+2) = 19
        self.sheet.equipped_armor = 'Half Plate'
        self.assertEqual(DnDMechanicsEngine.calculate_ac(self.sheet, mock_equipment), 19)

        # Unarmored Barbarian: 10 + DEX (+2) + CON (+3) + Shield (+2) = 17
        self.sheet.char_class = 'Barbarian'
        self.sheet.equipped_armor = 'none'
        self.assertEqual(DnDMechanicsEngine.calculate_ac(self.sheet, mock_equipment), 17)

    def test_carrying_capacity_and_coins(self):
        self.assertEqual(DnDMechanicsEngine.calculate_carrying_capacity(18), 270)
        coin_weight = DnDMechanicsEngine.calculate_coin_weight(50, 20, 5, 100, 2)
        self.assertAlmostEqual(coin_weight, 3.54)

    def test_level_up_threshold(self):
        # Próg awansu z poziomu 5 na 6 wynosi 14000 XP
        self.assertTrue(DnDMechanicsEngine.can_level_up(5, 14000))
        self.assertFalse(DnDMechanicsEngine.can_level_up(5, 13999))
        self.assertFalse(DnDMechanicsEngine.can_level_up(20, 999999))


class VampireMechanicsTests(TestCase):
    """Testy jednostkowe mechaniki Wampir: Maskarada V5."""

    def test_vitals_calculation(self):
        self.assertEqual(VampireV5Engine.calculate_health_max(stamina=3, modifier=1), 7)
        self.assertEqual(VampireV5Engine.calculate_willpower_max(composure=3, resolve=4, modifier=0), 7)

    def test_dice_pool_messy_critical(self):
        res = VampireV5Engine.evaluate_dice_pool(normal_rolls=[10, 7, 3], hunger_rolls=[10, 2])
        self.assertEqual(res['successes'], 5)
        self.assertTrue(res['is_messy_critical'])
        self.assertFalse(res['is_bestial_failure'])

    def test_dice_pool_bestial_failure(self):
        res = VampireV5Engine.evaluate_dice_pool(normal_rolls=[2, 4, 5], hunger_rolls=[1, 3])
        self.assertEqual(res['successes'], 0)
        self.assertFalse(res['is_messy_critical'])
        self.assertTrue(res['is_bestial_failure'])


class ViewsAndSecurityTests(TestCase):
    """Testy widoków, autoryzacji, baz wiedzy oraz eksportu PDF."""

    def setUp(self):
        self.client = Client()
        self.user_a = User.objects.create_user(username='alice', password='secret_password')
        self.user_b = User.objects.create_user(username='bob', password='secret_password')
        self.dnd_char = DnDCharacter.objects.create(user=self.user_a, name='Elara', char_class='Wizard', race='Elf')
        self.vamp_char = VampireCharacter.objects.create(user=self.user_a, name='Viktor', clan='Brujah', predator='Kocur')

    def test_dashboard_requires_login(self):
        resp = self.client.get(reverse('dashboard'))
        self.assertEqual(resp.status_code, 302)

    def test_user_cannot_access_other_users_character(self):
        self.client.login(username='bob', password='secret_password')
        resp_dnd = self.client.get(reverse('dnd_editor', args=[self.dnd_char.id]))
        resp_vamp = self.client.get(reverse('vampire_editor', args=[self.vamp_char.id]))
        self.assertEqual(resp_dnd.status_code, 404)
        self.assertEqual(resp_vamp.status_code, 404)

    def test_vampire_wizard_creates_character(self):
        self.client.login(username='alice', password='secret_password')
        self.client.post(reverse('vampire_wizard_step1'), {
            'name': 'Damian', 'clan': 'Tremere', 'predator': 'Piaskun', 'generation': '13. Pokolenie'
        })
        self.client.post(reverse('vampire_wizard_step2'), {
            'strength': 2, 'dexterity': 3, 'stamina': 2,
            'charisma': 2, 'manipulation': 3, 'composure': 3,
            'intelligence': 4, 'wits': 3, 'resolve': 3
        })
        self.client.post(reverse('vampire_wizard_step3'), {'skill_Okultyzm': 3, 'spec_Okultyzm': 'Rytuały'})
        resp = self.client.post(reverse('vampire_wizard_step4'), {
            'disc_name_0': 'Magia Krwi', 'disc_lvl_0': 2, 'disc_pow1_0': 'Smak Krwi'
        }, follow=True)
        self.assertEqual(resp.status_code, 200)
        created = VampireCharacter.objects.get(name='Damian')
        self.assertEqual(created.clan, 'Tremere')
        self.assertEqual(created.intelligence, 4)
        self.assertEqual(created.skills.get('Okultyzm'), 3)

    def test_compendium_entries_creation(self):
        VampireCompendiumEntry.objects.create(category='clan', name='Ventrue', subtitle='Dominacja, Odporność, Prezencja')
        DnDCompendiumEntry.objects.create(category='weapon', name='Miecz Runiczny', subtitle='1d10 slashing')
        self.assertEqual(VampireCompendiumEntry.objects.count(), 1)
        self.assertEqual(DnDCompendiumEntry.objects.count(), 1)

    def test_pdf_export_endpoints(self):
        self.client.login(username='alice', password='secret_password')
        dnd_pdf_path = os.path.join(settings.BASE_DIR, 'static', '5E_CharacterSheet_Fillable.pdf')
        if os.path.exists(dnd_pdf_path):
            resp = self.client.get(reverse('export_pdf', args=[self.dnd_char.id]))
            self.assertEqual(resp.status_code, 200)
            self.assertEqual(resp['Content-Type'], 'application/pdf')

        vamp_pdf_path = os.path.join(settings.BASE_DIR, 'static', 'Wampir_Maskarada_karta.pdf')
        if os.path.exists(vamp_pdf_path):
            resp = self.client.get(reverse('export_vampire_pdf', args=[self.vamp_char.id]))
            self.assertEqual(resp.status_code, 200)
            self.assertEqual(resp['Content-Type'], 'application/pdf')
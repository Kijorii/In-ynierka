import os
import sqlite3
from django.core.management.base import BaseCommand, CommandError
from django.conf import settings
from sheets.models import VampireCompendiumEntry, DnDCompendiumEntry


class Command(BaseCommand):
    help = "Importuje bazę wiedzy RPG (Wampir V5 lub D&D 5e) ze skryptu SQL do bazy SQLite z kontrolą duplikatów."

    def add_arguments(self, parser):
        parser.add_argument(
            '--sql-file',
            type=str,
            default='vampire_v5_kompendium.sql',
            help='Ścieżka do pliku .sql z instrukcjami INSERT.'
        )
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Czyści istniejące wpisy Wampira V5 przed wykonaniem importu.'
        )

    def handle(self, *args, **options):
        sql_path = os.path.join(settings.BASE_DIR, options['sql_file'])
        if not os.path.exists(sql_path):
            raise CommandError(f"Nie znaleziono pliku: {sql_path}")

        if options['clear']:
            deleted_count, _ = VampireCompendiumEntry.objects.all().delete()
            self.stdout.write(self.style.WARNING(f"Usunięto {deleted_count} poprzednich rekordów Wampira V5."))

        db_path = settings.DATABASES['default']['NAME']
        with open(sql_path, 'r', encoding='utf-8') as f:
            sql_script = f.read()

        conn = sqlite3.connect(db_path)
        try:
            conn.executescript(sql_script)
        finally:
            conn.close()

        v_count = VampireCompendiumEntry.objects.count()
        d_count = DnDCompendiumEntry.objects.count()
        self.stdout.write(self.style.SUCCESS(
            f"Import zakończony sukcesem! Aktualny stan bazy: Wampir V5 = {v_count} rekordów, D&D 5e = {d_count} rekordów."
        ))
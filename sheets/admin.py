from django.contrib import admin
from django.urls import path
from django.shortcuts import render, redirect
from django.contrib import messages
from .models import DnDCharacter, VampireCharacter, DnDCompendiumEntry, VampireCompendiumEntry


@admin.register(DnDCharacter)
class DnDCharacterAdmin(admin.ModelAdmin):
    list_display = ('name', 'user', 'char_class', 'race', 'level', 'current_hp', 'max_hp')
    list_filter = ('char_class', 'race', 'user')
    search_fields = ('name',)


@admin.register(VampireCharacter)
class VampireCharacterAdmin(admin.ModelAdmin):
    list_display = ('name', 'user', 'clan', 'predator', 'hunger', 'humanity')
    list_filter = ('clan', 'user')
    search_fields = ('name',)


@admin.register(DnDCompendiumEntry)
class DnDCompendiumEntryAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'subtitle', 'mechanics')
    list_filter = ('category',)
    search_fields = ('name', 'mechanics', 'description')


@admin.register(VampireCompendiumEntry)
class VampireCompendiumEntryAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'subtitle', 'mechanics')
    list_filter = ('category',)
    search_fields = ('name', 'mechanics', 'description')


# --- DEDYKOWANY KREATOR BAZY WIEDZY WEWNĄTRZ PANELU ADMINA ---
@admin.site.admin_view
def admin_compendium_builder_view(request):
    selected_system = request.GET.get('system', 'vampire')
    selected_category = request.GET.get('category', 'clan' if selected_system == 'vampire' else 'weapon')

    if request.method == "POST":
        system = request.POST.get('system', 'vampire')
        category = request.POST.get('category', '')
        name = request.POST.get('name', '').strip()
        subtitle = request.POST.get('subtitle', '').strip()
        mechanics = request.POST.get('mechanics', '').strip()
        description = request.POST.get('description', '').strip()

        if name:
            if system == 'vampire':
                VampireCompendiumEntry.objects.create(
                    category=category, name=name, subtitle=subtitle, mechanics=mechanics, description=description
                )
                messages.success(request, f"Dodano do bazy Wampira V5: {name}")
            elif system == 'dnd':
                DnDCompendiumEntry.objects.create(
                    category=category, name=name, subtitle=subtitle, mechanics=mechanics, description=description
                )
                messages.success(request, f"Dodano do bazy D&D 5e: {name}")

        return redirect(f'/admin/compendium-builder/?system={system}&category={category}')

    recent_vampire = VampireCompendiumEntry.objects.order_by('-id')[:10]
    recent_dnd = DnDCompendiumEntry.objects.order_by('-id')[:10]

    context = {
        **admin.site.each_context(request),
        'title': 'Kreator Bazy Wiedzy RPG (SQLite)',
        'selected_system': selected_system,
        'selected_category': selected_category,
        'vampire_categories': VampireCompendiumEntry.CATEGORY_CHOICES,
        'dnd_categories': DnDCompendiumEntry.CATEGORY_CHOICES,
        'recent_vampire': recent_vampire,
        'recent_dnd': recent_dnd,
    }
    return render(request, 'admin/compendium_builder.html', context)


# Podpięcie widoku pod adres /admin/compendium-builder/
_original_get_urls = admin.site.get_urls

def _custom_get_urls():
    custom_urls = [
        path('compendium-builder/', admin_compendium_builder_view, name='admin_compendium_builder'),
    ]
    return custom_urls + _original_get_urls()

admin.site.get_urls = _custom_get_urls
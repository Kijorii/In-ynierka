from django.contrib import admin
from django.urls import path
from sheets.views import home_view, dashboard_view
from sheets.views_dnd import (
    dnd5e_hub_view, spells_list_view, classes_list_view, races_list_view, equipment_list_view,
    create_dnd_sheet_view, dnd_editor_view, delete_dnd_sheet_view, level_up_view, export_pdf_view,
    wizard_step1, wizard_step2, wizard_step3, wizard_step4, wizard_step5, wizard_finish
)
from sheets.views_vampire import (
    vampire_hub_view, create_vampire_sheet_view, vampire_editor_view, delete_vampire_sheet_view,
    export_vampire_pdf_view,
    vampire_wizard_step1, vampire_wizard_step2, vampire_wizard_step3, vampire_wizard_step4, vampire_wizard_finish
)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', home_view, name='home'),
    path('dashboard/', dashboard_view, name='dashboard'),

    # --- ŚCIEŻKI DUNGEONS & DRAGONS 5E ---
    path('dnd5e/', dnd5e_hub_view, name='dnd5e_hub'),
    path('dnd5e/create/', create_dnd_sheet_view, name='create_dnd'),
    path('dnd5e/editor/<int:id>/', dnd_editor_view, name='dnd_editor'),
    path('dnd5e/delete/<int:id>/', delete_dnd_sheet_view, name='delete_dnd'),
    path('dnd5e/level_up/<int:id>/', level_up_view, name='level_up'),
    path('dnd5e/export_pdf/<int:id>/', export_pdf_view, name='export_pdf'),
    path('spells/', spells_list_view, name='spells'),
    path('classes/', classes_list_view, name='classes'),
    path('races/', races_list_view, name='races'),
    path('equipment/', equipment_list_view, name='equipment'),
    path('wizard/1/', wizard_step1, name='wizard_step1'),
    path('wizard/2/', wizard_step2, name='wizard_step2'),
    path('wizard/3/', wizard_step3, name='wizard_step3'),
    path('wizard/4/', wizard_step4, name='wizard_step4'),
    path('wizard/5/', wizard_step5, name='wizard_step5'),
    path('wizard/finish/', wizard_finish, name='wizard_finish'),

    # --- ŚCIEŻKI WAMPIR: MASKARADA V5 ---
    path('vampire/', vampire_hub_view, name='vampire_hub'),
    path('vampire/create/', create_vampire_sheet_view, name='create_vampire'),
    path('vampire/editor/<int:id>/', vampire_editor_view, name='vampire_editor'),
    path('vampire/delete/<int:id>/', delete_vampire_sheet_view, name='delete_vampire'),
    path('vampire/export_pdf/<int:id>/', export_vampire_pdf_view, name='export_vampire_pdf'),
    path('vampire/wizard/1/', vampire_wizard_step1, name='vampire_wizard_step1'),
    path('vampire/wizard/2/', vampire_wizard_step2, name='vampire_wizard_step2'),
    path('vampire/wizard/3/', vampire_wizard_step3, name='vampire_wizard_step3'),
    path('vampire/wizard/4/', vampire_wizard_step4, name='vampire_wizard_step4'),
    path('vampire/wizard/finish/', vampire_wizard_finish, name='vampire_wizard_finish'),
]
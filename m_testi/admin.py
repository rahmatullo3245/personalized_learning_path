from django import forms
from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html
from .models import (
    Attempts, Fakultetho, Fanho, Guruhho, Ihtisosho, Kafedraho,
    Mavzuho, Progress, Students, Testho, Resursho, Examho
)

# ✅ Attempts Admin
@admin.register(Attempts)
class AttemptsAdmin(admin.ModelAdmin):
    list_display = ('id_attempt', 'id_student', 'id_test', 'javobi_donishju', 'oyo_durustmi', 'bali_girifta', 'attempt_date', 'custom_actions')
    list_filter = ('attempt_date', 'oyo_durustmi')
    search_fields = ('id_student__fullname', 'id_test__savol')
    date_hierarchy = 'attempt_date'
    ordering = ('-attempt_date',)
    list_select_related = ('id_student', 'id_test')
    
    def custom_actions(self, obj):
        return format_html(
            '<a class="button" href="{}">Edit</a>&nbsp;'
            '<a class="button" href="{}">Delete</a>',
            reverse('admin:m_testi_attempts_change', args=[obj.id_attempt]),
            reverse('admin:m_testi_attempts_delete', args=[obj.id_attempt])
        )
    custom_actions.short_description = 'Actions'

# ✅ Fakultetho Admin
@admin.register(Fakultetho)
class FakultethoAdmin(admin.ModelAdmin):
    list_display = ('id_fakultetho', 'nom', 'custom_actions')
    search_fields = ('nom',)
    
    def custom_actions(self, obj):
        return format_html(
            '<a class="button" href="{}">Edit</a>&nbsp;'
            '<a class="button" href="{}">Delete</a>',
            reverse('admin:m_testi_fakultetho_change', args=[obj.id_fakultetho]),
            reverse('admin:m_testi_fakultetho_delete', args=[obj.id_fakultetho])
        )
    custom_actions.short_description = 'Actions'

# ✅ Fanho Admin
@admin.register(Fanho)
class FanhoAdmin(admin.ModelAdmin):
    list_display = ('id_fan', 'nom', 'kridet', 'id_kafedra', 'custom_actions')
    list_filter = ('id_kafedra',)
    search_fields = ('nom',)
    list_select_related = ('id_kafedra',)
    
    def custom_actions(self, obj):
        return format_html(
            '<a class="button" href="{}">Edit</a>&nbsp;'
            '<a class="button" href="{}">Delete</a>',
            reverse('admin:m_testi_fanho_change', args=[obj.id_fan]),
            reverse('admin:m_testi_fanho_delete', args=[obj.id_fan])
        )
    custom_actions.short_description = 'Actions'

# ✅ Guruhho Admin
@admin.register(Guruhho)
class GuruhhoAdmin(admin.ModelAdmin):
    list_display = ('id_guruh', 'name', 'id_ihtisos', 'id_fakultet', 'custom_actions')
    list_filter = ('id_fakultet', 'id_ihtisos')
    search_fields = ('name',)
    
    def custom_actions(self, obj):
        return format_html(
            '<a class="button" href="{}">Edit</a>&nbsp;'
            '<a class="button" href="{}">Delete</a>',
            reverse('admin:m_testi_guruhho_change', args=[obj.id_guruh]),
            reverse('admin:m_testi_guruhho_delete', args=[obj.id_guruh])
        )
    custom_actions.short_description = 'Actions'

# ✅ Ihtisosho Admin
@admin.register(Ihtisosho)
class IhtisoshoAdmin(admin.ModelAdmin):
    list_display = ('id_ihtisos', 'nomi_ihtisos', 'kod', 'id_kafedra', 'custom_actions')
    list_filter = ('id_kafedra',)
    search_fields = ('nomi_ihtisos', 'kod')
    
    def custom_actions(self, obj):
        return format_html(
            '<a class="button" href="{}">Edit</a>&nbsp;'
            '<a class="button" href="{}">Delete</a>',
            reverse('admin:m_testi_ihtisosho_change', args=[obj.id_ihtisos]),
            reverse('admin:m_testi_ihtisosho_delete', args=[obj.id_ihtisos])
        )
    custom_actions.short_description = 'Actions'

# ✅ Kafedraho Admin
@admin.register(Kafedraho)
class KafedrahoAdmin(admin.ModelAdmin):
    list_display = ('id_kafedra', 'nom', 'id_fakultet', 'custom_actions')
    list_filter = ('id_fakultet',)
    search_fields = ('nom',)
    
    def custom_actions(self, obj):
        return format_html(
            '<a class="button" href="{}">Edit</a>&nbsp;'
            '<a class="button" href="{}">Delete</a>',
            reverse('admin:m_testi_kafedraho_change', args=[obj.id_kafedra]),
            reverse('admin:m_testi_kafedraho_delete', args=[obj.id_kafedra])
        )
    custom_actions.short_description = 'Actions'

# ✅ Mavzuho Admin
@admin.register(Mavzuho)
class MavzuhoAdmin(admin.ModelAdmin):
    list_display = ('id_mavzu', 'nom', 'id_fan', 'darajai_dushvori', 'hafta', 'custom_actions')
    list_filter = ('id_fan',)
    search_fields = ('nom',)
    ordering = ('id_fan', 'hafta')
    
    def custom_actions(self, obj):
        return format_html(
            '<a class="button" href="{}">Edit</a>&nbsp;'
            '<a class="button" href="{}">Delete</a>',
            reverse('admin:m_testi_mavzuho_change', args=[obj.id_mavzu]),
            reverse('admin:m_testi_mavzuho_delete', args=[obj.id_mavzu])
        )
    custom_actions.short_description = 'Actions'

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "id_fan":
            kwargs["queryset"] = Fanho.objects.order_by("nom")
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

# ✅ Progress Admin
@admin.register(Progress)
class ProgressAdmin(admin.ModelAdmin):
    list_display = ('id_progress', 'id_student', 'id_fan', 'bali_umumiy', 'bali_ustod', 'bahoi_nihoi', 'custom_actions')
    list_filter = ('id_fan',)
    search_fields = ('id_student__fullname',)
    
    def custom_actions(self, obj):
        return format_html(
            '<a class="button" href="{}">Edit</a>&nbsp;'
            '<a class="button" href="{}">Delete</a>',
            reverse('admin:m_testi_progress_change', args=[obj.id_progress]),
            reverse('admin:m_testi_progress_delete', args=[obj.id_progress])
        )
    custom_actions.short_description = 'Actions'

# ✅ Students Admin
@admin.register(Students)
class StudentsAdmin(admin.ModelAdmin):
    list_display = ('id_student', 'fullname', 'id_guruh', 'phone', 'navi_tahsil', 'password', 'custom_actions')
    list_filter = ('id_guruh', 'navi_tahsil')
    search_fields = ('fullname', 'phone')
    ordering = ('id_guruh', 'fullname')
    
    def custom_actions(self, obj):
        return format_html(
            '<a class="button" href="{}">Edit</a>&nbsp;'
            '<a class="button" href="{}">Delete</a>',
            reverse('admin:m_testi_students_change', args=[obj.id_student]),
            reverse('admin:m_testi_students_delete', args=[obj.id_student])
        )
    custom_actions.short_description = 'Actions'

# ✅ Testho Admin
@admin.register(Testho)
class TesthoAdmin(admin.ModelAdmin):
    list_display = ('id_test', 'savol_short', 'id_mavzu', 'omuzgor', 'darajai_dushvori', 'namudi_test', 'custom_actions')
    list_display_links = ('id_test', 'savol_short')
    list_filter = ('id_mavzu', 'omuzgor', 'darajai_dushvori', 'namudi_test')
    search_fields = ('savol', 'omuzgor')
    list_per_page = 25
    list_select_related = ('id_mavzu',)
    
    def custom_actions(self, obj):
        return format_html(
            '<a class="button" href="{}">Edit</a>&nbsp;'
            '<a class="button" href="{}">Delete</a>',
            reverse('admin:m_testi_testho_change', args=[obj.id_test]),
            reverse('admin:m_testi_testho_delete', args=[obj.id_test])
        )
    custom_actions.short_description = 'Actions'

    def savol_short(self, obj):
        txt = obj.savol or ''
        return txt[:60] + '...' if len(txt) > 60 else txt
    savol_short.short_description = 'Savol'

# ✅ Resursho Admin
@admin.register(Resursho)
class ResurshoAdmin(admin.ModelAdmin):
    list_display = ('id_resurs', 'id_mavzu', 'link_short', 'custom_actions')
    list_filter = ('id_mavzu',)
    search_fields = ('link',)
    
    def custom_actions(self, obj):
        return format_html(
            '<a class="button" href="{}">Edit</a>&nbsp;'
            '<a class="button" href="{}">Delete</a>',
            reverse('admin:m_testi_resursho_change', args=[obj.id_resurs]),
            reverse('admin:m_testi_resursho_delete', args=[obj.id_resurs])
        )
    custom_actions.short_description = 'Actions'

    def link_short(self, obj):
        txt = obj.link or ''
        return txt[:60] + '...' if len(txt) > 60 else txt
    link_short.short_description = 'Link'

# ✅ Examho Admin
@admin.register(Examho)
class ExamhoAdmin(admin.ModelAdmin):
    list_display = ('id_exam', 'id_guruh', 'id_fan', 'omuzgor', 'fakultet', 'adadi_test', 'vaqt_daqiqa', 'sana', 'custom_actions')
    list_filter = ('id_guruh', 'id_fan', 'fakultet', 'omuzgor')
    search_fields = ('omuzgor', 'id_fan__nom')
    date_hierarchy = 'sana'
    ordering = ('-sana',)
    
    def custom_actions(self, obj):
        return format_html(
            '<a class="button" href="{}">Edit</a>&nbsp;'
            '<a class="button" href="{}">Delete</a>',
            reverse('admin:m_testi_examho_change', args=[obj.id_exam]),
            reverse('admin:m_testi_examho_delete', args=[obj.id_exam])
        )
    custom_actions.short_description = 'Actions'

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if db_field.name == 'omuzgor':
            teachers = Testho.objects.order_by('omuzgor').values_list('omuzgor', flat=True).distinct()
            kwargs['widget'] = forms.Select(choices=[('', '--- Номи омӯзгор ---')] + [(t, t) for t in teachers])
        return super().formfield_for_dbfield(db_field, request, **kwargs)
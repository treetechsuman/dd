from django.contrib import admin

from party.models import Party


@admin.register(Party)
class PartyAdmin(admin.ModelAdmin):
    list_display = ('name', 'name_ne', 'abbreviation', 'ecn_registration_number', 'symbol_name', 'status')
    list_filter = ('status',)
    search_fields = ('name', 'name_ne', 'abbreviation', 'ecn_registration_number')
    readonly_fields = ('created_at', 'updated_at')

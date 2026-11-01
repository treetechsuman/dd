from django.contrib import admin

from elections.models import Election


@admin.register(Election)
class ElectionAdmin(admin.ModelAdmin):
    list_display = ('name', 'level', 'election_date', 'is_active', 'voting_open', 'results_public')
    list_filter = ('level', 'is_active', 'voting_open', 'results_public')
    search_fields = ('name',)
    filter_horizontal = ('parties',)
    readonly_fields = ('created_at', 'updated_at')

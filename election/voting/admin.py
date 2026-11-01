from django.contrib import admin

from voting.models import Vote, VoteChange, Voter


class ReadOnlyAdmin(admin.ModelAdmin):
    """Votes are only cast through voting.services.cast_vote(); nobody edits them by hand."""

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Voter)
class VoterAdmin(ReadOnlyAdmin):
    list_display = ('id', 'municipality', 'created_at')
    list_filter = ('municipality__district__province',)


@admin.register(Vote)
class VoteAdmin(ReadOnlyAdmin):
    list_display = ('election', 'municipality', 'party', 'updated_at')
    list_filter = ('election', 'municipality__district__province')


@admin.register(VoteChange)
class VoteChangeAdmin(ReadOnlyAdmin):
    list_display = ('election', 'municipality', 'old_party', 'new_party', 'changed_at')
    list_filter = ('election',)

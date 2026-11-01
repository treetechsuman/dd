from rest_framework import viewsets

from party.models import Party
from party.serializers import PartySerializer


class PartyViewSet(viewsets.ReadOnlyModelViewSet):
    """Active parties, alphabetical. Read-only: parties are managed in the admin."""
    queryset = Party.objects.active()
    serializer_class = PartySerializer

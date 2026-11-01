from rest_framework import viewsets

from elections.models import Election
from elections.serializers import ElectionSerializer


class ElectionViewSet(viewsets.ReadOnlyModelViewSet):
    """Active elections with their parties (alphabetical). Read-only: managed in the admin."""
    queryset = Election.objects.active().prefetch_related('parties')
    serializer_class = ElectionSerializer

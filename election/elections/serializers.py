from rest_framework import serializers

from elections.models import Election
from party.serializers import PartySerializer


class ElectionSerializer(serializers.ModelSerializer):
    parties = serializers.SerializerMethodField()

    class Meta:
        model = Election
        fields = ('id', 'name', 'level', 'election_date', 'voting_open', 'results_public', 'parties')

    def get_parties(self, election):
        # Active parties only, alphabetical (Party's default ordering).
        return PartySerializer(election.parties.active(), many=True).data

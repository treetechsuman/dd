from rest_framework import serializers

from party.models import Party


class PartySerializer(serializers.ModelSerializer):
    class Meta:
        model = Party
        fields = (
            'id', 'name', 'name_ne', 'abbreviation', 'ecn_registration_number',
            'symbol_name', 'symbol_image', 'colour', 'website', 'description',
        )

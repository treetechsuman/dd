from django import forms

from address.models import Municipality
from party.models import Party
from voting.models import VOTING_AGE


class PartyForm(forms.Form):
    """Just the party: what a returning voter changes (home area and age stay as first given)."""
    party = forms.ModelChoiceField(
        queryset=Party.objects.none(),
        widget=forms.RadioSelect,
        error_messages={'required': 'Pick a party.', 'invalid_choice': 'Pick a party from the list.'},
    )

    def __init__(self, *args, election=None, **kwargs):
        super().__init__(*args, **kwargs)
        if election is not None:
            self.fields['party'].queryset = election.parties.active()


class VoteForm(PartyForm):
    """A first vote: 18 or over, home area in Nepal, and party."""
    adult = forms.ChoiceField(
        choices=[('yes', 'Yes'), ('no', 'No')],
        widget=forms.RadioSelect,
        error_messages={'required': f'Tell us if you are {VOTING_AGE} or over.',
                        'invalid_choice': f'Tell us if you are {VOTING_AGE} or over.'},
    )
    municipality = forms.ModelChoiceField(
        queryset=Municipality.objects.all(),
        error_messages={'required': 'Choose your local unit.', 'invalid_choice': 'Choose your local unit.'},
    )

    def clean_adult(self):
        if self.cleaned_data['adult'] != 'yes':
            raise forms.ValidationError(f'You must be {VOTING_AGE} or over to vote.')
        return True

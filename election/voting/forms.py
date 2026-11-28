from datetime import date

from django import forms

from address.models import Municipality
from party.models import Party
from voting.models import VOTING_AGE, age_on


class PartyForm(forms.Form):
    """Just the party: what a returning voter changes (home area and age stay as first given)."""
    party = forms.ModelChoiceField(
        queryset=Party.objects.none(),
        widget=forms.RadioSelect,
        error_messages={'required': 'Pick a party.', 'invalid_choice': 'Pick a party from the list.'},
    )

    def __init__(self, *args, election=None, today=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.today = today or date.today()
        if election is not None:
            self.fields['party'].queryset = election.parties.active()


class VoteForm(PartyForm):
    """A first vote: home area in Nepal, date of birth and party."""
    municipality = forms.ModelChoiceField(
        queryset=Municipality.objects.all(),
        error_messages={'required': 'Choose your local unit.', 'invalid_choice': 'Choose your local unit.'},
    )
    date_of_birth = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date'}),
        error_messages={'required': 'Enter your date of birth.', 'invalid': 'Enter a valid date of birth.'},
    )

    def clean_date_of_birth(self):
        dob = self.cleaned_data['date_of_birth']
        if dob > self.today:
            raise forms.ValidationError('Date of birth is in the future.')
        if age_on(dob, self.today) < VOTING_AGE:
            raise forms.ValidationError(f'You must be {VOTING_AGE} or over to vote.')
        if age_on(dob, self.today) > 120:
            raise forms.ValidationError('Check your date of birth.')
        return dob

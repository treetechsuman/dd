"""The one place votes are cast or changed, so every rule is applied every time."""
from django.core.exceptions import ValidationError
from django.db import transaction

from voting.models import VOTING_AGE, Vote, VoteChange


def cast_vote(voter, election, party):
    """
    Record voter's current vote in election as party, and keep the history.

    Returns (vote, changed): changed is False when the voter picked the party they
    already had (nothing is saved then). Raises ValidationError when voting is closed,
    the voter hasn't said they are 18 or over, or the party isn't standing in the election.
    """
    if not election.voting_open:
        raise ValidationError('Voting is not open for this election.')
    if not voter.is_adult:
        raise ValidationError(f'You must be {VOTING_AGE} or over to vote.')
    if not election.parties.active().filter(pk=party.pk).exists():
        raise ValidationError('That party is not standing in this election.')

    with transaction.atomic():
        vote = Vote.objects.select_for_update().filter(voter=voter, election=election).first()
        if vote is None:
            vote = Vote.objects.create(voter=voter, election=election, party=party,
                                       municipality=voter.municipality)
            VoteChange.objects.create(vote=vote, election=election, municipality=vote.municipality,
                                      old_party=None, new_party=party)
            return vote, True

        if vote.party_id == party.pk:
            return vote, False

        old_party = vote.party
        vote.party = party
        vote.municipality = voter.municipality
        vote.save(update_fields=['party', 'municipality', 'updated_at'])
        VoteChange.objects.create(vote=vote, election=election, municipality=vote.municipality,
                                  old_party=old_party, new_party=party)
        return vote, True

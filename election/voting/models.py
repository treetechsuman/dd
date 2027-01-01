"""
Anonymous voters and their changeable votes (a "living mandate": one current vote per
voter per election, which they can change any time).

Depends on address (where the voter is from in Nepal), party and elections. Nothing
depends on this app except the vote page and results that will be built on it.

Privacy: a voter is a random id, a local unit and a yes to "Are you 18 or over?". No name,
phone, date of birth or anything else that identifies a person.

Use voting.services.cast_vote() to vote: it applies the rules (voting open, 18 or over,
party standing) and keeps the history. Don't create Vote rows directly.
"""
import uuid

from django.db import models

VOTING_AGE = 18


class Voter(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    municipality = models.ForeignKey(
        'address.Municipality',
        on_delete=models.PROTECT,
        related_name='voters',
        help_text='Home local unit in Nepal (for people abroad, where they are from).',
    )
    is_adult = models.BooleanField(default=False, help_text='Said yes to "Are you 18 or over?".')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'Voter {str(self.id)[:8]}'


class Vote(models.Model):
    """A voter's current vote in one election."""
    voter = models.ForeignKey(Voter, on_delete=models.CASCADE, related_name='votes')
    election = models.ForeignKey('elections.Election', on_delete=models.PROTECT, related_name='votes')
    party = models.ForeignKey('party.Party', on_delete=models.PROTECT, related_name='votes')
    # Copied from the voter when the vote is cast, so results can be counted per local
    # unit without joining through voters.
    municipality = models.ForeignKey('address.Municipality', on_delete=models.PROTECT, related_name='votes')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['voter', 'election'], name='one_vote_per_voter_per_election'),
        ]
        indexes = [models.Index(fields=['election', 'municipality', 'party'])]

    def __str__(self):
        return f'{self.voter} in {self.election}: {self.party}'


class VoteChange(models.Model):
    """History: every first vote and every change, for showing trends later."""
    vote = models.ForeignKey(Vote, on_delete=models.CASCADE, related_name='changes')
    election = models.ForeignKey('elections.Election', on_delete=models.PROTECT, related_name='vote_changes')
    municipality = models.ForeignKey('address.Municipality', on_delete=models.PROTECT, related_name='vote_changes')
    old_party = models.ForeignKey(
        'party.Party', on_delete=models.PROTECT, null=True, blank=True, related_name='+',
        help_text='Empty for a first vote.',
    )
    new_party = models.ForeignKey('party.Party', on_delete=models.PROTECT, related_name='+')
    changed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['changed_at', 'id']

    def __str__(self):
        return f'{self.old_party or "first vote"} -> {self.new_party}'

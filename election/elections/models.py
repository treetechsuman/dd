"""
Elections that people can vote on in the app (not official voting).

Depends only on the party app: an Election lists the parties standing in it.
Party itself knows nothing about elections (see party/models.py).

Version 1 has one level, local, and one election: the next local level
election (all 753 local units). The level field leaves room for federal and
provincial elections later.
"""
from django.db import models

LOCAL = 'local'

LEVELS = [
    (LOCAL, 'Local'),
]


class ElectionQuerySet(models.QuerySet):
    def active(self):
        return self.filter(is_active=True)


class Election(models.Model):
    name = models.CharField(max_length=200, unique=True)
    level = models.CharField(max_length=20, choices=LEVELS, default=LOCAL)
    election_date = models.DateField(
        null=True,
        blank=True,
        help_text='Official polling day. Leave blank until the Election Commission confirms it.',
    )
    is_active = models.BooleanField(
        default=False,
        help_text='The election currently shown in the app. Only one per level.',
    )
    voting_open = models.BooleanField(default=False, help_text='People can vote or change their vote.')
    results_public = models.BooleanField(
        default=True,
        help_text='Turn off to hide public results (for example if Election Commission rules require it).',
    )
    parties = models.ManyToManyField(
        'party.Party',
        blank=True,
        related_name='elections',
        help_text='Parties standing in this election, shown to voters alphabetically.',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = ElectionQuerySet.as_manager()

    def __str__(self):
        return self.name

    class Meta:
        ordering = ['-election_date', 'name']
        constraints = [
            models.UniqueConstraint(
                fields=['level'],
                condition=models.Q(is_active=True),
                name='one_active_election_per_level',
            ),
        ]

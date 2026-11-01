"""
Political parties, as registered with the Election Commission of Nepal (ECN).

This app is self-contained: Party has no links to any other app, and nothing
here imports from other apps. Other apps link to Party (for example an
elections app saying which parties stand in an election), never the other
way round. To remove the app, take 'party' out of INSTALLED_APPS and its line
out of election/urls.py.

Neutrality: parties are always listed alphabetically, never by popularity or
a hand-set order (see docs/spec.md, section 6).
"""
from django.core.validators import RegexValidator
from django.db import models

ACTIVE = 'Active'
INACTIVE = 'Inactive'

STATUS = [
    (ACTIVE, 'Active'),
    (INACTIVE, 'Inactive'),
]


class PartyQuerySet(models.QuerySet):
    def active(self):
        return self.filter(status=ACTIVE)


class Party(models.Model):
    name = models.CharField(max_length=200, unique=True, help_text='English name, as on the ECN list.')
    name_ne = models.CharField('Nepali name', max_length=200, blank=True)
    abbreviation = models.CharField(max_length=30, blank=True, help_text='For example NC or CPN-UML.')
    ecn_registration_number = models.CharField(
        'ECN registration number',
        max_length=20,
        unique=True,
        null=True,
        blank=True,
        help_text='Registration number on the Election Commission of Nepal list.',
    )
    symbol_name = models.CharField(max_length=100, blank=True, help_text='Election symbol, for example "Tree".')
    symbol_image = models.CharField(
        max_length=200,
        blank=True,
        help_text='Static path of the symbol picture, for example party/symbols/38.png. Set by link_party_symbols.',
    )
    colour = models.CharField(
        max_length=7,
        blank=True,
        validators=[RegexValidator(r'^#[0-9A-Fa-f]{6}$', 'Use a hex colour such as #1A7F37.')],
        help_text='Colour used for this party on the results map.',
    )
    website = models.URLField(blank=True)
    description = models.TextField(blank=True)
    status = models.CharField(
        max_length=20,
        choices=STATUS,
        default=ACTIVE,
        help_text='Inactive parties (dissolved or merged) are kept for history but not shown to voters.',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = PartyQuerySet.as_manager()

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "Party"
        verbose_name_plural = "Parties"
        ordering = ['name']

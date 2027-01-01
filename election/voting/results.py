"""
Live results: how many people have voted in each area, and for which party.

Counted from current votes (one per voter), for every local unit, district, province and
the whole country. An area shows its number of votes from the first vote, but the split by
party only from RESULTS_MIN_VOTES votes: with one or two votes in a small place, it is
easier to work out how a neighbour voted, and a handful of votes says little about the area.
(This lowers that risk; it doesn't remove it: a small place can still sometimes be worked out
by taking its neighbours' results from the district's.)
"""
from collections import Counter, defaultdict

from django.conf import settings
from django.core.cache import cache
from django.db.models import Count
from django.templatetags.static import static

from elections.national import name_order
from voting.models import Vote

WHOLE_COUNTRY = 'nepal'
CACHE_SECONDS = 10  # (and until the next vote) so many people watching the map don't each make the server count again


def cache_key(election):
    return f'results:{election.pk}'


def forget_results(election):
    """Call after a vote is saved, so the next look at the results includes it."""
    cache.delete(cache_key(election))


def count_results(election):
    """{'parties': {id: {...}}, 'areas': {key: {...}}}; keys are like 'districts/12', as in the API urls."""
    counts = defaultdict(Counter)
    rows = (Vote.objects.filter(election=election)
            .values_list('municipality_id', 'municipality__district_id',
                         'municipality__district__province_id', 'party_id')
            .annotate(votes=Count('id')).order_by())
    for municipality, district, province, party, votes in rows:
        for key in (f'municipalities/{municipality}', f'districts/{district}', f'provinces/{province}', WHOLE_COUNTRY):
            counts[key][party] += votes

    parties_by_id = election.parties.model.objects.in_bulk({party for c in counts.values() for party in c})
    areas, shown = {}, set()
    for key, parties in counts.items():
        total = sum(parties.values())
        areas[key] = {'votes': total}
        if total >= settings.RESULTS_MIN_VOTES:
            # Most votes first; equal votes alphabetically ("Other" last), as everywhere else.
            areas[key]['parties'] = sorted(parties.items(), key=lambda item: (-item[1], name_order(parties_by_id[item[0]])))
            shown.update(parties)
    return {
        'parties': {
            party.pk: {'name': party.name_ne or party.name, 'symbol': static(party.symbol_image) if party.symbol_image else ''}
            for party in (parties_by_id[pk] for pk in shown)
        },
        'areas': areas,
    }


def live_results(election, vote_first=False):
    """What this visitor may see now. Empty of counts when the results_public switch is off, or they must vote first."""
    if election is None:
        return {'election': None, 'voting_open': False, 'results_public': False}
    results = {
        'election': election.name,
        'voting_open': election.voting_open,
        'results_public': election.results_public,
        'min_votes': settings.RESULTS_MIN_VOTES,
        'vote_first': vote_first,
    }
    if election.results_public and not vote_first:
        results.update(cache.get_or_set(cache_key(election), lambda: count_results(election), CACHE_SECONDS))
    return results

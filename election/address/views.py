from django.db.models import Prefetch
from django.shortcuts import render
from django.views.decorators.cache import never_cache

from address.models import District, Municipality, Province
from elections.models import LOCAL, Election
from voting.visitor import must_vote_first


@never_cache  # the same address shows "vote first" before voting and the results after
def index(request):
    """The results page: votes, result and map. While voting is open, only for people who have voted."""
    if must_vote_first(request, Election.objects.active().filter(level=LOCAL).first()):
        return render(request, 'address/vote_first.html')
    # The side list only needs names: leave out the boundaries (the map loads them from the
    # API) and fetch each level in one query.
    municipalities = Municipality.objects.defer('coordinate')
    districts = District.objects.defer('coordinate').prefetch_related(
        Prefetch('municipalities', queryset=municipalities))
    provinces = Province.objects.defer('coordinate').prefetch_related(
        Prefetch('districts', queryset=districts))
    return render(request, 'address/index.html', {
        'provinces': provinces,
        'last_vote': request.session.pop('last_vote', None),
    })

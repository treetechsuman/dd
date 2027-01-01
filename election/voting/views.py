from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_safe

from address.models import District, Municipality, Province
from elections.models import LOCAL, Election
from elections.national import is_national_list, parties_on_offer
from voting.forms import PartyForm, VoteForm
from voting.limits import CHANGE_VOTE, NEW_VOTE, allow_vote
from voting.models import Vote, Voter
from voting.results import forget_results, live_results
from voting.services import cast_vote
from voting.visitor import must_vote_first, remember_voter, voter_from_cookie


def places():
    """Every province, district and local unit (id and name only, about 40 KB), sent with the
    page so the three dropdowns work without loading boundary shapes."""
    return {
        'provinces': list(Province.objects.order_by('name').values('id', 'name')),
        'districts': list(District.objects.order_by('name').values('id', 'name', 'province_id')),
        'municipalities': list(Municipality.objects.order_by('name').values('id', 'name', 'district_id')),
    }


def vote(request):
    election = Election.objects.active().filter(level=LOCAL).first()
    voter = voter_from_cookie(request)
    current_vote = None
    if voter and election:
        current_vote = (Vote.objects.select_related('party', 'municipality__district')
                        .filter(voter=voter, election=election).first())

    data = request.POST if request.method == 'POST' else None
    initial = {'party': current_vote.party_id} if current_vote else None
    # A returning voter only picks a party; their home area and age stay as first given.
    form = (PartyForm if voter else VoteForm)(data, initial=initial, election=election)

    status = 200
    if request.method == 'POST' and election is not None and form.is_valid():
        try:
            if election.voting_open and not allow_vote(request, CHANGE_VOTE if voter else NEW_VOTE):
                status = 429
                raise ValidationError('Too many votes have come from your internet connection in the past hour. '
                                      'Please try again in an hour.')
            with transaction.atomic():
                if voter is None:
                    voter = Voter.objects.create(
                        municipality=form.cleaned_data['municipality'],
                        is_adult=form.cleaned_data['adult'],
                    )
                    is_new_voter = True
                else:
                    is_new_voter = False
                vote_obj, changed = cast_vote(voter, election, form.cleaned_data['party'])
        except ValidationError as error:
            form.add_error(None, error)
        else:
            forget_results(election)
            if is_new_voter:
                outcome = 'saved'
            else:
                outcome = 'changed' if changed else 'unchanged'
            # The results page thanks them, once.
            request.session['last_vote'] = {
                'place': vote_obj.municipality.name,
                'area': f'municipalities/{vote_obj.municipality_id}',
                'outcome': outcome,
            }
            response = redirect('index')
            if is_new_voter:
                remember_voter(request, response, voter)
            return response

    parties, other = parties_on_offer(election)
    return render(request, 'voting/vote.html', {
        'election': election,
        'form': form,
        'voter': voter,
        'current_vote': current_vote,
        'parties': parties,
        'other': other,
        'choices': [*parties, other] if other else parties,
        'national_only': is_national_list(parties),
        'show_search': len(parties) > 10,
        'places': places() if voter is None else None,
    }, status=status)


@require_safe
def results(request):
    """Live results for the map's information board (/api/results/)."""
    election = Election.objects.active().filter(level=LOCAL).first()
    response = JsonResponse(live_results(election, vote_first=must_vote_first(request, election)))
    response['Cache-Control'] = 'no-store'
    return response

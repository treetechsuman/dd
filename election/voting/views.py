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

# The browser keeps the anonymous voter id in a signed cookie, so the same phone can come
# back and change its vote. Signed means it can't be edited or made up; it is a convenience,
# not fraud protection (docs/spec.md, section 4).
VOTER_COOKIE = 'dd_voter'
VOTER_COOKIE_SALT = 'voting.voter'
VOTER_COOKIE_MAX_AGE = 5 * 365 * 24 * 60 * 60  # about five years, one election term


def places():
    """Every province, district and local unit (id and name only, about 40 KB), sent with the
    page so the three dropdowns work without loading boundary shapes."""
    return {
        'provinces': list(Province.objects.order_by('name').values('id', 'name')),
        'districts': list(District.objects.order_by('name').values('id', 'name', 'province_id')),
        'municipalities': list(Municipality.objects.order_by('name').values('id', 'name', 'district_id')),
    }


def voter_from_cookie(request):
    voter_id = request.get_signed_cookie(VOTER_COOKIE, default=None, salt=VOTER_COOKIE_SALT)
    if not voter_id:
        return None
    try:
        return Voter.objects.select_related('municipality__district').get(pk=voter_id)
    except (Voter.DoesNotExist, ValidationError, ValueError):
        return None


def remember_voter(request, response, voter):
    response.set_signed_cookie(
        VOTER_COOKIE, str(voter.pk), salt=VOTER_COOKIE_SALT, max_age=VOTER_COOKIE_MAX_AGE,
        httponly=True, samesite='Lax', secure=request.is_secure(),
    )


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
            request.session['last_vote'] = {
                'party': vote_obj.party.name,
                'symbol': vote_obj.party.symbol_name,
                'place': f'{vote_obj.municipality.name}, {vote_obj.municipality.district.name}',
                'area': f'municipalities/{vote_obj.municipality_id}',
                'election': election.name,
                'outcome': outcome,
            }
            response = redirect('vote_done')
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
    response = JsonResponse(live_results(Election.objects.active().filter(level=LOCAL).first()))
    response['Cache-Control'] = 'no-store'
    return response


def vote_done(request):
    last_vote = request.session.get('last_vote')
    if not last_vote:
        return redirect('vote')
    return render(request, 'voting/done.html', {'last_vote': last_vote})

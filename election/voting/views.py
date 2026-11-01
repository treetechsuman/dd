from django.core.exceptions import ValidationError
from django.db import transaction
from django.shortcuts import redirect, render

from address.models import District, Municipality, Province
from elections.models import LOCAL, Election
from voting.forms import VoteForm
from voting.models import Voter
from voting.services import cast_vote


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
    form = VoteForm(request.POST if request.method == 'POST' else None, election=election)

    if request.method == 'POST' and election is not None and form.is_valid():
        try:
            with transaction.atomic():
                voter = Voter.objects.create(
                    municipality=form.cleaned_data['municipality'],
                    date_of_birth=form.cleaned_data['date_of_birth'],
                )
                cast = cast_vote(voter, election, form.cleaned_data['party'])
        except ValidationError as error:
            form.add_error(None, error)
        else:
            vote_obj, _ = cast
            request.session['last_vote'] = {
                'party': vote_obj.party.name,
                'symbol': vote_obj.party.symbol_name,
                'place': f'{vote_obj.municipality.name}, {vote_obj.municipality.district.name}',
                'election': election.name,
            }
            return redirect('vote_done')

    return render(request, 'voting/vote.html', {
        'election': election,
        'form': form,
        'parties': form.fields['party'].queryset,
        'places': places(),
    })


def vote_done(request):
    last_vote = request.session.get('last_vote')
    if not last_vote:
        return redirect('vote')
    return render(request, 'voting/done.html', {'last_vote': last_vote})

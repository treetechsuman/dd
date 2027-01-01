"""Who is looking: the anonymous voter remembered by this browser, and whether they may see the results."""
from django.core.exceptions import ValidationError

from voting.models import Vote, Voter

# The browser keeps the anonymous voter id in a signed cookie, so the same phone can come
# back and change its vote. Signed means it can't be edited or made up; it is a convenience,
# not fraud protection (docs/spec.md, section 4).
VOTER_COOKIE = 'dd_voter'
VOTER_COOKIE_SALT = 'voting.voter'
VOTER_COOKIE_MAX_AGE = 5 * 365 * 24 * 60 * 60  # about five years, one election term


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


def must_vote_first(request, election):
    """While voting is open, only people who have voted see the results, so the results can't
    sway a vote. When voting is closed nobody could vote to get in, so everyone may look."""
    if election is None or not election.voting_open:
        return False
    voter = voter_from_cookie(request)
    return voter is None or not Vote.objects.filter(voter=voter, election=election).exists()

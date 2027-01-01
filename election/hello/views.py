from django.http import HttpResponse
from django.shortcuts import render

from address.models import Municipality
from elections.models import LOCAL, Election
from elections.national import is_national_list, parties_on_offer


def home(request):
    election = Election.objects.active().filter(level=LOCAL).first()
    parties, other = parties_on_offer(election)
    context = {
        "election": election,
        "local_unit_count": Municipality.objects.count(),
        "party_count": len(parties),
        "has_other": other is not None,
        "national_only": is_national_list(parties),
    }
    return render(request, "hello/home.html", context)


def healthz(request):
    """For the server's health check: 200 when the database answers and has the address data."""
    if Municipality.objects.exists():
        return HttpResponse("ok", content_type="text/plain")
    return HttpResponse("no address data", status=503, content_type="text/plain")

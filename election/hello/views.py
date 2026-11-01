from django.shortcuts import render

from address.models import Municipality
from elections.models import LOCAL, Election
from party.models import Party


def home(request):
    election = Election.objects.active().filter(level=LOCAL).first()
    context = {
        "election": election,
        "local_unit_count": Municipality.objects.count(),
        "party_count": Party.objects.active().count(),
    }
    return render(request, "hello/home.html", context)

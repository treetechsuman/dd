from django.shortcuts import render

from address.models import Municipality
from elections.models import LOCAL, Election
from party.models import Party

# Sample menu for the landing page. Links to sections that aren't built yet point
# to placeholders on the page itself.
MENU = [
    {"name": "Home", "url": "#top"},
    {"name": "Vote", "url": "#vote"},
    {"name": "Results map", "url": "#map"},
    {"name": "Parties", "url": "#parties"},
    {"name": "About", "url": "#about"},
]


def home(request):
    election = Election.objects.active().filter(level=LOCAL).first()
    context = {
        "menu": MENU,
        "election": election,
        "local_unit_count": Municipality.objects.count(),
        "party_count": Party.objects.active().count(),
    }
    return render(request, "hello/home.html", context)

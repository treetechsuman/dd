"""The site menu, shared by every page that extends hello/site_base.html."""

SITE_MENU = [
    {"name": "Home", "url": "/"},
    {"name": "Vote", "url": "/vote/"},
    {"name": "Results map", "url": "/address/"},
    {"name": "Parties", "url": "/#parties"},
    {"name": "About", "url": "/#about"},
]


def site_menu(request):
    return {"site_menu": SITE_MENU}

from django.shortcuts import render

LINKS = [
    {"name": "Address", "url": "/address/"},
    {"name": "Api", "url": "/api/"},
    {"name": "Admin", "url": "/admin/"},
]


def home(request):
    return render(request, "hello/home.html", {"links": LINKS})

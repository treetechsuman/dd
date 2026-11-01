from django.urls import include, path
from rest_framework import routers

from party import views

# SimpleRouter (no API root page), so this sits alongside myapi's router under /api/.
router = routers.SimpleRouter()
router.register('parties', views.PartyViewSet)

urlpatterns = [
    path('', include(router.urls)),
]

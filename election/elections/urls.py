from django.urls import include, path
from rest_framework import routers

from elections import views

# SimpleRouter (no API root page), so this sits alongside myapi's router under /api/.
router = routers.SimpleRouter()
router.register('elections', views.ElectionViewSet)

urlpatterns = [
    path('', include(router.urls)),
]

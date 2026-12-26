from django.conf import settings
from django.urls import include, path
from rest_framework import routers
from . import views

router = routers.DefaultRouter()
router.register('provinces', views.ProvinceViewSet)
router.register('districts', views.DistrictViewSet)
router.register('municipalities',views.MunicipalityViewSet)

# Wire up our API using automatic URL routing.
urlpatterns = [
    path('', include(router.urls)),
]

# The API's own sign-in page follows the admin switch, so a server has no public sign-in page.
if settings.ADMIN_ENABLED:
    urlpatterns.append(path('api-auth/', include('rest_framework.urls', namespace='rest_framework')))

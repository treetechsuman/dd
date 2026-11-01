
from django.contrib import admin
from django.urls import include,path

urlpatterns = [
    path('', include('hello.urls')),
    path('address/', include('address.urls')),
    path('vote/', include('voting.urls')),
    path('api/', include('myapi.urls')),
    path('api/', include('party.urls')),
    path('api/', include('elections.urls')),
    path('admin/', admin.site.urls),
]

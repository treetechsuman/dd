from django.urls import path

from voting import views

urlpatterns = [
    path('', views.vote, name='vote'),
]

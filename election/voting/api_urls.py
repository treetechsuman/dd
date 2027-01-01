from django.urls import path

from voting import views

urlpatterns = [
    path('results/', views.results, name='results'),
]

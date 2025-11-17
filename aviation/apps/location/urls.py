from django.urls import path
from aviation.apps.location import views

urlpatterns = [
    path('lookup/', views.LookupLocation.as_view(), name='lookup-location'),
    path('create/', views.CreateLocation.as_view(), name='create-location'),
    path('region/lookup/', views.LookupRegion.as_view(), name='lookup-region'),
    path('municipality/lookup/', views.MunicipalityForRegion.as_view(), name='lookup-municipalities'),
]

from django.urls import path
from aviation.apps.vehicles import views

urlpatterns = [
    path('aircraft/', views.aircraft_list,
        name='aircraft-list'),
    path('new/', views.aircraft_edit,
        name='aircraft-add'),
    path('<int:pk>/edit/', views.aircraft_edit,
        name='aircraft-edit'),
    path('<int:pk>/', views.aircraft_detail,
        name='aircraft-detail', kwargs={'category_slug': 'aircraft'}),
    path('aircraft/delete/<int:pk>/', views.aircraft_delete,
        name='aircraft-delete'),
]

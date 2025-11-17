from django.urls import path
from aviation.apps.trip import views

urlpatterns = [
    path('', views.list_trips,
        name='trip-list'),
    path('new/', views.Add.as_view(),
        name='trip-add'),
    path('<int:pk>/', views.Detail.as_view(),
        name='trip-detail'),
    path('<int:pk>/edit/', views.Edit.as_view(),
        name='trip-edit'),
    path('<int:pk>/delete/', views.Delete.as_view(),
        name='trip-delete'),
    path('<int:pk>/expenses/', views.Expenses.as_view(),
        name='trip-expenses'),
    path('<int:pk>/charges/', views.Charges.as_view(),
        name='trip-charges'),
]

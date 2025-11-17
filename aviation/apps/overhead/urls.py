from django.urls import path
from aviation.apps.overhead import views

urlpatterns = [
    path('', views.overhead_list_view,
        name='overhead-list'),
    path('new/', views.overhead_edit,
        name='overhead-add', kwargs={'category_slug': 'overhead'}),
    path('<int:pk>/edit/', views.overhead_edit,
        name='overhead-edit'),
    path('<int:pk>/', views.overhead_detail,
        name='overhead-detail', kwargs={'category_slug': 'overhead'}),
    path('<int:pk>/delete/', views.overhead_delete,
        name='overhead-delete'),
]

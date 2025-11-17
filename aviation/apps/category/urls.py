from django.urls import include, path
from aviation.apps.category import views

urlpatterns = [
    path('', views.category_list, name='category-list'),
    path('new/', views.category_edit, name='category-new'),
    path('<int:pk>/edit/', views.category_edit, name='category-edit'),
    path('<int:pk>/delete/', views.category_delete, name='category-delete'),
]

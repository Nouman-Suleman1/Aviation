from django.urls import include, path
from aviation.apps.lessees import views

lessee_patterns = [
    path('edit/', views.edit_lessee, name='lessee-edit'),
    path('delete/', views.delete_lessee, name='lessee-delete'),
]

urlpatterns = [
    path('', views.lessee_list, name='lessee-list'),
    path('new/', views.edit_lessee, name='lessee-new'),
    path('<int:pk>/', include(lessee_patterns)),
]

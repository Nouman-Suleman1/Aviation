from django.urls import include, path
from aviation.apps.companies import views

company_patterns = [
    path('edit/', views.Edit.as_view(), name='companies-edit-company'),
]

urlpatterns = [
    path('new/', views.Add.as_view(), name='companies-add-company'),
    path('list/', views.company_list, name='companies-list'),
    path('<int:pk>/', include(company_patterns)),
]

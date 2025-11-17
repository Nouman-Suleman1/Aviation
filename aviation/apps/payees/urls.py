from django.urls import path
from aviation.apps.payees import views

urlpatterns = [
    path('', views.list_payees,
        name='payee-search'),
    path('rename/', views.rename_payee,
        name='payee-rename'),
]

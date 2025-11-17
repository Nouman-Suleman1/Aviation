from django.urls import path
from aviation.apps.subscriptions import views

urlpatterns = [
    path('', views.Detail.as_view(), name='subscription-detail'),
]

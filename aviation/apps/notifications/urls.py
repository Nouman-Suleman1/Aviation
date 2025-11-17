from django.urls import path
from aviation.apps.notifications import views

urlpatterns = [
    path('', views.notifications, name='notifications'),
    path('url/<int:pk>/', views.notification_url, name='notification-url'),
]

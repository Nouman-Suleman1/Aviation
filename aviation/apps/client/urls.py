from django.urls import path
from django.contrib.auth.decorators import login_required
from aviation.apps.client import views

urlpatterns = [
    path('register-client/', views.register_client, name='register-client'),
    path('create-client/', login_required(views.CreateClient.as_view()), name='client-signup'),
    path('session-login/', views.SessionLogin.as_view(), name='client-session-login'),
]

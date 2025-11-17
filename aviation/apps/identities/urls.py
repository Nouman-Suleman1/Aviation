from django.urls import path as url, re_path
from aviation.apps.identities import views, forms
from django.contrib.auth import views as auth_views
from django.contrib.auth.views import LogoutView
from .views import password_reset_confirm

urlpatterns = [
    url('login/', views.login, {'template_name': 'identities/login.html'}, name='identity-login'),
    url('logout', views.logout, name='identity-logout'),
    url('password/reset/', views.AwarnysPasswordResetView.as_view(), {'password_reset_form': forms.PasswordResetForm},
        name='password-reset'),
    url('password/reset/done/', auth_views.PasswordChangeDoneView.as_view(), name='password_reset_done'),

    # name must use underscores to play nicely with Django auth
    url('password/reset/complete/', auth_views.PasswordResetCompleteView.as_view(), name="password-reset-complete"),
    re_path(r'^password/reset/(?P<uidb64>[0-9A-Za-z]+)-(?P<token>.+)/$', password_reset_confirm, name='password-reset-confirm'),
    
    url('client/', views.Client.as_view(), name='choose-client'),
]

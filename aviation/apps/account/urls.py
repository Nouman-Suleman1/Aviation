from django.urls import path, re_path
from aviation.apps.account import views

CLIENT_SLUG_REGEX = r"[-_\w]+"


urlpatterns = [
    re_path(r'^claim/(?P<hash>[a-f0-9]{20})/$', views.claim_profile, name='claim-profile'),
    path('register/', views.register, name='register'),
    path('account-disabled/', views.AccountDisabledView.as_view(), name='account-disabled'),
    re_path(r'^switch-client/(?P<slug>' + CLIENT_SLUG_REGEX + ')/$', views.switch_client, name='switch-client'),
]

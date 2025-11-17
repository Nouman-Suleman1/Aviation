from django.urls import include, path, re_path
from rest_framework_simplejwt.views import token_obtain_pair, token_refresh, token_verify
from .resources import (
    identities,
    payees,
    register,
    services,
    tables
)

# AVIATION APIs

urlpatterns = [
    # Registration API
    path('register/', register.Registration.as_view({'post': 'register'}), name='api-register-client'),

    # Service Levels API
    path('services/', services.ServiceLevels.as_view({'get': 'list'}), name='api-service-levels'),

    re_path(r'', include('aviation.api.v1_2.urls')),

    re_path(r'^api-token-auth/', token_obtain_pair, name='api-token-auth'),
    re_path(r'^api-token-refresh/', token_refresh, name='api-token-refresh'),
    re_path(r'^api-token-verify/', token_verify, name='api-token-verify'),

    # Identity API
    path('identity/', identities.Identity.as_view({'get': 'retrieve', 'patch': 'partial_update'}), name='api-identity'),
    path('identity/password/', identities.UpdatePassword.as_view({'post': 'change_password'}), name='api-identity-password'),
    path('identity/profiles/', identities.ClientProfiles.as_view({'get': 'list'}), name='api-identity-profiles'),

    path('identity/forgot-password/', identities.ForgotPassword.as_view({'post': 'forgot_password'}),
        name='api-identity-forgot-password'),

    # payee
    path('payee/', payees.Payees.as_view({'get': 'list'}), name='api-payee'),

    # All together now
    path('tables/', tables.Table.as_view({'get': 'list'}))
]

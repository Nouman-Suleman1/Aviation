from django.urls import path
from aviation.apps.marketing import views
from aviation.apps.identities import views as identities_views

urlpatterns = [
    path('', identities_views.login, {'template_name': 'identities/login.html'}, name='homepage'),
    path('tour/', views.static_page, {'template_name': 'marketing/tour.html'}, name='marketing-tour'),
    path('contact/', views.contact_page, name='marketing-contact'),
    path('contact/thanks/', views.contact_page, {'thanks': True}, name='marketing-contact-thanks'),
    path('terms-of-service/', views.static_page, {'template_name': 'marketing/terms_of_service.html', 'logged_in_can_view': True},
        name='marketing-tos'),
    path('privacy/', views.static_page, {'template_name': 'marketing/privacy.html', 'logged_in_can_view': True},
        name='marketing-privacy'),
    path('security/', views.static_page, {'template_name': 'marketing/security.html', 'logged_in_can_view': True},
        name='marketing-security'),
    path('help/', views.static_page, {'template_name': 'marketing/help.html', 'logged_in_can_view': True},
        name='marketing-help'),
    path('sign-up/', views.marketing_register_client, {'template_name': 'marketing/sign-up.html'}, name='marketing-signup'),
    path('welcome/', views.static_client_page, {'template_name': 'marketing/welcome.html'}, name='marketing-welcome'),
]

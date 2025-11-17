from django.urls import path
from aviation.apps.dashboard.views import dashboard_view, set_time_zone

urlpatterns = [
    path('', dashboard_view, name='dashboard-dashboard'),
    path('expenses/', dashboard_view, {'panel': 'expenses'}, name='dashboard-expenses'),
    path('bills/', dashboard_view, {'panel': 'bills'}, name='dashboard-bills'),
    path('invoices/', dashboard_view, {'panel': 'invoices'}, name='dashboard-invoices'),
    path('trips/', dashboard_view, {'panel': 'trips'}, name='dashboard-trips'),
    path('review/', dashboard_view, {'panel': 'review'}, name='dashboard-review'),
    path('set-time-zone/', set_time_zone, name="set-time-zone"),
]
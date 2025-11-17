from django.urls import path
from aviation.apps.core.views import refresh_activities, ping, get_trip_code, memorized_exists, replace_memorized, rename_memorized, delete_memorized

urlpatterns = [
    path('refresh-activities/<str:app>/<str:model>/<int:pk>/', refresh_activities, name='refresh_activities'),
    path('ping/', ping, name='ping'),
    path('trip-code/', get_trip_code, name='get_trip_code'),
    path('expenses/memorized-exists/', memorized_exists, name='memorized-exists'),
    path('expenses/replace-memorized/', replace_memorized, name='replace-memorized'),
    path('expenses/rename-memorized/', rename_memorized, name='rename-memorized'),
    path('expenses/delete-memorized/', delete_memorized, name='delete-memorized'),
]
from django.urls import re_path
from .views import thumbnail


urlpatterns = [
    re_path('<path:path>/', thumbnail, name='thumbnail'),
]

from django.urls import path
from aviation.apps.discussions import views

urlpatterns = [
    path('add/<int:ctype>/<int:pk>/',
        views.Add.as_view(), name='discussion-add'),
    path('<int:pk>/', views.Complete.as_view(),
        name='discussion-complete'),
]

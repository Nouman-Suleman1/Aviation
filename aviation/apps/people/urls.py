from django.urls import path, re_path
from aviation.apps.people import views
from aviation.apps.account import views as account_views

urlpatterns = [
    path('list/', views.ProfileList.as_view(),
        name='profile-list'),
    path('<int:pk>/resend-invitation/', account_views.resend_invitation,
        name='resend-invitation'),
    path('new/', views.ProfileAdd.as_view(),
        name='client-profile-add'),
    path('edit/', views.SelfProfileEdit.as_view(),
        name='client-self-profile-edit'),
    path('<int:pk>/edit/', views.ProfileEdit.as_view(),
        name='client-profile-edit'),
    path('avatar/upload/', views.ProfileAvatarUpload.as_view(),
        name='client-profile-avatar-edit'),
    path('<int:pk>/avatar/upload/', views.ProfileAvatarUpload.as_view(),
        name='client-profile-avatar-edit'),
    re_path(r'^external/(?P<pk>\d+)/edit/', views.EditExternalProfile.as_view(),
        name='billinginfo-edit-person'),
]

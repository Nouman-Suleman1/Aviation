from django.urls import include, path, re_path
from aviation.apps.expenses import views

expense_patterns = [
    path('', views.Detail.as_view(), name='expense-detail'),
    path('edit/', views.Edit.as_view(), name='expense-edit'),
    # routes to 'new' expense with form prepopulated from memorized expense
    path('memorized-new/', views.AddFromMemorized.as_view(), name='expense-memorized'),
    path('delete/', views.Delete.as_view(), name='expense-delete'),
    path('mark-paid/', views.MarkAsPaid.as_view(),
        name='expense-mark-as-paid'),
]

urlpatterns = [
    path('', views.List.as_view(), name='expenses'),

    path('new/', views.Add.as_view(), name='expense-create'),

    path('<int:pk>/', include(expense_patterns)),

    path('_payee_lookup/', views.PayeeLookup.as_view(),
        name='expense-payee-lookup'),
    re_path(r'^trips/(?P<year>\d{4})/$',
        views.trip_list,
        name='expense-trip-list'),
    path('trips/',
        views.trip_list,
        name='expense-trip-list'),
    path('aircraft/',
        views.aircraft_list,
        name='expense-aircraft-list'),
    path('overhead/',
        views.overhead_list,
        name='expense-overhead-list'),

    # memorized routes
    path('memorized/', views.MemorizedList, name='memorized-list'),
    path('memorize', views.Memorize.as_view(), name='expense-memorize'),
]

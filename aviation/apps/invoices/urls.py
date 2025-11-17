from django.urls import include, path, re_path
from aviation.apps.invoices import views

external_entity_patterns = [
    path('new/', views.BillingInfoAdd.as_view(),
        name='invoice-entity-add'),
]

urlpatterns = [
    path('', views.List.as_view(),
        name='invoice-list'),
    path('new/', views.Add.as_view(),
        name='invoice-add'),
    path('<int:number>/',
        views.Detail.as_view(),
        name='invoice-detail'),
    path('<int:number>/send/', views.Send.as_view(),
        name='invoice-send'),
    path('<int:number>/edit/', views.Edit.as_view(),
        name='invoice-edit'),
    path('<int:number>/collection/', views.Collection.as_view(),
        name='invoice-collection'),
    path('<int:number>/delete/', views.Delete.as_view(),
        name='invoice-delete'),
    path('<int:number>/void/', views.Void.as_view(),
        name='invoice-void'),
    path('invoice/<int:number>/<str:view_key>/', views.public_invoice, name='public_invoice_view'),
    path('external-entity/', include(external_entity_patterns)),
    re_path(r'^external/(?P<pk>\d+)/edit/', views.EditExternalCompany.as_view(),
        name='billinginfo-edit-company'),
]

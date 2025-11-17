from django.urls import path, re_path

from .resources import (
    accounts,
    attachments,
    categories,
    discussions,
    enterprise,
    expenses,
    invoices,
    people,
    review,
    vehicles,
    overhead
)

urlpatterns = [
    # Expenses API
    path('expenses/',
        expenses.Expenses.as_view({'get': 'list',
                                   'post': 'create'}),
        name='api-expenses'),
    # url(r'^expenses/(?P<pk>[\d]+)',
    path('expenses/<int:pk>/',
        expenses.Expenses.as_view({'get': 'retrieve',
                                   'patch': 'partial_update'}),
        name='api-expenses-detail'),
    path('expenses/<int:pk>/submit/',
        expenses.Expenses.as_view({'post': 'submit'}),
        name='api-expenses-submit'),
    path('expenses/<int:pk>/post/',
        expenses.Expenses.as_view({'post': 'post'}),
        name='api-expenses-post'),
    path('expenses/<int:pk>/discussions/',
        expenses.Expenses.as_view({'post': 'discussions'}),
        name='api-expenses-discussions'),

    # Expense Line Items API
    path('lineitems/',
        expenses.LineItemViewSet.as_view({'get': 'list'}),
        name='api-lineitems'),

    # Discussions API
    path('discussions/<int:pk>/complete/',
        discussions.DiscussionViewSet.as_view({'post': 'resolve'}),
        name='api-discussion-complete'),
    path('discussions/<int:pk>/clear/',
        discussions.DiscussionViewSet.as_view({'post': 'resolve'}),
        name='api-discussion-clear'),

    # Invoices API
    path('invoices/',
        invoices.Invoices.as_view({'get': 'list',
                                   'post': 'create'}),
        name='api-invoices'),
    path('invoices/<int:pk>/',
        invoices.Invoices.as_view({'get': 'retrieve',
                                   'patch': 'partial_update'}),
        name='api-invoices-detail'),
    path('invoices/<int:pk>/preview/',
        invoices.Invoices.as_view({'get': 'preview'}),
        name='api-invoices-preview'),
    path('invoices/<int:pk>/send/',
        invoices.Invoices.as_view({'post': 'send'}),
        name='api-invoices-send'),
    path('invoices/<int:pk>/void/',
        invoices.Invoices.as_view({'post': 'void'}),
        name='api-invoices-void'),
    path('invoices/<int:pk>/collection/',
        invoices.Invoices.as_view({'post': 'collection'}),
        name='api-invoices-collection'),

    # Attachments API
    path('attachments/<int:pk>/',
        attachments.Attachments.as_view({'delete': 'destroy'}),
        name='api-attachments-delete'),

    # Vehicles API
    path('aircraft/',
        vehicles.Aircraft.as_view({'get': 'list'}),
        name='api-aircraft'),

    # Overhead API
    path('overhead/',
        overhead.Overhead.as_view({'get': 'list'}),
        name='api-overhead'),

    # Categories API
    path('categories/',
        categories.Category.as_view({'get': 'list'}),
        name='api-category'),

    # Company API
    path('companies/',
        enterprise.Company.as_view({'get': 'list'}),
        name='api-company'),

    # Billing API
    path('billing/',
        enterprise.BillingInfo.as_view({'get': 'list',
                                        'post': 'create'}),
        name='api-billing'),
    path('billing/<int:pk>/',
        enterprise.BillingInfo.as_view({'get': 'retrieve',
                                        'patch': 'partial_update'}),
        name='api-billing-detail'),

    # People API
    path('profiles/', people.client_profile_view, name='api-client-profile-list'),
    path('profile/<int:pk>/', people.client_profile_view, name='api-client-profile'),

    # Accounts API
    path('accounts/',
        accounts.Accounts.as_view({'get': 'list'}),
        name='api-accounts-list'),
    re_path(r'^accounts/(?P<type_slug>[\w-]+)/$',
        accounts.Accounts.as_view({'get': 'list'}),
        name='api-accounts-type-list'),

    # Executive Reviewer API
    path('review/',
        review.ExecReviewList.as_view({'get': 'list'}),
        name='api-review-list'),
    path('review/<int:pk>/approve/',
        review.ExecReviewAction.as_view({'post': 'approve'}),
        name='api-review-approve'),
    path('review/<int:pk>/unapprove/',
        review.ExecReviewAction.as_view({'post': 'unapprove'}),
        name='api-review-unapprove'),
]

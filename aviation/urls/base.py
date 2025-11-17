from django.urls import include, path as url, re_path
from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static

admin.autodiscover()

urlpatterns = [
                  url('admin/doc/', include('django.contrib.admindocs.urls')),
                  re_path('admin/', admin.site.urls),
                  url('activity/', include('actstream.urls')),
                  url('', include('aviation.apps.core.urls')),
                  url('', include('aviation.apps.account.urls')),
                  url('', include('aviation.apps.client.urls')),
                  url('', include('aviation.apps.marketing.urls')),
                  url('dashboard/', include('aviation.apps.dashboard.urls')),
                  url('expenses/', include('aviation.apps.expenses.urls')),
                  url('identity/', include('aviation.apps.identities.urls')),
                  url('locations/', include('aviation.apps.location.urls')),
                  url('discussions/', include('aviation.apps.discussions.urls')),
                  url('track/aircraft/', include('aviation.apps.vehicles.urls')),
                  url('trip/', include('aviation.apps.trip.urls')),
                  url('overhead/', include('aviation.apps.overhead.urls')),
                  url('company/', include('aviation.apps.companies.urls')),
                  url('user/', include('aviation.apps.people.urls')),
                  url('category/', include('aviation.apps.category.urls')),
                  url('notifications/', include('aviation.apps.notifications.urls')),
                  url('invoices/', include('aviation.apps.invoices.urls')),
                  url('lessee/', include('aviation.apps.lessees.urls')),
                  url('payee/', include('aviation.apps.payees.urls')),
                  url('subscriptions/', include('aviation.apps.subscriptions.urls')),
                  url('thumbnails/', include('aviation.apps.thumbnails.urls')),

                  # v1.1 still valid TastyPie API
                  url('api/', include('aviation.api.v1_1.urls')),  # aviation v1.1 API (Tastypie)

                  # v1.2 API
                  re_path(r'^api/v1.2/', include('aviation.api.v1_2.urls')),  # DRF

                  # v2 API
                  url('api/v2/', include('aviation.api.v2.urls')),  # DRF
              ] + static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

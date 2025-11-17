from django.urls import include, path

from tastypie.api import Api

from aviation.api.v1_1.resources.dashboard import DashboardResource
from aviation.api.v1_1.resources.locations import LocationsResource
from aviation.api.v1_1.resources.trips import TripsResource

v1_1_api = Api(api_name='v1.1')
v1_1_api.register(DashboardResource())
v1_1_api.register(LocationsResource())
v1_1_api.register(TripsResource())

urlpatterns = [path('', include(v1_1_api.urls))]

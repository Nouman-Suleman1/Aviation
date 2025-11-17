from aviation.api.v1_1.resources.clients import ClientBaseResource
from aviation.api.v1_1.resources.core import JSONAPIResponse
from aviation.api.v1_1.resources.trips import TripsResource
from aviation.api.v1_2.serializers.expenses import ExpenseSerializer
from aviation.apps.dashboard import utils as dashboard_utils
from aviation.apps.authorization import tastypie_auth


class DashboardResource(ClientBaseResource):
    class Meta:
        resource_name = 'dashboard'
        object_class = None
        authentication = tastypie_auth.JWTTokenAuthentication()
        include_resource_uri = False
        expense_resource = None

    def dispatch_list(self, request, **kwargs):
        """
        GET /dashboard
        List of trips, expenses, and bills with an uncleared discussion
        directed at the current profile + unpaid bills.
        """
        self.is_authenticated(request)
        profile = request.user_profile

        ###### TRIPS ######
        # TrackedObject(trip) w/ directed_discussions for current user
        trips = dashboard_utils.get_trips(profile)
        # list of serialized trips
        trips_data = self.get_trips(request, trips)

        ###### EXPENSES ######
        # Transaction w/ uncleared directed discussions
        expenses = dashboard_utils.get_expenses(profile)
        # list of serialized expenses
        expense_data = self.get_expenses(request, expenses)

        data = {
            'trips': trips_data,
            'expenses': expense_data
        }

        return JSONAPIResponse(request, data)

    def get_trips(self, request, trips):
        # serialize trips and their directed discussions
        trips_resource = TripsResource()
        trips_data = []
        for trip in trips:
            data = self.dehydrate_obj(trip, trips_resource, request)
            self._append_discussions(data, trip)
            trips_data.append(data)
        return trips_data

    def get_expenses(self, request, expenses):
        # serialize expenses and their directed discussions
        expenses_data = []

        for expense in expenses:
            data = ExpenseSerializer(expense).data
            self._append_discussions(data, expense)
            expenses_data.append(data)
        return expenses_data

    def _append_discussions(self, data, obj):
        data['discussions'] = [d.serialize() for d in obj.directed_discussions]
        for discussion in data['discussions']:
            discussion['actionable'] = True
        return data

    def dehydrate_obj(self, obj, resource, request):
        bundle = resource\
            .build_bundle(obj=obj, request=request)
        return resource.full_dehydrate(bundle).data

    def dehydrate_queryset(self, queryset, resource, request, limit=None):
        """
        Converts QS into fully-populated JSON via Tastypie resources
        based on limit parameter.
        """
        return [resource
                .full_dehydrate(resource
                                .build_bundle(obj=expense, request=request))
                .data for expense in queryset[:limit]]

    def alter_list_data_to_serialize(self, request, data_dict):
        """
        Modifies data before serialization and JSON returned.
        Uses 'request.resource_name' to set base JSON key.
        IE, ExpenseResource = "expenses"
        or IdentityResource = "identity".
        """
        if isinstance(data_dict, dict):
            if 'meta' in data_dict:
                del(data_dict['meta'])
            if 'objects' in data_dict:
                data_dict[request.resource_name] = data_dict['objects']
                del(data_dict['objects'])
        return data_dict

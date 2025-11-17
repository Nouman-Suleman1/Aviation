from tastypie import fields
from tastypie.authorization import Authorization
from tastypie.resources import ModelResource

from aviation.apps.location import utils as location_utils
from aviation.apps.location.models import Location
from aviation.apps.authorization import tastypie_auth


class LocationsResource(ModelResource):
    # override name value with verbose_name attr on location model
    name = fields.CharField(attribute='verbose_name')

    class Meta:
        resource_name = 'locations'
        queryset = Location.objects.all()
        fields = ['id', 'name', 'main_code']
        authentication = tastypie_auth.JWTTokenAuthentication()
        authorization = Authorization()
        include_resource_uri = False
        ordering = ['name', 'main_code']
        allowed_methods = ['get', ]

    def get_object_list(self, request):

        qs = super(LocationsResource, self).get_object_list(request)\
            .select_related('municipality', 'region', 'region__country')\
            .exclude(municipality=None)\
            .filter(client__isnull=True)

        # @todo -- make this a client endpoint?
        # qs = qs.filter(
        #     Q(client__isnull=True) | Q(client=request.awarnys_client))

        terms = request.GET.get('term')
        if terms:
            for term in terms.lower().split():
                qs = qs.filter(search_field__contains=term)
        return qs

    def dehydrate(self, bundle):

        bundle.data['name'] = location_utils.process_location_value(bundle.obj)
        return bundle

    def alter_list_data_to_serialize(self, request, data_dict):
        """
        Modifies data before serialization and JSON returned.
        Uses 'request.resource_name' to set base JSON key.
        IE, LocationResource = "locations"
        or IdentityResource = "identity".
        """
        if isinstance(data_dict, dict):
            resource_name = LocationsResource().Meta.resource_name
            if 'meta' in data_dict:
                del(data_dict['meta'])
            if 'objects' in data_dict:
                data_dict[resource_name] = data_dict['objects']
                del(data_dict['objects'])
        return data_dict

    # def apply_filters(self, request, applicable_filters):
    #     """
    #     Leverage get_query to determine how to search on appropriate
    #     fields on the Location model.
    #     """
    #     locations = super(LocationsResource, self)\
    #         .apply_filters(request, applicable_filters)
    #     query = request.GET.get('q', None)

    #     if query:
    #         entry_query = self.get_query(query, ['id', 'name', 'main_code'])
    #         locations = locations.filter(entry_query).distinct()

    #     return locations

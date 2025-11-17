import json

from django.urls import path as url
from django.http import HttpResponse

from tastypie.exceptions import ImmediateHttpResponse
from tastypie.http import (
    HttpForbidden,
    HttpNotFound,
)
from tastypie.resources import ModelResource


class ClientBaseResource(ModelResource):
    """
    Resource used when interacting with API under a specific client,
    responsible for setting the client slug on the request.  All
    child resources leverage these methods.

    Note: This resource does not expose any API endpoints.
    """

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

    def prepend_urls(self):
        return [url(r"^(?P<resource_name>%s)/$" %
                    self._meta.resource_name,
                    self.wrap_view('dispatch_list'),
                    name="api_dispatch_list"),
                url(r"^(?P<resource_name>%s)/(?P<pk>\w[\w/-]*)/$" %
                    self._meta.resource_name,
                    self.wrap_view('dispatch_detail'),
                    name="api_dispatch_detail"),
                ]

    def json_response(self, data_dict, status_code):
        return HttpResponse(json.dumps(data_dict),
                            content_type='application/json',
                            status=status_code)

    def http_forbidden(self, request):
        return ImmediateHttpResponse(
            HttpForbidden('Forbidden access.'))

    def http_not_found(self, request):
        return self.create_response(request,
                                    {"error": "Requested resource not found."},
                                    response_class=HttpNotFound)

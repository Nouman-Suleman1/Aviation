"""
Services view mixins
"""

from django import http


class ServiceLevelInvoiceMixin(object):
    """
    Checks to make sure a user has invoicing on their ServiceLevel
    """
    def dispatch(self, request, *args, **kwargs):
        response = super(ServiceLevelInvoiceMixin, self).dispatch(request, *args, **kwargs)

        if not request.awarnys_service_level.has_invoicing:
            raise http.Http404()
        return response

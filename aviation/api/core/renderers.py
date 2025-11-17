"""
Custom API response renderers.

"""

from rest_framework import renderers
from rest_framework import status


class JSONRenderer(renderers.JSONRenderer):
    """
    Renders a JSON response, structured according to the Hapyn API
    documentation.

    """
    media_type = 'application/json'
    format = 'json'

    def render(self, data, media_type=None, renderer_context=None):
        """
        Renders the JSON response, using the given data and context.

        """
        return super(JSONRenderer, self).render(
                self._build_response_data(data, renderer_context), media_type,
                renderer_context)

    def _build_response_data(self, data, renderer_context=None):
        """
        Returns the response data that will be sent to the 'render' function,
        in the form of a Python object.

        """
        response = renderer_context['response']
        code = response.status_code
        view = renderer_context['view']

        if code == status.HTTP_204_NO_CONTENT:
            return
        if response.exception:
            message = response.data.get('detail', response.data)
        else:
            message = response.status_text

        response_data = dict(meta={
            'code': code,
            'message': message,
            'total_count': getattr(view, "object_count", None),
            'num_pages': getattr(view, "num_pages", None),
        })

        if code < status.HTTP_400_BAD_REQUEST:
            if isinstance(data, dict):
                results = data.get('results', None)
                if results is not None:
                    data = results
            response_data['data'] = data if isinstance(data, list) else [data]
        elif not response.exception:
            response_data['meta']['status'] = 'error'
            response_data['errors'] = data

        return response_data


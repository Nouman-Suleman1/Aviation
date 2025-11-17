from django.contrib.contenttypes.models import ContentType

from tastypie.authorization import Authorization

from aviation.api.v1_1.resources.clients import ClientBaseResource
from aviation.apps.authorization import tastypie_auth
from aviation.apps.discussions import (
    models,
    views as discussion_views,
)


class DiscussionResource(ClientBaseResource):
    """
    Handles "completing" and "clearing" discussions.

    Also an internal convenience resource for working with discussions.
    """
    class Meta:
        resource_name = 'discussions'
        object_class = models.Discussion
        authentication = tastypie_auth.JWTTokenAuthentication()
        authorization = Authorization()  # allow GET/PUT/POST/DELETE/PATCH
        include_resource_uri = False

    def add_comment_for_object(self, request, obj, text, **kwargs):
        """
        Used internally to API for adding comments to a discussion.
        NOTE: this method can likely be deprecated, and now begin to
        leverage "post_discussion" below to assure directed-discussions
        can be supported. - KT 07/29/13
        """
        # comment text and object content type
        ctype = ContentType.objects\
            .get_for_model(obj)
        kwargs['ctype'] = ctype.id
        kwargs['pk'] = obj.pk

        # mutable QueryDict object
        POST = request.POST.copy()
        POST.update({'comment': text})
        request.POST = POST

        add_view = discussion_views.Add(request=request, kwargs=kwargs)
        response = add_view.post(request, **kwargs)
        data = {}

        if response.status_code == 302:
            data['status'] = 'success'
        else:
            data['status'] = 'error'
        return data



from rest_framework import (
    mixins,
    viewsets,
)
from rest_framework.response import Response

from aviation.api.permissions import AwarnysClientPermissions
from aviation.api.v2.apilogger import APILoggingMixin
from aviation.apps.discussions import (
    models as discussion_models,
    forms as discussion_forms,
    utils as discussion_utils,
)


class DiscussionViewSet(APILoggingMixin,
                        mixins.UpdateModelMixin,
                        viewsets.GenericViewSet):
    """
    Endpoint for completing and clearing discussions.
    """
    model = discussion_models.Discussion
    permission_classes = (AwarnysClientPermissions, )

    def resolve(self, request, **kwargs):
        """
        Complete a To-Do or acknowledge discussion notification.
        """
        data = {}
        discussion = self.get_object()
        obj, errors = discussion_utils.complete_discussion(
            discussion, request.user_profile)
        if errors:
            status_code = 400
            data['status'] = 'error'
            if not obj.attached_to.is_collaborator(request.user_profile):
                data['message'] = \
                    "Profile is not a collaborator on this discussion."
            else:
                data['message'] = \
                    'Discussion did not have mention to this profile.'
        else:
            status_code = 200
            data['status'] = 'success'
            data['message'] = 'Discussion resolved.'
        return Response(data=data, status=status_code)

    def filter_queryset(self, queryset):
        return queryset.filter(profile__client=self.request.awarnys_client)

    def get_serializer_class(self):
        """No serialization is performed at present, this prevents error."""
        return None


def post_discussion(obj, profile, request_data, **kwargs):
    """
    Convenience method to create new discussion.

    Create Discussion (NOTE: v1_2 API currently Expense only!)
    -----------------
    POST /<resource_name>/<resource_pk>/discussion/
    i.e. "/expenses/25/discussion/"

    POST scenarios:

    1) New discussion
        <comment> | <directed comment>
    2) Reply
        <comment> | <directed comment>
        <parent_id>
    3) ToDo
        <directed comment>
        <date_due>
        [<parent_id>]  # if todo is a reply

    <comment> :: <text> *required*
    <directed comment> :: <comment> @{id:<profile_id>} <comment>
    <parent_id> :: <PK of another Discussion>
    <date_due> :: <date>
    """
    data = dict(
        comment=request_data.get("comment"),
        parent_id=request_data.get("parent_id"),
        date_due=request_data.get("date_due"),
    )

    # Require non-empty "comment" in POST body.
    if not data['comment']:
        json_data = {
            'status': 'error',
            'message': '"comment" is required to create a discussion.'
        }
        return (json_data, 400)

    form = discussion_forms.DiscussionForm(
        profile=profile,
        attached_to=obj,
        data=data,
    )
    if form.is_valid():
        obj = form.save()
        ancestor_id, is_reply = obj.get_ancestor_info()
        parent = obj.get_parent()
        parent_id = parent.pk if not parent.is_root() else None

        json_data = {
            'status': 'success',
            'id': obj.id,
            'parent_id': parent_id,
            'ancestor_id': ancestor_id,
            'is_reply': is_reply,
        }
        if data['date_due']:
            json_data['message'] = \
                "Discussion with due date posted successfully."
        else:
            json_data['message'] = "Discussion posted successfully."
        status_code = 201
    else:
        json_data = {
            'status': 'error',
            'message': form.errors
        }
        status_code = 404

    return (json_data, status_code)

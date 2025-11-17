

from rest_framework import (
    mixins,
    response,
    viewsets,
)

from aviation.apps.discussions.models import Discussion
from ..serializers import review
from aviation.apps.core.models import SystemComment
from aviation.apps.execreview import utils as execreview_utils
from aviation.api.permissions import AwarnysClientPermissions
from aviation.api.v2.apilogger import APILoggingMixin
from aviation.apps.discussions import (
    models as discussion_models,
    utils as discussion_utils
)


class ExecReviewList(APILoggingMixin,
                     mixins.ListModelMixin,
                     viewsets.GenericViewSet):
    """
    List expenses for executive review for the current
    user profile
    """
    permission_classes = (AwarnysClientPermissions,)

    def list(self, *args, **kwargs):
        """
        Returns list of review items pending executive review
        by the current profile.
        """
        review_qs = (execreview_utils
                     .get_review_queryset(self.request.user_profile))
        serialized = review.ExecReviewSerializer(
            review_qs,
            many=True,
            context={'profile': self.request.user_profile},
        )
        return response.Response(serialized.data)


class ExecReviewAction(APILoggingMixin,
                       mixins.UpdateModelMixin,
                       viewsets.GenericViewSet):
    """
    List expenses for executive review for the current
    user profile
    """
    model = discussion_models.Discussion
    permission_classes = (AwarnysClientPermissions, )
    object_permission = 'edit'
    queryset = Discussion.objects.all()

    def approve(self, request, *args, **kwargs):
        """
        Approve an item.
        """
        data = {}
        discussion = self.get_object()
        if (discussion.system_comment ==
                SystemComment.EXECUTIVE_REVIEW_REQUESTED[0]):
            if not bool(discussion.date_completed):
                mentions = discussion.mentions.all()
                try:
                    mention = mentions.get(profile=request.user_profile)
                except discussion_models.Mention.DoesNotExist:
                    status_code = 400
                    data['status'] = 'error'
                    data['message'] = 'Profile cannot approve'
                else:
                    discussion_utils.approve_discussion(discussion,
                                                        request.user_profile,
                                                        mentions)
                    status_code = 200

                    # get the updated Mention for serialization
                    mention = discussion_models.Mention.objects.get(
                        pk=mention.pk)
                    data = review.ExecReviewSerializer(
                        mention,
                        context={'profile': request.user_profile}
                    ).data
            else:
                status_code = 400
                data['status'] = 'error'
                data['message'] = 'Already approved'
        else:
            status_code = 400
            data['status'] = 'error'
            data['message'] = 'Invalid discussion type'

        return response.Response(data=data, status=status_code)

    def unapprove(self, request, *args, **kwargs):
        """
        Unapprove an item.
        """
        data = {}
        discussion = self.get_object()
        if (discussion.system_comment ==
                SystemComment.EXECUTIVE_REVIEW_REQUESTED[0]):
            if bool(discussion.date_completed):
                mentions = discussion.mentions.all()
                try:
                    mention = mentions.get(profile=request.user_profile)
                except discussion_models.Mention.DoesNotExist:
                    status_code = 400
                    data['status'] = 'error'
                    data['message'] = 'Profile cannot unapprove'
                else:
                    discussion_utils.unapprove_discussion(discussion,
                                                          mentions=mentions)
                    status_code = 200

                    # get the updated Mention for serialization
                    mention = discussion_models.Mention.objects.get(
                        pk=mention.pk)
                    data = review.ExecReviewSerializer(
                        mention,
                        context={'profile': request.user_profile}).data
            else:
                status_code = 400
                data['status'] = 'error'
                data['message'] = 'Not yet approved'
        else:
            status_code = 400
            data['status'] = 'error'
            data['message'] = 'Invalid discussion type'

        return response.Response(data=data, status=status_code)

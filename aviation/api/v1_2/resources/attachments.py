from rest_framework import (
    mixins,
    viewsets,
)

from ..serializers import attachments
from aviation.api.permissions import AwarnysClientPermissions
from aviation.api.v2.apilogger import APILoggingMixin
from aviation.apps.attachmentsform.models import Attachment


class Attachments(APILoggingMixin,
                  mixins.DestroyModelMixin,
                  viewsets.GenericViewSet):
    """
    Attachment endpoints.

    NOTE: Currently only supports attachment deletion.
    """
    model = Attachment
    permission_classes = (AwarnysClientPermissions, )
    serializer_class = attachments.AttachmentSerializer

    def destroy(self, request, *args, **kwargs):
        """
        Delete attachment.
        """
        return super(Attachments, self).destroy(request, *args, **kwargs)

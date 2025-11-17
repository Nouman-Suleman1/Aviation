from rest_framework import fields

from aviation.apps.overhead.utils import OverheadInfo
from aviation.api.core.serializers import BaseModelSerializer
from aviation.apps.track import models as track_models


class OverheadSerializer(BaseModelSerializer):
    """
    Overhead serialization.
    """
    title = fields.SerializerMethodField('get_title')

    class Meta:
        depth = 1
        model = track_models.TrackedObject
        fields = ('id', 'title')

    def get_title(self, obj):
        return str(OverheadInfo(obj))

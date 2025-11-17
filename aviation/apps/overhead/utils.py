# utils.py

from aviation.apps.core.utils import Info
from aviation.apps.track import models
from aviation.apps.track.utils import TrackedObjectInfoMixin


class OverheadInfo(Info, TrackedObjectInfoMixin):
    """
    Overhead info tag class.
    """

    url_key = 'overhead-%s'

    @staticmethod
    def match(obj):
        return isinstance(obj, models.TrackedObject) and \
               obj.category.slug == 'overhead'

    def detail_url(self):
        return self.construct_url('detail')

    def edit_url(self):
        return self.construct_url('edit')

    def delete_url(self):
        return self.construct_url('delete')

    def serialize(self):
        return {
            'id': self.obj.pk,
            'title': str(self)
        }

    def can_delete(self):
        """
        Returns ``True`` if this overhead can be deleted.
        """
        if not super(OverheadInfo, self).can_delete():
            return False

        if self.obj.associated_lineitems():
            return False

        # Find any events which use this overhead
        overhead_used = models.TrackedObject.objects.filter(asset_used=self.obj)

        return not overhead_used

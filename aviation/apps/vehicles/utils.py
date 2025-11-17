# utils.py

from aviation.apps.core.utils import Info
from aviation.apps.track import models
from aviation.apps.track.utils import TrackedObjectInfoMixin


class AircraftInfo(Info, TrackedObjectInfoMixin):
    """
    Aircraft info tag class.
    """

    url_key = 'aircraft-%s'

    @staticmethod
    def match(obj):
        return isinstance(obj, models.TrackedObject) and \
            obj.category.slug == 'aircraft'

    def __unicode__(self):
        """
        Used instead of the models ``__unicode__`` method.
        """
        bits = []
        if self.obj.tail_number:
            bits.append('%s' % self.obj.tail_number)
        if self.obj.model:
            bits.append('(%s)' % self.obj.model)
        return ' '.join(bits)

    def __str__(self):
        """
        Used instead of the models ``__unicode__`` method.
        """
        bits = []
        if self.obj.tail_number:
            bits.append('%s' % self.obj.tail_number)
        if self.obj.model:
            bits.append('(%s)' % self.obj.model)
        return ' '.join(bits)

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
        Returns ``True`` if this aircraft can be deleted.
        """
        if not super(AircraftInfo, self).can_delete():
            return False

        if self.obj.associated_lineitems():
            return False

        # Find any events which use this aircraft
        asset_used = models.TrackedObject.objects.filter(asset_used=self.obj)

        return not asset_used


def aircraft_choices(client):
    all_aircraft = (models.TrackedObject.objects
                    .for_client(client)
                    .active()
                    .filter(category__slug='aircraft')
                    .order_by('make', 'model', 'tail_number')
                    .select_related('category')
                    )

    aircraft_choices = []
    for aircraft in all_aircraft:
        title = str(AircraftInfo(aircraft))
        aircraft_choices.append((aircraft.pk, title))

    return aircraft_choices, all_aircraft

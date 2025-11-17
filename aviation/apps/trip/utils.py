"""
Utility functions for the trip app.
"""
from decimal import Decimal

from django.urls import reverse
from django.db.models.query import Q
from django.db.models import Min
from django.utils.safestring import mark_safe

from aviation.apps.invoices.models import UsageCharge
from aviation.apps.vehicles import utils as vehicle_utils
from aviation.apps.core.utils import Info, info as info_library
from aviation.apps.discussions.models import Discussion
from aviation.apps.financial import models as financial_models
from aviation.apps.track import models
from aviation.apps.track.utils import TrackedObjectInfoMixin
from aviation.apps.core.utils import date_format


def get_all_trips(user_profile, limit=None, start_date=None, end_date=None, before_id=None):
    """
    Get all trips.
    """
    if start_date is None and end_date is None:
        trips = models.TrackedObject.objects\
                .for_client(user_profile.client)\
                .active()\
                .filter(category__slug='trip')\
                .order_by('-start_date', 'code')

    elif start_date is not None and end_date is None:
        trips = models.TrackedObject.objects \
            .for_client(user_profile.client) \
            .active() \
            .filter(category__slug='trip') \
            .filter(start_date__gte=start_date) \
            .order_by('-start_date', 'code')

    elif start_date is None and end_date is not None:
        trips = models.TrackedObject.objects \
            .for_client(user_profile.client) \
            .active() \
            .filter(category__slug='trip') \
            .filter(end_date__lte=end_date) \
            .order_by('-start_date', 'code')

    else:
        trips = models.TrackedObject.objects \
            .for_client(user_profile.client) \
            .active() \
            .filter(category__slug='trip') \
            .filter(start_date__gte=start_date) \
            .filter(end_date__lte=end_date) \
            .order_by('-start_date', 'code')

    if before_id is not None:
        trips = trips.filter(id__lt=int(before_id))

    querysets = {
        'recent': trips,
    }

    if limit:
        for key, queryset in list(querysets.items()):
            querysets[key] = (
                queryset[:limit]
                .annotate(first_leg_start_date=Min('start_date'))
                .select_related('category')
            )
            querysets['{0}_total'.format(key)] = queryset.count()

    return querysets


def get_trip_detail_for_profile(user_profile, pk, filter_data=None):
    trip = (models.TrackedObject.objects
            .for_client(user_profile.client)
            .get(category__slug='trip', pk=pk)
            )
    return trip


def split_passengers(passengers):
    """
    Common method for separating individual passengers in a string.
    Non-client passenger names are separated by carriage-return newline.
    """
    assert(type(passengers) == str or type(passengers) == str)
    return passengers.split('\r\n')


class TripInfo(Info, TrackedObjectInfoMixin):
    """
    A composition class providing access to functions (and urls)
    related to a trip.
    """
    url_key = 'trip-%s'

    @staticmethod
    def match(obj):
        return isinstance(obj, models.TrackedObject) and \
            obj.category.slug == 'trip'

    def __init__(self, *args, **kwargs):
        super(TripInfo, self).__init__(*args, **kwargs)
        # Gotcha: self.obj.children returns all top-level tracked objects if
        # the current object doesn't have a primary key yet (i.e. not yet
        # saved).
        if self.obj and self.obj.pk:
            self._legs = self.obj.children\
                .order_by('rank')\
                .select_related('asset_used__category', 'invoicee', 'start_location', 'end_location')\
                .prefetch_related('pilots', 'passengers')
        else:
            self._legs = models.TrackedObject.objects.none()
        self._build_info_done = False

    def get_absolute_url(self):
        return self.detail_url()

    def edit_url(self):
        return self.construct_url('edit')

    def detail_url(self):
        return self.construct_url('detail')

    def delete_url(self):
        return self.construct_url('delete')

    def _build_info(self):
        if self._build_info_done:
            return
        self._aircraft = []
        self._locations = []
        self._pilots = []
        self._passengers = []
        self._invoicees = []
        self._start_date = None
        self._end_date = None
        self._vehicle_use = []

        vehicle_data = {}

        for leg in self._legs:
            if leg.asset_used and leg.asset_used not in self._aircraft:
                self._aircraft.append(leg.asset_used)
                # Clean slate for new vehicles.
                vehicle_data.setdefault(
                    leg.asset_used.pk,
                    {'hours': Decimal('0'),
                     'title': str(info_library(leg.asset_used))})

            if not self._locations:
                if leg.start_location:
                    self._locations.append(leg.start_location)
                if leg.end_location:
                    self._locations.append(leg.end_location)
                self._start_date = leg.start_date or None
                self._end_date = leg.end_date or None
            else:
                if leg.end_location:
                    self._locations.append(leg.end_location)
                if leg.end_date:
                    self._end_date = leg.end_date

            for pilot in leg.pilots.all():
                if pilot not in self._pilots:
                    self._pilots.append(pilot)

            for passenger in leg.passengers.all():
                if passenger not in self._passengers:
                    self._passengers.append(passenger)
            for passenger in LegInfo(leg).non_client_passengers():
                if passenger not in self._passengers:
                    self._passengers.append(passenger)

            if leg.invoicee and leg.invoicee not in self._invoicees:
                self._invoicees.append(leg.invoicee)

            if leg.asset_used and leg.engine_hours:
                vehicle_data[leg.asset_used.pk]['hours'] += leg.engine_hours

        # Create the engine hours list
        self._vehicle_use = [d for d in vehicle_data.values()]

        self._build_info_done = True

    @property
    def legs(self):
        """
        Returns a queryset of legs associated with this trip.
        Includes all legs, in `rank` order, regardless of whether or not
        they are fully-defined.
        """
        self._build_info()
        return self._legs

    @property
    def start_date(self):
        """
        Returns the start date of the first (via `rank`) fully-defined leg. If
        there isn't a start date, the trip's start date will be used instead.

        To shortcut the timely creation of all related info, you can use a
        queryset that annotates the minimum start date to a
        ``first_leg_start_date`` attribute.
        """
        if hasattr(self.obj, 'first_leg_start_date'):
            start_date = self.obj.first_leg_start_date
        else:
            self._build_info()
            start_date = self._start_date
        return start_date or self.obj.start_date

    @property
    def end_date(self):
        """
        Returns the end date of the last (via `rank`) fully-defined leg.
        """
        self._build_info()
        return self._end_date

    @property
    def aircraft(self):
        """
        Returns a list of all aircraft used in legs for the trip.

        If the object has an ``aircraft_list`` attribute, it will be used
        rather than building the full info.
        """
        if hasattr(self.obj, 'aircraft_list'):
            return self.obj.aircraft_list
        self._build_info()
        return self._aircraft

    @property
    def aircraft_models(self):
        """
        Returns a list of aircraft model strings from all legs.
        """
        return [str(a.model) for a in self.aircraft]

    @property
    def vehicle_use(self):
        """
        Returns a list of dictionaries containing
            .title (unicode of the vehicle)
            .hours
        for each vehicle used on a trip.
        """
        self._build_info()
        return self._vehicle_use

    @property
    def locations(self):
        """
        Returns an ordered list of locations from all legs.

        These locations include the starting point of the first leg,
        the end point of the first leg, and the end point of all
        subsequent legs.

        The order of legs is determined by the leg `rank` attribute.
        """
        self._build_info()
        return self._locations

    @property
    def location_string(self):
        if not hasattr(self, '_location_string'):
            location_string = ' &rsaquo; '.\
                join([str(loc.main_code or loc) for loc in self.locations])
            self._location_string = mark_safe(location_string)
        return self._location_string

    @property
    def pilots(self):
        """
        Returns a list of all pilots in all legs for the trip.
        """
        self._build_info()
        return self._pilots

    @property
    def passengers(self):
        """
        Returns a list of all passengers in all legs for the trip.
        """
        self._build_info()
        return self._passengers

    @property
    def invoicees(self):
        """
        Returns a list of all invoicees in all legs for the trip.
        """
        self._build_info()
        return self._invoicees

    def title(self):
        raise AttributeError("Use __unicode__ instead now")

    def code(self):
        if self.obj.code:
            return self.obj.code
        return ''

    def __unicode__(self):
        return self.code()

        title_string = ''
        if self.start_date:
            title_string += "%s - " % date_format(self.start_date)
        title_string += "%s" % self.obj.title
        return title_string

    def __str__(self):
        return self.code()

        title_string = ''
        if self.start_date:
            title_string += "%s - " % date_format(self.start_date)
        title_string += "%s" % self.obj.title
        return title_string

    def can_edit(self, profile):
        """
        Returns True if `profile` can edit this trip.
        """
        if self.is_pilot(profile):
            return True
        return False

    def is_pilot(self, profile, obj=None):
        """
        Returns True if `profile` is a pilot on `obj`.
        """
        if not obj:
            obj = self.obj

        if profile in obj.pilots.all():
            return True
        else:
            for child in obj.children.all():
                if self.is_pilot(profile, child):
                    return True
            return False

    def can_delete(self):
        """
        Currently a trip may not be deleted if it has any associated
        ProposedLineItems or LineItems, regardless of whether they are
        attached to an expense or an invoice.

        Trip deletion must be allowed when the following conditions are met:

        a) none of the trip and leg-based line items are associated with
        expenses find no ExpenseCharges where .charge.tracked_object in [trip,
        legs]

        b) all trip and leg-based line items are only associated with
        *unsent* invoices.
        """

        # get leg PKs
        pks = self.legs.values_list('pk', flat=True)

        filter_ = ~Q(transaction__date_transacted=None) & \
            (Q(tracked_object__pk__in=pks) |
             Q(tracked_object=self.obj) |
             Q(usagecharges__source__pk__in=pks) |
             Q(usagecharges__source=self.obj))

        lineitem_count = financial_models.LineItem.objects\
            .filter(filter_).count()

        return not lineitem_count

    def serialize(self):
        """
        Returns JSON representation of TripInfo for API's needs.
        """
        # TODO: add title, so we can leverage generic tracked object
        # serialization and display the trip title as the association,
        # to say an expense object (12/19/12)
        legs = [LegInfo(leg).serialize() for leg in self.legs]
        aircraft = [vehicle_utils.AircraftInfo(ac).serialize()
                    for ac in self.aircraft]
        people = [person.serialize() for person
                  in self.obj.get_collaborators()]
        pilots = [str(pilot) for pilot in self.pilots]
        passengers = [str(passenger) for passenger in self.passengers]
        invoicees = [invoicee.name for invoicee in self.invoicees]

        start_date = date_format(self.start_date)
        end_date = date_format(self.end_date)

        attachments = []
        for attachment in self.obj.attachments.all():
            if attachment.attachment_file:
                attachments.append(attachment.serialize())

        discussion_objects = Discussion.objects\
            .comments_for_object(self.obj)
        discussions = [discussion.serialize()
                       for discussion in discussion_objects]

        return {
            'title': self.obj.title,
            'description': self.obj.description,
            'id': self.obj.id,
            'start_date': start_date,
            'end_date': end_date,
            'legs': legs,
            'aircraft': aircraft,
            'people': people,
            'pilots': pilots,
            'passengers': passengers,
            'invoicees': invoicees,
            'attachments': attachments,
            'discussions': discussions,
            'vehicle_use': self.vehicle_use,
            'code': self.obj.code,
            'last_modified': self.obj.last_modified
        }


class LegInfo(Info, TrackedObjectInfoMixin):
    """
    A composition class providing access to functions (and urls)
    related to a leg.
    """

    @staticmethod
    def match(obj):
        return isinstance(obj, models.TrackedObject) and \
            obj.category.slug == 'leg'

    def __init__(self, *args, **kwargs):
        super(LegInfo, self).__init__(*args, **kwargs)
        self._trip_info = TripInfo(self.obj.parent)

    def get_absolute_url(self):
        return self._trip_info.get_absolute_url()

    def detail_url(self):
        return self._trip_info.detail_url()

    def title(self):
        raise AttributeError("Use __unicode__ instead now")

    def __unicode__(self):
        specifics = []
        if self.obj.start_date:
            specifics.append("%s" % date_format(self.obj.start_date))
        if self.obj.asset_used:
            specifics.append(str(info_library(self.obj.asset_used)))
        if self.obj.start_location or self.obj.end_location:
            start = self.obj.start_location
            end = self.obj.end_location
            specifics.append("%s > %s" %
                            (str(start.main_code or start)
                                 if start else '?',
                             str(end.main_code or end)
                                 if end else '?'))
        if specifics:
            title = "Leg - %s" % " | ".join(specifics)
        else:
            if self.obj.rank:
                title = "Leg %d" % (self.obj.rank + 1)
            else:
                title = "Empty leg"
        return mark_safe(title)

    def __str__(self):
        specifics = []
        if self.obj.start_date:
            specifics.append("%s" % date_format(self.obj.start_date))
        if self.obj.asset_used:
            specifics.append(str(info_library(self.obj.asset_used)))
        if self.obj.start_location or self.obj.end_location:
            start = self.obj.start_location
            end = self.obj.end_location
            specifics.append("%s > %s" %
                            (str(start.main_code or start)
                                 if start else '?',
                             str(end.main_code or end)
                                 if end else '?'))
        if specifics:
            title = "Leg - %s" % " | ".join(specifics)
        else:
            if self.obj.rank:
                title = "Leg %d" % (self.obj.rank + 1)
            else:
                title = "Empty leg"
        return mark_safe(title)

    @property
    def start_title(self):
        if not self.obj.start_location:
            return ""
        return self.obj.start_location.verbose_name()

    @property
    def end_title(self):
        if not self.obj.end_location:
            return ""
        return self.obj.end_location.verbose_name()

    def non_client_passengers(self):
        if self.obj.non_client_passengers:
            return split_passengers(self.obj.non_client_passengers)
        return ''

    def is_locked(self):
        usage_charges = UsageCharge.objects\
            .filter(source=self.obj)\
            .exclude(charge__transaction__date_transacted=None)
        return bool(usage_charges)

    def engine_hours(self):
        return self.obj.engine_hours or Decimal('0')

    def rate(self):
        return self.obj.rate or Decimal('0')

    def invoice_link(self):
        """
        Return link to invoice detail view for UsageCharge
        related to this leg.

        Does not consider whether multiple invoices are referenced
        by UsageCharges on the leg.
        """
        usage_charges = UsageCharge.objects.filter(source=self.obj)
        if usage_charges:
            invoice_number = (usage_charges[0].charge.transaction
                              .transaction_invoice.get().number)
            return reverse('invoice-detail', kwargs={'number': invoice_number})
        else:
            return None

    def serialize(self):
        """
        Returns JSON representation of LegInfo for API's needs.
        """
        pilots = [str(pilot) for pilot in self.obj.pilots.all()]
        passengers = [str(passenger) for passenger in
                      self.obj.passengers.all()]
        passengers = passengers + (self.non_client_passengers() or [])
        if self.obj.asset_used:
            aircraft = vehicle_utils\
                .AircraftInfo(self.obj.asset_used).serialize()
        else:
            aircraft = None

        start_date = date_format(self.obj.start_date)
        end_date = date_format(self.obj.end_date)

        start_location = self.obj.start_location.serialize() if \
            self.obj.start_location else {}
        end_location = self.obj.end_location.serialize() if \
            self.obj.end_location else {}
        invoicee = self.obj.invoicee.serialize() if self.obj.invoicee else {}

        return {
            'id': self.obj.id,
            'aircraft': aircraft,
            'rank': self.obj.rank,
            'invoicee': invoicee,
            'rate': self.rate(),
            'start_location': start_location,
            'start_date': start_date,
            'end_location': end_location,
            'end_date': end_date,
            'pilots': pilots,
            'passengers': passengers,
            'is_locked': self.is_locked(),
            'engine_hours': self.engine_hours(),
            'fuel_burned': self.obj.fuel_burned,
            'distance': self.obj.distance
        }

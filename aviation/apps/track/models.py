import warnings

from django.db import models
from django.contrib.contenttypes.fields import GenericRelation
from django.utils.translation import gettext_lazy as _
from django.urls import reverse

from aviation.apps.account import models as core_models
from aviation.apps.account.utils import get_company_model_applabel
from aviation.apps.core.utils import info, get_location_model_applabel
from aviation.apps.collaborate import models as collaborate_models
from aviation.apps.mru_location import models as mru_models
from aviation.apps.track import managers


class BaseCategoryFields(models.Model):
    # Extra fields to use for this category.
    date_purchased = models.BooleanField(default=False)
    purchase_price = models.BooleanField(default=False)
    date_sold = models.BooleanField(default=False)
    sale_price = models.BooleanField(default=False)
    location = models.BooleanField(default=False)
    start_date = models.BooleanField(default=False)
    end_date = models.BooleanField(default=False)
    start_location = models.BooleanField(default=False)
    end_location = models.BooleanField(default=False)
    distance = models.BooleanField(default=False)
    engine_hours = models.BooleanField(default=False)
    description = models.BooleanField(default=True)
    tail_number = models.BooleanField(default=False)
    serial_number = models.BooleanField(default=False)
    pilots = models.BooleanField(default=False)
    passengers = models.BooleanField(default=False)
    non_client_passengers = models.BooleanField(default=False)
    make = models.BooleanField(default=False)
    model = models.BooleanField(default=False)
    carrying_capacity = models.BooleanField(default=False)
    fuel_capacity = models.BooleanField(default=False)
    rate = models.BooleanField(default=False)
    fuel_burned = models.BooleanField(default=False)
    # Should rank really be a category option?
    rank = models.BooleanField(default=False)
    tracked_slug = models.BooleanField(default=False)

    class Meta:
        abstract = True


TRACKED_OBJECT_FIELDS = tuple([
    field.name for field in BaseCategoryFields._meta.fields
    if isinstance(field, models.BooleanField)
])


class Category(BaseCategoryFields):
    name = models.CharField(max_length=30)
    slug = models.SlugField(max_length=30, unique=True)
    top_category = models.BooleanField(default=False)

    associated_categories = models.ManyToManyField(
        'self', blank=True, help_text="Select all possible sub-categories of "
                                      "this category<br />For instance, Leg is a sub-category of Trip."
                                      "<br />", verbose_name='allowed children', symmetrical=False)

    assets = models.ManyToManyField(
        'self', blank=True, help_text="Select all categories which can be "
                                      "used as an asset for an object in this category.", symmetrical=False,
        related_name='asset_for')

    # Let the sandbox know that we shouldn't duplicate this object.
    _sandbox_nocopy = True

    objects = managers.CategoryManager()

    class Meta:
        app_label = 'track'
        verbose_name_plural = 'categories'

    def __unicode__(self):
        return self.name

    def __str__(self):
        return self.name

    def natural_key(self):
        return self.slug

    def get_fields(self):
        if not hasattr(self, '_fields'):
            self._fields = []
            for field in TRACKED_OBJECT_FIELDS:
                if getattr(self, field):
                    self._fields.append(field)
        return self._fields


class CategoryGroupManager(models.Manager):
    def get_by_natural_key(self, name):
        return self.get(name=name)


class CategoryGroup(models.Model):
    name = models.CharField(max_length=50, unique=True)
    categories = models.ManyToManyField(
        Category, limit_choices_to={'top_category': True})

    objects = managers.CategoryQuerySet().as_manager()

    # Let the sandbox know that we shouldn't duplicate this object.
    _sandbox_nocopy = True

    class Meta:
        app_label = 'track'
        ordering = ('name',)
        verbose_name = 'vertical'

    def __unicode__(self):
        return self.name

    def __str__(self):
        return self.name

    def natural_key(self):
        return (self.name,)


class TrackedObject(collaborate_models.Collaboration):
    title = models.CharField(max_length=256, blank=True, null=True)
    tracked_slug = models.SlugField(max_length=100, blank=True, null=True)
    client = models.ForeignKey(core_models.Client, on_delete=models.PROTECT)

    created_by = models.ForeignKey(
        core_models.ClientProfile, null=True, blank=True, on_delete=models.PROTECT)
    date_added = models.DateField(auto_now_add=True)
    active = models.BooleanField(default=True)
    category = models.ForeignKey(Category, on_delete=models.PROTECT)
    parent = models.ForeignKey(
        'self', blank=True, null=True, related_name='children', on_delete=models.SET_NULL)
    date_purchased = models.DateTimeField(null=True, blank=True)
    purchase_price = models.DecimalField(
        max_digits=10, decimal_places=2, blank=True, null=True)
    date_sold = models.DateTimeField(null=True, blank=True)
    sale_price = models.DecimalField(
        max_digits=10, decimal_places=2, blank=True, null=True)
    location = models.CharField(max_length=100, blank=True)
    start_date = models.DateTimeField(null=True, blank=True)
    end_date = models.DateTimeField(null=True, blank=True)
    start_location = models.ForeignKey(
        get_location_model_applabel(),
        blank=True, null=True, related_name='loc_start_location', on_delete=models.PROTECT)
    end_location = models.ForeignKey(
        get_location_model_applabel(),
        blank=True, null=True, related_name='loc_end_location', on_delete=models.PROTECT)
    distance = models.DecimalField(
        max_digits=8, decimal_places=2, null=True, blank=True)
    engine_hours = models.DecimalField(
        max_digits=8, decimal_places=2, null=True, blank=True)
    description = models.TextField(blank=True)

    attachments = GenericRelation('attachmentsform.Attachment')

    tail_number = models.CharField(max_length=100, blank=True)
    serial_number = models.CharField(max_length=100, blank=True)

    asset_used = models.ForeignKey(
        'self', blank=True, null=True, related_name='used_by', on_delete=models.PROTECT)

    pilots = models.ManyToManyField(
        core_models.ClientProfile, related_name='piloted_objects',
        blank=True)
    passengers = models.ManyToManyField(
        core_models.ClientProfile, related_name='vehicles', blank=True)
    non_client_passengers = models.TextField(blank=True)

    make = models.CharField(
        max_length=255, blank=True, help_text=_("Aircraft Make"))
    model = models.CharField(
        max_length=255, blank=True, help_text=_("Aircraft Model"))
    carrying_capacity = models.DecimalField(
        max_digits=10, decimal_places=2, blank=True, null=True,
        help_text=_("Aircraft Carrying Capacity, in Pounds"))
    fuel_capacity = models.DecimalField(
        max_digits=10, decimal_places=2, blank=True, null=True,
        help_text=_("Aircraft Fuel Capacity, in Gallons"))
    rate = models.DecimalField(
        max_digits=6, decimal_places=2, blank=True, null=True,
        help_text=_("Rate per hour"))

    owner = models.ForeignKey(get_company_model_applabel(), null=True, blank=True, on_delete=models.PROTECT)
    invoicee = models.ForeignKey('enterprise.BillingInfo', blank=True, null=True, on_delete=models.PROTECT)

    last_modified = models.DateTimeField(auto_now=True)

    # for ordering Legs within a Trip
    rank = models.IntegerField(null=True, blank=True)
    fuel_burned = models.DecimalField(
        _('fuel burned'), max_digits=10, decimal_places=2, blank=True,
        null=True, help_text=_('Fuel burned on a trip'))

    # give a identifying code to a tracked object (used for trips)
    code = models.TextField(blank=True)

    discussions = GenericRelation('discussions.Discussion')

    objects = managers.TrackedObjectQuerySet().as_manager()

    class Meta:
        app_label = 'track'
        ordering = ['title']

    def __unicode__(self):
        # title = 'Deprecated title'
        title = self.title or ''
        if self.category.slug == 'aircraft':
            warnings.warn(
                'Please use {{ aircraft|info }} for the correct aircraft '
                'title', DeprecationWarning)
        elif self.category.slug == 'trip':
            warnings.warn(
                "Please use {{ trip|info }} for the correct trip title.",
                DeprecationWarning)
        elif self.category.slug == 'leg':
            warnings.warn(
                "Please use {{ leg|info }} for the correct leg title.",
                DeprecationWarning)
        else:
            title = self.title
        return title

    def __str__(self):
        # title = 'Deprecated title'
        title = self.title or ''
        if self.category.slug == 'aircraft':
            warnings.warn(
                'Please use {{ aircraft|info }} for the correct aircraft '
                'title', DeprecationWarning)
        elif self.category.slug == 'trip':
            warnings.warn(
                "Please use {{ trip|info }} for the correct trip title.",
                DeprecationWarning)
        elif self.category.slug == 'leg':
            warnings.warn(
                "Please use {{ leg|info }} for the correct leg title.",
                DeprecationWarning)
        else:
            title = self.title
        return title

    def get_absolute_url(self):
        if self.category.slug == 'aircraft':
            warnings.warn(
                'Please replace get_absolute_url with '
                'aircraft_info.detail_url()', Warning)
            return reverse('aircraft-edit', args=[self.pk])
        elif self.category.slug == 'trip':
            warnings.warn(
                "Please replace get_absolute_url with "
                "{% with trip_info=trip|info %} and trip_info.detail_url()",
                Warning, stacklevel=2)
            return reverse('trip-detail', args=[self.pk])
        # no other types, so go to dashboard
        return reverse('dashboard-dashboard', args=[])

    def get_edit_url(self):
        if self.category.slug == 'aircraft':
            warnings.warn(
                'Please replace get_edit_url with aircraft_info.edit_url()',
                Warning)
            return reverse('aircraft-edit', args=[self.pk])
        elif self.category.slug == 'trip':
            warnings.warn(
                "Please replace get_edit_url with "
                "{% with trip_info=trip|info %} and trip_info.edit_url()",
                Warning)
            return reverse('trip-edit', args=[self.pk])
        return reverse('track-tracked-edit', args=[self.pk])

    def get_delete_url(self):
        return reverse('track-tracked-delete', args=[self.pk])

    def full_title(self):
        if self.parent:
            return '%s : %s' % (self.parent.full_title(), self.title)
        return self.title

    def ancestor(self):
        if self.parent:
            return self.parent.ancestor()
        return self

    def grant_permissions(self, profile):
        """
        Return a list of extra permissions granted to the ``profile`` for this
        trackedobject.
        """
        perms = super(TrackedObject, self).grant_permissions(profile)
        object_info = info(self)

        if self.created_by == profile:
            # Creators can delete
            perms.extend(['view', 'edit', 'delete'])
        elif object_info.can_edit(profile):
            perms.extend(['view', 'edit'])

        if 'view' not in perms:
            # try the info tag to see if they have permission
            if object_info.can_view(profile):
                perms.extend(['view'])

        return perms

    def revoke_permissions(self, profile):
        """
        Returns a list of permissions which are revoked for this tracked object
        for this profile.
        """
        assert isinstance(profile, core_models.ClientProfile)
        perms = []
        if not self.can_delete():
            perms.extend(['delete'])
        return perms

    def associated_lineitems(self):
        """
        Returns True if any line-items are associated with this TrackedObject.
        """
        if self.lineitem_set.exists():
            return True

        for child in self.children.all():
            if child.associated_lineitems():
                return True

        return False
    
    def associated_expenses(self):
        """
        Checks if any expenses are associated with transactions of line items
        or any of the child objects of this TrackedObject.
        
        Returns:
            bool: True if expenses are found, otherwise False.
        """
        if self.lineitem_set.filter(transaction__transaction_expense__isnull=False).exists():
            return True

        return any(child.associated_expenses() for child in self.children.all())
    

    def can_delete(self):
        """
        Returns ``True`` if this object can be deleted.
        """
        object_info = info(self)
        if object_info.obj.associated_expenses():
            return False
        try:
            return object_info.can_delete()
        except AttributeError:
            warnings.warn("This tracked object type needs an Info tag!",
                          Warning)
            return True

    def clean(self):
        """
        Ensure the code is set for trip when a new trip is created
        """
        if self.category.slug == 'trip':
            self.code = self.format_legs_and_compile_trip_code()

    def save(self, *args, **kwargs):
        """
        Ensure the trip code is updated when an a/c tail number is changed
        """
        trips = {}
        if self.category.slug == 'aircraft':
            legs = TrackedObject.objects.filter(asset_used_id=self.id)
            for leg in legs:
                if leg.parent_id in trips.keys():
                    continue
                trips[leg.parent_id] = leg.parent
        """
        Ensure the trip is updated when a leg is changed
        """
        if self.category.slug == 'leg':
            if self.parent_id not in trips.keys():
                trips[self.parent_id] = self.parent

        """
        Ensure the owner and assignee are set for new tracked objects
        (default to using the creator).
        """
        if not self.pk:
            if not self.collaborate_owner:
                self.collaborate_owner = self.created_by

        super_return = super(TrackedObject, self).save(*args, **kwargs)

        locations = [
            self.start_location,
            self.end_location
        ]
        for location in locations:
            mru_location = mru_models.MRULocation(
                client=self.client,
                location=location
            )
            mru_location.save()

        if len(trips) > 0:
            for trip in trips:
                a_trip = trips[trip]

                if a_trip is not None:
                    trips[trip].code = trips[
                        trip].format_legs_and_compile_trip_code()
                    trips[trip].save()
        return super_return

    save.alters_data = True

    def get_extra_collaborators(self):
        if self.created_by:
            extra = core_models.ClientProfile.objects \
                .filter(pk__in=[self.created_by.pk])
        else:
            extra = core_models.ClientProfile.objects.none()
        return extra | super(TrackedObject, self).get_extra_collaborators()

    def descendants(self, include_self=False):
        """
        Iterator which returns all descendants of this tracked object.
        """
        if include_self:
            yield self
        for child in self.children.iterator():
            for descendant in child.descendants(include_self=True):
                yield descendant

    def format_legs_and_compile_trip_code(self):
        # ignore if this isn't a trip
        if self.category.slug != "trip":
            return ''

        # make sure we know the start and end date for the trip
        start_date = None
        end_date = None


        # track the ac and the legs start / end for the ac
        ac = {}
        if not self.pk:
            self.save()
        for leg in self.children.order_by('rank').all():
            ac_tail = leg.asset_used.tail_number if leg.asset_used_id else 'UNK'

            if ac_tail not in ac.keys():
                start_location = leg.start_location.main_code if leg.start_location_id else 'UNK'
                ac[ac_tail] = [start_location]

            end_location = leg.end_location.main_code if leg.end_location_id else 'UNK'
            ac[ac_tail].append(end_location)

            if leg.start_date:
                if not start_date or leg.start_date < start_date:
                    start_date = leg.start_date

            if leg.end_date:
                if not end_date or leg.end_date > end_date:
                    end_date = leg.end_date

        code = TrackedObject.compile_trip_code(start_date, end_date, ac)

        # make sure we don't have any other instances of the code
        if code != '' and (self.code is None or code.upper() not in self.code):
            count = TrackedObject.objects.filter(code__contains=code.upper()).count()
            if count > 0:
                code += '-' + str(count + 1)

        return code

    @classmethod
    def compile_trip_code(self, start_date, end_date, ac):
        # compile the code
        code = ''
        if start_date is not None:
            code += start_date.strftime("%d%b%Y")

        for ac_tail, legs in ac.items():
            code += '-' + ac_tail + '-' + '-'.join(legs)

        code += '-'

        if end_date is not None:
            code += end_date.strftime("%d%b%Y")

        return code.upper().strip('-')

    @property
    def discussion_type_label(self):
        return self.category.slug

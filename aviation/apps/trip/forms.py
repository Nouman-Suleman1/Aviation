from django import forms
from django.forms.models import inlineformset_factory
from django.utils.translation import gettext_lazy as _

from aviation.apps.client import forms as client_forms
from aviation.apps.trip import utils as trip_utils
from aviation.apps.vehicles import utils as vehicle_utils
from aviation.apps.account import models as account_models
from aviation.apps.attachmentsform import forms as attachments_forms
from aviation.apps.enterprise.models import BillingInfo
from aviation.apps.track import forms as track_forms
from aviation.apps.track import models

# pylint: disable=E1102


class TripForm(attachments_forms.AttachmentsFormMixin,
               client_forms.InvoiceeChoicesMixin,
               track_forms.TrackedObjectForm):
    """
    Base trip model form.

    Trips can have attachments, so this form adds the attachments form mixin.
    """
    attachments = attachments_forms.AttachmentsField(required=False)
    all_filenames = forms.CharField(widget=forms.HiddenInput, required=False)

    invoicee = forms.ModelChoiceField(
        label=_('Invoicee'),
        required=False,
        empty_label=_('Invoicee'),
        queryset=BillingInfo.objects.none()
    )

    class Meta(track_forms.TrackedObjectForm.Meta):
        fields = (
            ('title',) + models.TRACKED_OBJECT_FIELDS)

    def __init__(self, *args, **kwargs):
        if not 'category' in kwargs:
            kwargs['category'] = models.Category.objects.get(slug='trip')
        super(TripForm, self).__init__(*args, **kwargs)

        client = kwargs['client']

        field = self.fields['title']
        field.required = True
        field.label = 'Trip Name'
        field.widget = forms.TextInput(attrs={'placeholder': 'Trip Name'})

        field = self.fields['description']
        field.widget = forms.Textarea(attrs={'placeholder': 'Description'})

        field = self.fields['invoicee']
        field.queryset = BillingInfo.objects.active_for_client(client)
        field.choices = self.get_choices(
            field.queryset, self.to_choices, filter_active=True)


class FilterForm(client_forms.InvoiceeChoicesMixin, forms.Form):
    '''
    Used to filter a queryset of trips.
    '''
    description = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={'placeholder': 'Description',
                                      'class':'persist-state'}))
    trip_date_range_start = forms.DateField(
        required=False,
        widget=forms.TextInput(attrs={'placeholder': 'From  yyyy-mm-dd',
                                      'class':'persist-state'}))
    trip_date_range_end = forms.DateField(
        required=False,
        widget=forms.TextInput(attrs={'placeholder': 'To  yyyy-mm-dd',
                                      'class':'persist-state'}))
    location = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={'placeholder': 'Location',
                                      'class':'persist-state js-autocomplete'}))
    aircraft = forms.ModelMultipleChoiceField(
        label=_('Aircraft'),
        required=False,
        queryset=models.TrackedObject.objects.none(),
        widget=forms.SelectMultiple(
            attrs={'class':'chosen persist-state',
                   'data-placeholder':'Aircraft'}),
    )
    pilot = forms.ModelMultipleChoiceField(
        label=_('Pilot'),
        required=False,
        queryset=account_models.ClientProfile.objects.none(),
        widget=forms.SelectMultiple(
            attrs={'class':'chosen persist-state',
                   'data-placeholder':'Pilot'}),
    )
    passenger = forms.ModelMultipleChoiceField(
        label=_('Passengers'),
        required=False,
        queryset=account_models.ClientProfile.objects.none(),
        widget=forms.SelectMultiple(
            attrs={'class':'chosen persist-state',
                   'data-placeholder':'Passenger'}),
    )
    invoicee = forms.ModelChoiceField(
        label=_('Invoicee'),
        required=False,
        empty_label=_('Invoicee'),
        queryset=BillingInfo.objects.none(),
        widget=forms.Select(
            attrs={'class':'persist-state'}),
    )

    MISSING_CHOICES = (
        ('description', _('Description')),
        ('location', _('Location')),
        ('dates', _('Start or End Date')),
        ('aircraft', _('Aircraft')),
        ('invoicee', _('Invoicee')),
        ('passenger', _('Passengers')),
        ('pilot', _('Pilots')),
        ('rate', _('Lease Rate')),
        ('hours', _('Engine Hours')),
        ('fuel_burned', _('Fuel Used')),
        ('distance', _('Nautical miles')),
    )

    missing = forms.MultipleChoiceField(
        required=False,
        choices=MISSING_CHOICES,
        widget=forms.SelectMultiple(
            attrs={'class':'chosen persist-state',
                   'data-placeholder': 'Missing information'})
    )

    def __init__(self, profile, client, data=None, *args, **kwargs):
        super(FilterForm, self).__init__(data=data, *args, **kwargs)

        aircraft_choices, all_aircraft = \
            vehicle_utils.aircraft_choices(client)
        field = self.fields['aircraft']
        field.choices = aircraft_choices
        field.queryset = all_aircraft

        active_profiles = (account_models.ClientProfile.objects
                           .for_client(client)
                           .searchable()
                           .select_related('user', 'user__identity')
                           .order_by('first_name', 'last_name')
                           )

        self.fields['pilot'].queryset = active_profiles\
            .exclude(piloted_objects=None)

        self.fields['passenger'].queryset = active_profiles

        if not profile.is_admin():
            del self.fields['invoicee']
        else:
            field = self.fields['invoicee']
            field.queryset = (
                BillingInfo.objects.for_client(client)\
                .exclude(billing_to=None))
            self.to_choices[0] = ['', _('Invoicee')]
            field.choices = self.get_choices(
                field.queryset, self.to_choices, filter_active=True)


class LegForm(client_forms.InvoiceeChoicesMixin,
              track_forms.TrackedObjectForm):
    """
    Trip Leg form.
    """

    class Meta(track_forms.TrackedObjectForm.Meta):
        fields = ('asset_used', 'invoicee', 'rate') + \
            models.TRACKED_OBJECT_FIELDS

    def __init__(self, client, *args, **kwargs):
        profile = kwargs.pop('profile')
        profile_queryset = kwargs.pop('profile_queryset')
        asset_used_queryset = kwargs.pop('asset_used_queryset')
        invoicee_queryset = kwargs.pop('invoicee_queryset')

        if not 'category' in kwargs:
            kwargs['category'] = models.Category.objects.get(slug='leg')
        super(LegForm, self).__init__(client, *args, **kwargs)

        if self.instance.pk:
            leg_info = trip_utils.LegInfo(self.instance)
            if leg_info.is_locked():
                del self.fields['asset_used']
                del self.fields['rate']
                del self.fields['invoicee']
                del self.fields['engine_hours']
            elif profile and not profile.is_admin():
                del self.fields['rate']
                del self.fields['invoicee']

        field = self.fields.get('asset_used')
        if field:  # field may not exist, see above
            field.label = _('Aircraft')
            field.empty_label = _('Aircraft')
            field.queryset = asset_used_queryset

        field = self.fields.get('invoicee')
        if field:  # field may not exist, see above
            field.required = False
            field.label = _('Lessee')
            field.empty_label = _('Lessee')
            field.queryset = invoicee_queryset
            field.choices = self.get_choices(
                field.queryset, self.to_choices, filter_active=True)

        field = self.fields.get('pilots')
        if field:
            field.required = False
            field.label = _('Pilots')
            field.empty_label = _('Pilots')
            field.queryset = profile_queryset

        field = self.fields.get('passengers')
        if field:
            field.required = False
            field.label = _('Passengers')
            field.empty_label = _('Passengers')
            field.queryset = profile_queryset


class TripLegFormSet(track_forms.TrackedObjectFormSet):
    """
    Formset for trip legs.
    """

    def __init__(self, *args, **kwargs):
        # Remove kwargs used locally
        self.profile = kwargs.pop('profile')
        self.profile_queryset = kwargs.pop('profile_queryset')
        self.asset_used_queryset = kwargs.pop('asset_used_queryset')
        self.invoicee_queryset = kwargs.pop('invoicee_queryset')
        # Set category kwarg, required by TrackedObjectFormSet.
        kwargs.setdefault('category', models.Category.objects.get(slug='leg'))
        super(TripLegFormSet, self).__init__(*args, **kwargs)

    def _construct_form(self, i, **kwargs):
        kwargs.setdefault('profile', self.profile)
        kwargs.setdefault('profile_queryset', self.profile_queryset)
        kwargs.setdefault('asset_used_queryset', self.asset_used_queryset)
        kwargs.setdefault('invoicee_queryset', self.invoicee_queryset)
        return super(TripLegFormSet, self)._construct_form(i, **kwargs)


LegFormSet = inlineformset_factory(
    parent_model=models.TrackedObject, model=models.TrackedObject,
    form=LegForm, formset=TripLegFormSet, fk_name='parent',
    extra=0, can_order=True, can_delete=True)

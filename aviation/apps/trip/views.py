from django import http
from django.contrib import messages
from django.shortcuts import render, redirect
from django.views.decorators.http import require_GET
from django.conf import settings
from django.urls import reverse, reverse_lazy
from django.db.models import Q, Min
from django.utils.translation import gettext, gettext_lazy as _
from django.views import generic
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger

from jsonit.views import AJAXFormMixin, AJAXMixin
from actstream import action

from aviation.apps.client.forms import InvoiceeChoicesMixin
from aviation.apps.expenses import utils as expense_utils
from aviation.apps.expenses.views import LINEITEM_ORDERING
from aviation.apps.invoices import models as invoice_models
from aviation.apps.invoices import utils as invoice_utils
from aviation.apps.trip import forms, utils
from aviation.apps.vehicles.utils import AircraftInfo

from aviation.apps.account import views as core_views
from aviation.apps.account.decorators import check_client_only
from aviation.apps.account.models import ClientProfile
from aviation.apps.collaborate.utils import check_is_collaborator
from aviation.apps.core.utils import date_format, validate_pos_num
from aviation.apps.enterprise.models import BillingInfo
from aviation.apps.financial import models as financial_models
from aviation.apps.track import models
from aviation.apps.utils import changes, record_history
from aviation.apps.utils.forms import get_form_kwargs
from aviation.apps.utils.generic_views import AddOrEditView
from aviation.apps.location import models as location_models
from aviation.apps.utils.utils import is_ajax

import logging

logger = logging.getLogger(__name__)


class TripMixin(core_views.ClientOnlyMixin):
    """
    Base mixin class for trip views.
    """
    model = models.TrackedObject
    category_slug = 'trip'

    def get_queryset(self):
        """
        Limit the queryset to those the current profile can see.
        """
        try:
            category = models.Category.objects.get(slug=self.category_slug)
        except models.Category.DoesNotExist:
            category = models.Category.objects.create(slug=self.category_slug)
        queryset = (models.TrackedObject.objects
                    .for_client(self.request.awarnys_client)
                    .filter(category=category)
                    .order_by('start_date')
                    )
        return queryset

# TripMixin logic directly incorporated
def get_trip_queryset(request):
    """
    Limit the queryset to those the current profile can see.
    """
    try:
        category = models.Category.objects.get(slug='trip')
    except models.Category.DoesNotExist:
        category = models.Category.objects.create(slug='trip')
    queryset = (models.TrackedObject.objects
                .for_client(request.awarnys_client)
                .filter(category=category)
                .order_by('start_date')
                )
    return queryset

# DateFilterMixin functions incorporated
def filter_dates(queryset, start=None, end=None, field_name=None, end_field_name=None):
    q = filter_dates_q(start, end, field_name, end_field_name)
    if not q:
        return queryset
    return queryset.filter(q)

def filter_dates_q(start, end, field_name, end_field_name=None):
    filter_data = {}
    if end_field_name:
        if start:
            filter_data[f'{end_field_name}__gte'] = start
        if end:
            filter_data[f'{field_name}__lte'] = end
    else:
        if start:
            if end:
                filter_data[f'{field_name}__range'] = (start, end)
            else:
                filter_data[f'{field_name}__gte'] = start
        elif end:
            filter_data[f'{field_name}__lte'] = end
    return Q(**filter_data)

@check_client_only
@require_GET
def list_trips(request):

    queryset = get_trip_queryset(request)
    
    # Apply filters
    filter_form = forms.FilterForm(profile=request.user_profile,
                                   client=request.awarnys_client, data=request.GET)
    if filter_form.is_valid():
        data = filter_form.cleaned_data
        
        # Filtering based on form data
        missing_Q = Q()
        is_missing = data.get('missing')

        fieldname = 'aircraft'
        if data.get(fieldname):
            queryset = queryset.filter(children__asset_used__in=data.get(fieldname))
        elif fieldname in is_missing:
            missing_Q |= Q(children__asset_used=None)

        fieldname = 'pilot'
        if data.get(fieldname):
            queryset = queryset.filter(children__pilots__in=
                                       data.get(fieldname))
        elif fieldname in is_missing:
            missing_Q |= Q(children__pilots=None)

        fieldname = 'passenger'
        if data.get(fieldname):
            queryset = queryset.filter(
                children__passengers__in=data.get(fieldname))
        elif fieldname in is_missing:
            missing_Q |= Q(children__passengers=None)

        if data.get('trip_date_range_start') or \
                data.get('trip_date_range_end'):
            queryset = filter_dates(
                queryset,
                start=data.get('trip_date_range_start'),
                end=data.get('trip_date_range_end'),
                field_name='start_date', end_field_name='end_date')
        elif 'dates' in is_missing:
            missing_Q |= Q(children__start_date=None)
            missing_Q |= Q(children__end_date=None)

        fieldname = 'location'
        location = data.get(fieldname)
        if location:
            queryset = queryset.filter(Q(children__start_location=location) |
                                       Q(children__end_location=location)). \
                distinct()
        elif fieldname in is_missing:
            missing_Q |= Q(children__start_location=None)
            missing_Q |= Q(children__end_location=None)

        fieldname = 'description'
        if data.get(fieldname):
            queryset = queryset.filter(
                description__icontains=data.get(fieldname))
        elif fieldname in is_missing:
            missing_Q |= Q(description='')

        fieldname = 'invoicee'
        invoicee = data.get(fieldname)
        if invoicee:
            queryset = queryset.filter(Q(invoicee=invoicee) |
                                       Q(children__invoicee=invoicee))
        elif fieldname in is_missing:
            missing_Q |= Q(children__invoicee=None)

        if 'rate' in is_missing:
            missing_Q |= Q(children__rate=None)

        if 'hours' in is_missing:
            missing_Q |= Q(children__engine_hours=None)

        if 'fuel_burned' in is_missing:
            missing_Q |= Q(children__fuel_burned=None)

        if 'distance' in is_missing:
            missing_Q |= Q(children__distance=None)

        if missing_Q:
            queryset = queryset.filter(missing_Q)

        queryset = queryset.distinct()

        page = request.GET.get('page', 1)
        paginator = Paginator(queryset, 50)
        
        try:
            trips = paginator.page(page)
        except PageNotAnInteger:
            trips = paginator.page(1)
        except EmptyPage:
            trips = paginator.page(paginator.num_pages)
         
        # Get all records before a certain ID.
        before_id = request.GET.get('before_id', -1)
        if validate_pos_num(before_id):
            queryset = queryset.filter(id__lt=int(before_id))
    
    # Get the context
    object_list = queryset.annotate(first_leg_start_date=Min('start_date')).select_related('category')
    check_is_collaborator(object_list, request.user_profile)

    aircraft_map = {}
    for obj in object_list:
        obj.aircraft_list = aircraft_map[obj.pk] = set()
    legs = models.TrackedObject.objects.filter(category__slug='leg', parent__in=list(object_list)).select_related('asset_used__category')
    for leg in legs:
        aircraft_map[leg.parent_id].add(leg.asset_used)

    context = {
        'trips': trips,
        'trip_count': queryset.count(),
        'form': filter_form,
        'service_level': request.awarnys_client.subscription.level,
        'is_paginated': trips.has_other_pages(),
        'page_obj': trips, 
    }
    
    if is_ajax(request):
        return render(request, 'trip/includes/list.html', context)
    
    return render(request, 'trip/list.html', context)


class Add(AJAXFormMixin, TripMixin, InvoiceeChoicesMixin,
          changes.RecordChanges, AddOrEditView):
    """
    Create a new trip.
    """
    template_name = 'trip/form.html'
    form_class = forms.TripForm
    ajax_redirect = False

    def get_form(self, *args, **kwargs):
        """
        Get the form and build a formset for child objects.
        Save the form as an attribute of this view for access in other methods.
        """
        form = super(Add, self).get_form(*args, **kwargs)
        self.form = form

        # Create three form-field querysets: profiles, aircraft, and invoicees.

        legs = self.object.children.all() if self.object else []

        # Obtain all passengers and pilots used on legs
        profiles_used = []
        for leg in legs:
            if leg.pilots:
                for pilot in leg.pilots.all():
                    profiles_used.append(pilot.pk)
            if leg.passengers:
                for passenger in leg.passengers.all():
                    profiles_used.append(passenger.pk)

        self.profile_queryset = (ClientProfile.objects
                                 .active_for_client(self.request.awarnys_client,
                                                    include=list(set(profiles_used)))
                                 .select_related('user', 'user__identity')
                                 .order_by('first_name', 'last_name')
                                 )

        # Obtain all assets used on legs
        assets_used = []
        for leg in legs:
            if leg.asset_used:
                assets_used.append(leg.asset_used.pk)

        try:
            leg_category = models.Category.objects.get(slug='leg')
        except models.Category.DoesNotExist:
            leg_category = models.Category.objects.create(slug='leg')
        assets = leg_category.assets.all()
        if assets:
            self.asset_used_queryset = (models.TrackedObject.objects
                                        .active_for_client(client=self.request.awarnys_client,
                                                           include=assets_used)
                                        .filter(category__in=assets)
                                        )
        else:
            self.asset_used_queryset = models.TrackedObject.objects.none()

        # Obtain all invoicees used on legs
        invoicees_used = []
        for leg in legs:
            if leg.invoicee:
                invoicees_used.append(leg.invoicee.pk)

        self.invoicee_queryset = (BillingInfo.objects
                                  .active_for_client(self.request.awarnys_client,
                                                     include=invoicees_used))

        self.childformset = forms.LegFormSet(instance=form.instance,
                                             profile=self.request.user_profile,
                                             profile_queryset=self.profile_queryset,
                                             asset_used_queryset=self.asset_used_queryset,
                                             invoicee_queryset=self.invoicee_queryset,
                                             client=self.request.awarnys_client,
                                             category=leg_category,
                                             **get_form_kwargs(self.request))

        if self.object:
            # Update the current attachment info
            form.initial['all_filenames'] = ','.join(
                i.filename for i in self.object.attachments.all())

        return form

    def get_form_kwargs(self, *args, **kwargs):
        kwargs = super(Add, self).get_form_kwargs(*args, **kwargs)
        kwargs['client'] = self.request.awarnys_client
        kwargs['category'] = models.Category.objects \
            .get(slug=self.category_slug)
        # Request is used by AttachmentsFormMixin
        kwargs['request'] = self.request
        return kwargs

    def form_valid(self, form):
        # The request ends up in this spot if the parent form is valid. We need
        # to check the childformset too.
        if not self.childformset.is_valid():
            return self.form_invalid(form)

        # if this is a new trip, self.object will be None.  If that's the case
        # set self.object to form.instance
        if not self.object:
            self.object = form.instance

        new = not form.instance.pk
        if new and not form.instance.created_by_id:
            form.instance.created_by = self.request.user_profile

        # Reset the object's start/end dates and then rebuild them based on the
        # child formset data.
        self.object.start_date = None
        self.object.start_location = None
        self.object.end_date = None
        self.object.end_location = None

        for item in self.childformset:
            if item in self.childformset.deleted_forms:
                continue

            # Assign the (parent) trip to each leg.
            # Set trip start and end dates from the legs.
            item.instance.parent = self.object
            start_date = item.cleaned_data.get('start_date')
            if not self.object.start_date or (start_date and
                                              start_date < self.object.start_date):
                self.object.start_date = start_date
                self.object.start_location = item.cleaned_data \
                    .get('start_location', None)
            end_date = item.cleaned_data.get('end_date')
            if not self.object.end_date or (end_date and
                                            end_date > self.object.end_date):
                self.object.end_date = end_date
                self.object.end_location = item.cleaned_data \
                    .get('end_location', None)

        # Get some original data before the trip is modified.
        old_pilots = utils.TripInfo(self.object).pilots

        response = super(Add, self).form_valid(form)

        if new:
            action.send(self.request.user_profile, verb='create',
                        action_object=self.object)
            qs = ClientProfile.objects.for_client(self.request.awarnys_client,
                                                  permission='edit')
            for profile in qs:
                self.object.add_collaborator(profile)
        else:
            self.record_changes(
                form=form, formset=self.childformset,
                formset_item_name=gettext("Leg"))

        self.childformset.save()

        invoice_utils.update_usage_charges(
            self.object, self.request.user_profile, self.request.legacy_client)

        if hasattr(self, 'updated_invoices'):
            for invoice in self.updated_invoices:
                if invoice.transaction.lineitems.exists():
                    # Recalculating is redundant if an invoice was updated
                    # in update_usage_charges() but this works for now.
                    invoice.recalculate_amount()
                else:
                    invoice.delete()

        # Ensure all newly added pilots are in the collaboration group.
        trip_info = utils.TripInfo(self.object)

        # Find pilots added since last save and add to the trip collab group.
        new_pilots = list(set(trip_info.pilots) - set(old_pilots))
        for pilot in new_pilots:
            self.object.add_collaborator(pilot)

        return response

    def get_success_url(self):
        return reverse('trip-detail', kwargs={'pk': self.object.pk})

    def get_context_data(self, **kwargs):
        """
        Return context data, notably adding in a bunch of data to be used as
        JSON variables on the template (described below).

        ``trip_object``
            A representation of the object and its children. Creating a new
            trip results in a minimal ``TrackedObject`` instance with a single
            empty child.

            So when creating a new trip, you would get something like::

                {
                    "legs": [
                        {
                            "end_date": "",
                            "distance": null,
                            "rank": null,
                            "asset_used": null,
                            "start_location": "",
                            "end_location": "",
                            "id": null,
                            "passengers": null,
                            "invoicee": null,
                            "engine_hours": null,
                            "pilots": null,
                            "fuel_burned": null,
                            "start_date": "",
                            "is_locked": false
                        }
                    ],
                    "id": null,
                    "description": ""
                }

            When editing a trip, ``passengers``, ``invoicee``, ``asset_used``
            in the legs list will be a list of integers that reference the
            additional context items prepared in the other objects described
            below.

        ``user_list``
            A list of dictionaries that contain user information - the id,
            their name, and if they are designated as "pilots" in the system.

            The front end should use this list when performing lookups for
            pilots and passengers to avoid unnecessary http/database hits.

            ::

                [
                    {"pilot": false, "id": 1, "name": "Greg Aker"},
                    {"pilot": false, "id": 3, "name": "Eric Clapton"},
                    {"pilot": true, "id": 2, "name": "Jimmy Page"}
                ]

        ``aircraft_list``
            This method creates a list of aircraft that belong to the awarnys
            client of the logged in user. It contains the ID of the aircraft as
            well as the aircraft name.

            This is here for two reasons:

            1. The `trip_object` list of tuples contains a key for asset_used,
               which is only the pk of the object. Lookups for that should be
               done here.

            2. Building a html select or doing autocomplete should be handled
               with this object to prevent unnecessary database lookups.

            ::

                [{"id": 2, "name": "Night Train | 3000 | x111"}]

        ``invoicees``
            A list of BillingInfo records that belong to the
            awarnys_client being used. As with other JSON objects provided, it
            should be used to prevent unnecessary db hits and referenced by the
            ``trip_object``.

            ::

                [[[optgroup name>, [[<pk>, <name>], ..]]], ...]

        """

        context = super(Add, self).get_context_data()

        # Build the user list using data obtained for leg forms.
        user_list = []
        for profile in self.profile_queryset:
            user_list.append({
                'id': profile.pk,
                'name': str(profile),
                'pilot': True,
            })

        # Build the aircraft list using data obtained for leg forms.
        aircraft_list = []
        for aircraft in self.asset_used_queryset:
            aircraft_list.append({
                'id': aircraft.pk,
                'name': str(AircraftInfo(aircraft)),
                'rate': aircraft.rate
            })

        # Build the invoicee choices using data obtained for leg forms.
        invoicee_choices = self.get_choices(self.invoicee_queryset, self.to_choices)
        print('----',self.to_choices)
        print('----',self.invoicee_queryset)
        print(invoicee_choices)
        # Build the trip JSON data.
        legs = []
        trip_data = {
            'id': self.form.instance.pk,
            'description': self.form.instance.description,
            'legs': legs,
            'code': self.form.instance.code,
        }

        rank_fixer = 0
        for form in self.childformset:
            leg = form.instance

            def m2m_profile_list(obj, field):
                """
                Return a list of profile dictionaries containing id and name
                """
                if not obj.pk:
                    return []
                return [
                    (profile.pk, str(profile))
                    for profile in getattr(obj, field).all()]

            if leg.rank is None:
                leg.rank = rank_fixer

            if leg.pk is not None:
                legs.append({
                    'id': leg.pk,
                    'rank': leg.rank,
                    'asset_used': leg.asset_used.pk if leg.asset_used else None,
                    'invoicee': leg.invoicee_id,
                    'rate': leg.rate,
                    'start_date': date_format(leg.start_date),
                    'end_date': date_format(leg.end_date),
                    'start_location': {
                        'id': leg.start_location.pk,
                        'name': leg.start_location.name
                    } if leg.start_location else None,
                    'end_location': {
                        'id': leg.end_location.pk,
                        'name': leg.end_location.name
                    } if leg.end_location else None,
                    'pilots': m2m_profile_list(leg, 'pilots'),
                    'passengers': m2m_profile_list(leg, 'passengers'),
                    'non_client_passengers': utils.split_passengers(
                        leg.non_client_passengers),
                    'distance': leg.distance,
                    'engine_hours': leg.engine_hours,
                    'fuel_burned': leg.fuel_burned,
                    'is_locked': utils.LegInfo(leg).is_locked(),
                })
                rank_fixer += 1

        # Return the context data!
        return dict(context,
                    leg_formset=self.childformset,
                    user_list=user_list,
                    aircraft_list=aircraft_list,
                    invoicees=invoicee_choices,
                    trip_object=trip_data,
                    **kwargs
                    )

    def get_json_response(self, response, details=None, redirect=None):
        """
        Overrides :meth: get_json_response in JsonIt to include a redirect
        URL in the json response.
        """
        redirect = None

        if self.form.is_valid():
            redirect = self.get_success_url()

        return super(Add, self).get_json_response(
            response, details=None, redirect=redirect)

    def get_json_details(self, details):
        """
        Add the primary key of the object to the JSON details.
        """
        if self.form.errors or not self.childformset.is_valid():
            errors = dict(self.form.errors)
            json_details = {
                'status': 'error',
                'status_code': 400,
                'errors': errors
            }

            json_details.get('errors').update({'legs': []})

            count = 0
            for form in self.childformset:
                if form.errors:
                    leg_errors = json_details['errors']['legs']
                    leg_errors.append({count: dict(form.errors)})
                count = count + 1

        elif self.form.is_valid():
            # prior code used this:
            ##            json_details = self.get_context_data()['trip_object']
            # I don't believe the API is using AJAX for trips.
            # Here's the new response, copied from
            # expenses.views.Add.get_json_details():
            json_details = {
                'id': self.object.id,
                'status': 'created',
                'status_code': 201
            }
        else:
            json_details = {
                'status': 'bad request',
                'status_code': 400
            }

        json_details.update(super(Add, self).get_json_details(details))
        return json_details


class Edit(core_views.ObjPermissionMixin, Add):
    """
    Edit a trip.
    """
    permission = 'edit'

    # need to add some extra location data that is not saved normally
    def get_context_data(self, **kwargs):

        data = super(Edit, self).get_context_data(**kwargs)

        for leg in data['trip_object']['legs']:
            if leg['start_location']:
                start_location_id = leg['start_location']['id']
                leg['start_location']['tooltip'] = location_models.Location.objects.get(pk=start_location_id).tooltip

            if leg['end_location']:
                end_location_id = leg['end_location']['id']
                leg['end_location']['tooltip'] = location_models.Location.objects.get(pk=end_location_id).tooltip

        return data

    def form_valid(self, form):
        """
        Update lineitems in automatically created invoices
        from legs that have been deleted or updated.
        """
        if not self.childformset.is_valid():
            return self.form_invalid(form)
        else:
            deleted_forms = self.childformset.deleted_forms
            self.updated_invoices = set()
            for leg_form in self.childformset.forms:
                leg_changes = [changed for changed in
                               changes.changed_data(leg_form)]
                if (leg_form in deleted_forms or
                        'invoicee' in leg_changes or
                        'engine_hours' in leg_changes or
                        'asset_used' in leg_changes):
                    if leg_form.instance:
                        leg_form.instance.save()
                    try:
                        invoice_lineitem = financial_models.LineItem.objects \
                            .get(usagecharges__source=leg_form.instance)
                    except financial_models.LineItem.DoesNotExist:
                        pass
                    else:
                        invoice = invoice_lineitem.transaction \
                            .transaction_invoice.get()
                        # Delete the related invoice line item.
                        invoice_lineitem.delete()
                        self.updated_invoices.add(invoice)

        response = super(Edit, self).form_valid(form)
        return response


class Detail(core_views.ObjPermissionMixin, TripMixin, generic.DetailView):
    """
    Display details of a trip.
    """
    permission = 'view'
    template_name = 'trip/detail.html'
    context_object_name = 'trip'

    def get_context_data(self, *args, **kwargs):
        context = super(Detail, self).get_context_data(*args, **kwargs)
        obj = context[self.context_object_name]
        context['attachments'] = obj.attachments.all()
        context['activity'] = record_history.get_history(self.get_object())
        return context


class Delete(core_views.ObjPermissionMixin, TripMixin,
             AJAXMixin, generic.DeleteView):
    """
    Deletes an existing trip.
    """
    permission = 'delete'
    success_url = reverse_lazy('trip-list')
    template_name = 'trip/delete.html'
    category_slug = 'trip'

    def delete(self, request, *args, **kwargs):
        """
        Handle deleting anything related to invoices if they exist.
        """
        self.object = self.get_object()

        # Find any usage charges for this trip (i.e. for the legs of this
        # trip).
        usage_charges = (
            invoice_models.UsageCharge.objects
                .filter(source__parent=self.object)
                .select_related('charge__transaction')
        )

        invoices = set()

        for usage_charge in usage_charges:
            invoice = usage_charge.charge.transaction.transaction_invoice.get()
            invoices.add(invoice)
            usage_charge.charge.delete()

        for invoice in invoices:
            invoice_info = invoice_utils.InvoiceInfo(invoice)
            if not invoice_info.get_displayable_lineitems().exists():
                invoice.delete()
            else:
                invoice.recalculate_amount()

        self.object.children.all().delete()
        self.object.delete()
        if self.object.created_by != self.request.user_profile:
            messages.info(
                self.request,
                _("You deleted %(profile)s's trip.") % {
                    'profile': self.object.created_by},
                fail_silently=True)
        else:
            messages.info(self.request, _('Your trip has been deleted.'),
                          fail_silently=True)

        return http.HttpResponseRedirect(self.get_success_url())


class Expenses(TripMixin, core_views.ObjPermissionMixin,
               expense_utils.ExpenseFilterMixin,
               generic.DetailView):
    """
    Return list of expenses for trip.
    """
    permission = 'view'
    template_name = 'trip/includes/expenses_snippet.html'
    context_object_name = 'trip'

    def get_filtered_queryset(self, profile, filter_params):
        """
        Returns a filtered queryset of `model` objects
        suitable for viewing by `profile`.
        """
        queryset = financial_models.LineItem.objects.all()
        queryset = self.filter_expense_lineitems(queryset, profile)
        queryset = self.filter_expense_queryset(queryset, filter_params)
        return queryset

    def get_context_data(self, *args, **kwargs):
        context = super(Expenses, self).get_context_data(*args, **kwargs)
        trip = context[self.context_object_name]

        # Add expense list to context
        filter_params = dict(trip=trip.pk)

        # LineItem queryset
        lineitem_queryset = self.get_filtered_queryset(
            self.request.user_profile,
            filter_params
        )
        lineitem_queryset = self.empty_date_first(lineitem_queryset)
        lineitem_queryset = (lineitem_queryset.filter()
                             .order_by(*LINEITEM_ORDERING))

        context['lineitem_list'] = lineitem_queryset
        context['lineitem_count'] = lineitem_queryset.count()
        context['lineitem_total'] = expense_utils.get_expenses_total(
            lineitem_queryset)

        if not is_ajax(self.request):
            # Use standalone template
            self.template_name = 'trip/includes/expenses_standalone.html'
        return context


class Charges(TripMixin, core_views.ObjPermissionMixin,
              invoice_utils.ChargeFilterMixin,
              generic.DetailView):
    """
    Return list of charges for a trip.
    """

    permission = 'view'
    template_name = 'trip/includes/charges_snippet.html'
    context_object_name = 'trip'

    def get_filtered_queryset(self, profile, filter_params):
        """
        Returns a filtered queryset of `model` objects
        suitable for viewing by `profile`.
        """
        queryset = financial_models.LineItem.objects.all()
        queryset = self.filter_invoice_lineitems(queryset, profile)
        # only include line items NOT associated with expenses
        queryset = queryset.filter(expensecharges=None)
        queryset = self.filter_invoice_queryset(queryset, filter_params)
        return queryset

    def get_context_data(self, *args, **kwargs):
        context = super(Charges, self).get_context_data(*args, **kwargs)
        trip = context[self.context_object_name]

        # Add invoice list to context
        filter_params = dict(trip=trip.pk)

        # LineItem queryset
        lineitem_queryset = (self.get_filtered_queryset(
            self.request.user_profile,
            filter_params
        ).order_by('tracked_object__start_date'))

        for lineitem in lineitem_queryset:
            if lineitem.amount:
                # Invert the credit for display.
                lineitem.amount = -lineitem.amount

        context['lineitem_list'] = lineitem_queryset
        context['lineitem_count'] = lineitem_queryset.count()
        context['lineitem_total'] = invoice_utils.get_charges_total(lineitem_queryset)

        if not is_ajax(self.request):
            # Use standalone template
            self.template_name = 'trip/includes/charges_standalone.html'
        return context

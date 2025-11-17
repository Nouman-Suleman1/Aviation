import json
import operator

from django import http
from django.conf import settings
from django.urls import reverse
from django.db.models.query import Q
from django.views.generic.edit import CreateView
from django.views import generic
from jsonit.views import AJAXFormMixin

from aviation.apps.financial.models import LineItem
from aviation.apps.expenses import utils as expense_utils
from aviation.apps.expenses.models import Expense
from aviation.apps.location.models import Location, Region
from aviation.apps.location.forms import LocationForm
from aviation.apps.location import utils
from aviation.apps.account.views import ClientOnlyMixin
from aviation.apps.track.models import TrackedObject
from aviation.apps.mru_location.models import MRULocation


class JSONResponseMixin(object):
    """
    JSON Response Mixin.

    Renders the given context to the browser with the
    mime type application/json
    """

    # pylint: disable=R0201
    def render_to_response(self, context, **kwargs):
        """ Sends response """
        content = json.dumps(context)
        return http.HttpResponse(
            content,
            content_type='application/json',
            **kwargs)


class LookupLocation(ClientOnlyMixin, JSONResponseMixin, generic.ListView):
    """
    Location Lookup view.

    The GET parameter `term` should be used to pass in terms that are
    being searched for.
    """
    model = Location

    def get_queryset(self):
        """ Get queryset """
        qs = Location.objects.select_related(
            'municipality', 'region', 'region__country') \
            .exclude(Q(municipality=None) | Q(main_code='INFLIGHT') |
                     Q(location_type=Location.RAILROAD_TYPE) |
                     Q(location_type=Location.HELIPORT_TYPE) |
                     Q(location_type=Location.CLOSED_TYPE))
        qs = qs.filter(
            Q(client__isnull=True) | Q(client=self.request.awarnys_client))

        qs = qs.filter(self.combine_as_AND(
            self.build_query_term_params('search_field')))
        return qs

    def build_query_term_params(self, containing_field):
        """Transforms the user query terms into a list of Q objects"""
        terms = self.request.GET.get('term', '').replace(',', '')
        terms = terms.replace('#', '')
        q_args = []
        if terms:
            for term in terms.lower().split():
                q_args.append(Q(**{'%s__icontains' % containing_field: term}))
        return q_args

    def combine_as_AND(self, qargs):
        """Takes a list of Q objects and converts to an AND Q object"""
        if not qargs:
            return Q()
        qobj = qargs.pop()
        for q in qargs:
            qobj &= q
        return qobj

    def get_expense_locations(self):
        """
        Returns Locations that have been used for an Expense type
        """
        qs = (LineItem.objects.all()
              .select_related('location'))
        qs = expense_utils.get_paid_and_unpaid_lineitems(qs)
        qs = expense_utils.exclude_payment_account_line_items(qs)
        qs = expense_utils.lineitems_for_client(
            qs, self.request.awarnys_client, include_drafts=settings.DEBUG)

        query_term = self.request.GET.get('term', '')

        if query_term.startswith('#'):
            term_parts = self.build_query_term_params('location__main_code')
        else:
            term_parts = self.build_query_term_params('location__search_field')

        # The reason for overriding order_by here is just so the distinct
        # statement doesn't complain. We don't care what order the expenses
        # objects are in since we're just interested in the associated
        # locations. distinct() cuts down on the size of the returned result
        # since many expenses use the same locations.

        lineitems = (qs.filter(self.combine_as_AND(term_parts))
                     .order_by('location')
                     .distinct('location'))

        return [(t.id, t.location) for t in lineitems
                if t.location and not t.location.main_code == 'INFLIGHT']

    def get(self, *args, **kwargs):
        """
        Override `generic.ListView` `get()` method.
        """
        query_term = self.request.GET.get('term', '')
        out = []
        used_partial_matches = []

        # Location should be displayed as <city>, <state> (<code>).
        # Country should be shown if this is a non-US location.
        make_suggest_item = lambda x: {
            'value': x.id,
            'label': utils.process_location_value(x)}

        # get locations for existing expenses
        expense_locations_info = self.get_expense_locations()
        expense_locations = [t[1] for t in expense_locations_info]

        if query_term.startswith("#"):
            query_field = 'location__main_code'
            end_field = 'end_location__main_code'
            start_field = 'start_location__main_code'
        else:
            query_field = 'location__search_field'
            end_field = 'end_location__search_field'
            start_field = 'start_location__search_field'

        # look through line items related to client expenses that
        # specify a location
        term_parts = self.build_query_term_params(query_field)
        line_items = LineItem.objects \
            .select_related('location') \
            .filter(transaction__transaction_expense__client=self.request.awarnys_client) \
            .exclude(location=None) \
            .filter(self.combine_as_AND(term_parts))
        line_item_locations = [li.location for li in line_items \
                               if not li.location.main_code == 'INFLIGHT']

        # get locations used in trips - a combination of start or end
        # locations that match
        legs = (TrackedObject.objects
                .for_client(self.request.awarnys_client)
                .active()
                .filter(category__slug='leg')
                )
        start_location_parts = self.build_query_term_params(
            start_field)
        leg_start_locs = [leg.start_location for leg in
                          legs.select_related('start_location')
                              .filter(self.combine_as_AND(start_location_parts))
                          if leg.start_location
                          and not leg.start_location.main_code == 'INFLIGHT']
        end_location_parts = self.build_query_term_params(
            end_field)
        leg_end_locs = [leg.end_location for leg in
                        legs.select_related('end_location')
                            .filter(self.combine_as_AND(end_location_parts))
                        if leg.end_location
                        and not leg.end_location.main_code == 'INFLIGHT']

        distinct_used_locations = set(expense_locations +
                                      line_item_locations +
                                      leg_start_locs +
                                      leg_end_locs)

        if query_term.startswith("#"):
            # if this is an airport code search denoted by the hash
            # strip the hash and query only main_code
            term = query_term.replace("#", "")
            qs = Location.objects.select_related(
                'municipality', 'region', 'region__country') \
                .exclude(Q(municipality=None) | Q(main_code='INFLIGHT') |
                         Q(location_type=Location.RAILROAD_TYPE) |
                         Q(location_type=Location.HELIPORT_TYPE) |
                         Q(location_type=Location.CLOSED_TYPE))
            exact_match = qs.filter(main_code__iexact=term)
            partial_match = qs.filter(main_code__icontains=term)

            if distinct_used_locations:
                # remove any partial matches that exist in used locations
                # and add to used_partial_matches
                if partial_match:
                    iter_partial_match = partial_match
                    partial_match = set(partial_match)
                    for loc in iter_partial_match:
                        if loc in distinct_used_locations:
                            # remove location from distinct_used_location list
                            distinct_used_locations.remove(loc)
                            # remove location from partial_match list
                            partial_match.remove(loc)
                            # add location to used_partial_matches
                            used_partial_matches.append(loc)
                ordered_used_locations = sorted(list(distinct_used_locations)[:10],
                                                key=operator.attrgetter('municipality.name'))
            else:
                ordered_used_locations = []

            out = [make_suggest_item(loc) for loc in ordered_used_locations]

            # if there is a martial match with an airport code,
            # format a list item and remove it from out, then put first in list
            ordered_partial_match = sorted(list(partial_match)[:10],
                                           key=operator.attrgetter('municipality.name'))
            utils.process_matches(ordered_partial_match, out)

            # if there is a martial match for a location that has been used in
            # any of the distinct_used_locations list, move those to the top
            # before any exact matches
            ordered_distinct_partial_match = sorted(list(used_partial_matches)[:10],
                                                    key=operator.attrgetter('municipality.name'))
            utils.process_matches(ordered_distinct_partial_match, out)

            # if there is an exact match with an airport code,
            # format a list item and remove it from out, then put first in list
            # above partial matches
            ordered_exact_match = sorted(list(exact_match)[:15],
                                         key=operator.attrgetter('municipality.name'))
            utils.process_matches(ordered_exact_match, out)
        else:
            qs = self.get_queryset()
            exact_match = qs.filter(main_code__iexact=query_term)
            partial_match = qs.filter(main_code__icontains=query_term)
            city_match = qs.filter(municipality__name__istartswith=query_term)

            if distinct_used_locations:
                # remove any partial matches that exist in used locations
                # and add to used_partial_matches
                if partial_match:
                    iter_partial_match = partial_match
                    partial_match = set(partial_match)
                    for loc in iter_partial_match:
                        if loc in distinct_used_locations:
                            # remove location from distinct_used_location list
                            distinct_used_locations.remove(loc)
                            # remove location from partial_match list
                            partial_match.remove(loc)
                            # add location to used_partial_matches
                            used_partial_matches.append(loc)
                ordered_used_locations = sorted(list(distinct_used_locations)[:10],
                                                key=operator.attrgetter('municipality.name'))
            else:
                ordered_used_locations = []

            out = [make_suggest_item(loc) for loc in ordered_used_locations]
            if qs:
                ordered_general_locations = sorted(list(qs[:5]),
                                                   key=operator.attrgetter('municipality.name'))
                for _loc in ordered_general_locations:
                    loc = make_suggest_item(_loc)
                    if loc not in out:
                        out.append(loc)

            # make sure In Flight location can rise above the noise
            # if it seems like that's what they are searching for
            if query_term.lower() in 'inflight' \
                    or query_term.lower() in 'in flight':
                out.insert(0, make_suggest_item(
                    Location.objects.get(main_code='INFLIGHT')))

            # if a city starts with the search term, put it hirhger in list
            ordered_city_match = sorted(list(city_match),
                                        key=operator.attrgetter('municipality.name'))
            utils.process_matches(ordered_city_match, out)

            # if there is a martial match with an airport code,
            # format a list item and remove it from out, then put first in list
            ordered_partial_match = sorted(list(partial_match),
                                           key=operator.attrgetter('municipality.name'))
            utils.process_matches(ordered_partial_match, out)

            # if there is a martial match for a location that has been used in
            # any of the distinct_used_locations list, move those to the top
            # before any exact matches
            ordered_distinct_partial_match = sorted(list(used_partial_matches),
                                                    key=operator.attrgetter('municipality.name'))
            utils.process_matches(ordered_distinct_partial_match, out)

            # if there is an exact match with an airport code,
            # format a list item and remove it from out, then put first in list
            # above partial matches
            ordered_exact_match = sorted(list(exact_match),
                                         key=operator.attrgetter('municipality.name'))
            utils.process_matches(ordered_exact_match, out)

            mru_locations = [x.location for x in (MRULocation
                                                  .objects
                                                  .filter(client=self.request.awarnys_client)
                                                  .filter(Q(location__main_code__icontains=query_term)
                                                          | Q(location__name__icontains=query_term)
                                                          | Q(location__municipality__name__icontains=query_term)
                                                          )
                                                  )
                             ]
            utils.process_matches(list(mru_locations), out)

        return self.render_to_response(out)


class LookupRegion(ClientOnlyMixin, JSONResponseMixin, generic.ListView):
    """
    Lookup regions using a `q` GET parameter.
    """
    model = Region

    def get_queryset(self):
        """
        Override `get_queryset`
        """
        qs = Region.objects.all()
        terms = self.request.GET.get('q')

        if terms:
            for term in terms.lower().split():
                qs = qs.filter(name__icontains=term)
        return qs

    def get(self, *args, **kwargs):
        """
        Override `generic.ListView`'s `get()` method
        """
        qs = self.get_queryset()
        out = list()

        for i in qs.prefetch_related('country'):
            out.append({'id': i.id, 'name': i.verbose_name()})
        return self.render_to_response(out)


class MunicipalityForRegion(
    ClientOnlyMixin, JSONResponseMixin, generic.ListView):
    """
    Lookup municipalities for a given region.

    The primary key of a region should be passed to the `region`
    GET parameter.  A JSON object over municipalities within the
    region will be returned.
    """
    model = Location

    def get_queryset(self):
        """
        Override `get_queryset`
        """
        region = self.request.GET.get('region')

        if not region:
            return Location.objects.none()

        return Location.objects \
            .filter(location_type=Location.MUNICIPALITY_TYPE) \
            .filter(region__pk=region)

    def get(self, *args, **kwargs):
        """
        Override `get`
        """
        qs = self.get_queryset()
        out = list()

        for i in qs.prefetch_related('region__country'):
            out.append({'id': i.id, 'name': i.verbose_name()})

        return self.render_to_response(out)


class CreateLocation(ClientOnlyMixin, AJAXFormMixin, CreateView):
    """
    Create Location view.

    It is assumed this view will be called with GET & POST requests
    from AJAX, however it should work with regular requests as well.
    """
    template_name = 'location/new.html'
    model = Location
    form_class = LocationForm
    ajax_redirect = False

    def get_success_url(self):
        return reverse('dashboard-dashboard')

    def get_form(self, *args, **kwargs):
        form = super(CreateLocation, self).get_form(self.form_class)
        form.instance.client = self.request.awarnys_client
        return form

    def get_form_kwargs(self):
        """ Send client to the form as a keyword argument. """
        kwargs = super(CreateLocation, self).get_form_kwargs()
        kwargs.update({'client': self.request.awarnys_client})
        return kwargs

    def get_json_details(self, details):
        """
        Called by JsonIt and returned if this is an ajax request.
        """
        json_details = {}
        json_details.update({
            'id': self.object.id,
            'name': self.object.verbose_name(),
        })
        json_details.update(
            super(CreateLocation, self).get_json_details(details))
        return json_details

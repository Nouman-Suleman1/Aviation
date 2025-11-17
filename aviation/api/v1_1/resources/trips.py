import datetime
import json

from django.urls import path as url

from tastypie.authorization import Authorization

from aviation.api.v1_1.resources.clients import ClientBaseResource
from aviation.api.v1_1.resources.core import (
    JSONAPIResponse,
    AddOrEditAPIResource,
)
from aviation.api.v1_2.resources import discussions as discussion_resource
from aviation.apps.trip import (
    utils as trip_utils,
    views as trip_views,
)
from aviation.apps.vehicles import utils as vehicle_utils
from aviation.apps.authorization import tastypie_auth
from aviation.apps.core.utils import date_format, validate_pos_num, slice_queryset, get_query_param
from aviation.apps.track.models import TrackedObject


class TripsResource(ClientBaseResource):

    class Meta:
        resource_name = 'trips'
        object_class = TrackedObject
        fields = ['title', 'description', 'id', 'code']
        authentication = tastypie_auth.JWTTokenAuthentication()
        authorization = Authorization()  # allow GET/PUT/POST/DELETE/PATCH
        include_resource_uri = False

    def dehydrate(self, bundle):
        bundle.data['start_date'] = date_format(bundle.obj.start_date)
        bundle.data['end_date'] = date_format(bundle.obj.end_date)

        trip_info = trip_utils.TripInfo(bundle.obj)
        aircraft = []
        if trip_info.aircraft:
            aircraft = [str(vehicle_utils.AircraftInfo(ac))
                        for ac in trip_info.aircraft]
        bundle.data['aircraft'] = aircraft

        # attachments
        if bundle.obj.attachments.count() > 0:
            bundle.data['has_attachments'] = True
        else:
            bundle.data['has_attachments'] = False

        return bundle

    def obj_get_list(self, bundle, **kwargs):
        """
        GET /trips/
        Returns 403 Forbidden if lookup returns failure
        """
        try:
            trips = trip_views.List(request=bundle.request).get_queryset()
            return trips
        except:
            raise self.http_forbidden(bundle.request)
    # TODO - Remove prints
    def get_full_list(self, request, **kwargs):
        print(f'request.user_profile: {request.user_profile}')
        print(f'request.GET: {request.GET}')
        start_date = None
        if 'start_date' in request.GET:
            start_date = request.GET['start_date']
            start_date = datetime.datetime.strptime(start_date, '%Y-%m-%d').date()

        end_date = None
        if 'end_date' in request.GET:
            end_date = request.GET['end_date']
            end_date = datetime.datetime.strptime(end_date, '%Y-%m-%d').date()

        before_id = get_query_param(request, 'before_id', None)
        page_size = get_query_param(request, 'page_size', 20)
        page = get_query_param(request, 'page', 1)

        trips = trip_utils.get_all_trips(
            request.user_profile, None, start_date, end_date, before_id)
        trip_json = []
        trips_list = slice_queryset(trips.get('recent'), page, page_size)

        for trip in trips_list:
            trip_json.append(trip_utils.TripInfo(trip).serialize())

        return JSONAPIResponse(request, {'trips': trip_json})

    def dispatch_list(self, request, **kwargs):
        """
        POST /trips/<trip_id>/
        @status 201 'created'
        @status 400 'missing expected fields' or 'bad request'
        @status 404 'error' creating expense

        Expected POST JSON body for creating new trip/legs:
        {
          "title" : "Kyle's Adventure",
          "code" : "DDMMMYYYY-AAAAA-APC-APC-DDMMMYYYY",
          "description" : "Traveling the canyons.",
          "collaborators": [<id1>, <id2>],
          "discussion": {"comment": "text here"},
          "last_modified": <yyyy-mm-dd>
          "legs": [
          {
            "rank": <integer_value_order_of_legs_within_trip>,
            "end_date": <yyyy-mm-dd>,
            "start_date": <yyyy-mm-dd>,
            "start_location": <location_pk>,
            "end_location": <location_pk>,
            "asset_used": <tracked_object.pk>,
            "invoicee": <invoicee.pk>,
            "passengers": <list of passenger ids>,
            "non_client_passengers": <list of strings>,
            "pilots": <list of pilot ids>
          },
          ]
        }
        """
        # Manually authenticate/authorize, as dispatch request
        # has not traversed typical auth chains.
        self.is_authenticated(request)

        # CREATE and UPDATE trip
        if request.method == 'POST':
            # lookup existing trip, if exists
            existing_trip = None
            if 'pk' in kwargs:
                existing_trip = TrackedObject\
                    .objects.get(id=kwargs['pk'])

            # update collaborators, discussion, attachments
            json_data = (
                AddOrEditAPIResource(request, kwargs, obj=existing_trip)
                .update_all()
            )

            # Manipulate the POST JSON request
            # to Awarnys internal QueryDict format.
            try:
                POST = self.transform_post_trip_json(request,
                                                     trip=existing_trip)
                request.POST = POST
                # set header to receive JSON response from views
                request.META['HTTP_X_REQUESTED_WITH'] = 'XMLHttpRequest'
            except Exception as e:
                json_data['status'] = 'missing expected fields'
                return self.json_response(json_data, 400)

            # Make internal POST request to Trip Add view.
            try:
                add_view = trip_views.Add(request=request, kwargs=kwargs)
                # make Internal POST request, receive JSON response
                # Check the status code to determine API response;
                # 302 is success from internal call as it issues
                # a redirect to the detail view of the created object.
                add_view.post(request, kwargs)
                view_json = add_view.get_json_details({})
                return self.json_response(view_json,
                                          view_json.get('status_code'))
            except:
                json_data['status'] = 'error'
                status_code = 404
                return self.json_response(json_data, status_code)
        else:
            return super(TripsResource, self)\
                .dispatch_list(request, **kwargs)

    def get_leg_with_id(self, legs, leg_id):
        """
        Given list of legs, return the leg dictionary with given id.
        """
        for leg in legs:
            if isinstance(leg, dict):
                if leg['id'] == leg_id:
                    return leg
            else:
                if leg.id == leg_id:
                    leg_dict = {
                        'id': leg.id,
                        'rank': leg.rank or 0
                    }
                    return leg_dict

    def transform_post_trip_json(self, request, trip=None):
        """
        Convenience transformation of Awarnys API POST JSON
        to expected internal QueryDict format.
        """
        # store reference to POST JSON for conversion
        json_data = json.loads(request.body.decode())

        # mutable QueryDict object
        POST = request.POST.copy()

        # Legs transform
        legs = json_data.get('legs', [])

        # Lookup existing legs, if trip exists
        existing_leg_ids = []
        updated_leg_ids = []
        TOTAL_FORM_COUNT = 0

        if trip is not None:
            # determine existing leg ids
            existing_leg_ids = [leg.id
                                for leg in trip_utils.TripInfo(trip).legs]
            if len(legs) == 0:
                updated_leg_ids = []
            else:
                for leg in legs:
                    leg_id = leg.get('id', None)
                    if leg_id is not None:
                        updated_leg_ids.append(leg_id)

        DELETED_LEG_COUNT = 0
        # if existing legs exist
        if len(existing_leg_ids) > 0:
            # determine which legs need delete value added to them
            for existing_id in existing_leg_ids:
                if existing_id in updated_leg_ids:
                    # legs from API we wish to keep
                    leg_dict = self.get_leg_with_id(legs, existing_id)
                else:
                    # legs from DB to be deleted
                    leg_dict = self.get_leg_with_id(
                        trip_utils.TripInfo(trip).legs, existing_id)

                # update existing leg id
                POST.update({('children-%i-id' % leg_dict['rank']):
                             existing_id})

                # set value for to be deleted leg
                if existing_id not in updated_leg_ids:
                    DELETED_LEG_COUNT = DELETED_LEG_COUNT + 1
                    POST.update({('children-%i-DELETE' % leg_dict['rank']):
                                 'true'})
        # create new legs or update existing values
        if len(legs) > 0:
            for ix in range(len(legs)):
                TOTAL_FORM_COUNT = TOTAL_FORM_COUNT + 1
                leg = legs[ix]
                start_date = leg.get('start_date', '')  # fmt: "2012-07-05"
                start_location = leg.get('start_location', '')  # location ID
                end_date = leg.get('end_date', '')
                end_location = leg.get('end_location', '')
                passengers = leg.get('passengers', [])  # list of IDs
                ncp = leg.get('non_client_passengers', [])  # string list
                pilots = leg.get('pilots', [])  # list of IDs
                aircraft = leg.get('aircraft', '')  # association ID
                invoicee = leg.get('invoicee', '')  # BillingInfo ID
                engine_hours = leg.get('engine_hours', '')
                rank = leg.get('rank', '')  # for ordering legs

                POST.update({
                    ('children-%i-rank' % ix): rank,
                    ('children-%i-active' % ix): True,
                    ('children-%i-start_location' % ix): start_location,
                    ('children-%i-end_location' % ix): end_location,
                    ('children-%i-start_date' % ix): start_date,
                    ('children-%i-end_date' % ix): end_date,
                    ('children-%i-invoicee' % ix): invoicee,
                    ('children-%i-asset_used' % ix): aircraft,
                    ('children-%i-engine_hours' % ix): engine_hours
                })
                # passengers
                if len(passengers) > 0:
                    POST.setlist('children-%i-passengers' % ix,
                                 [str(id) for id in passengers])
                # carriage-return newline separated non_client_passengers list
                ncp_string = "\r\n".join([x for x in ncp])

                # non_client_passengers
                ncp_key = 'children-%i-non_client_passengers'
                POST.setlist(ncp_key % ix, [ncp_string])
                # pilots
                POST.setlist('children-%i-pilots' % ix, [str(id)
                                                         for id in pilots])
        # deleted attachments
        if 'attachments-delete' in json_data:
            deleted = json_data.get('attachments-delete', [])
            POST.setlist('attachments-delete', deleted)

        # Trip transform
        POST.update({
            'client': request.user_profile.client,
            'children-TOTAL_FORMS': TOTAL_FORM_COUNT + DELETED_LEG_COUNT,
            'children-INITIAL_FORMS': len(existing_leg_ids),
            'children-MAX_NUM_FORMS': '',
            'title': json_data.get('title', ''),
            'description': json_data.get('description', '')
        })
        if 'id' in json_data:
            POST.update({'id': json_data['id']})
        return POST

    def get_detail(self, request, **kwargs):
        """
        GET /trips/<trip_pk>/
        Returns full details about a particular trip.
        """
        # Manually authenticate/authorize, as dispatch request
        # has yet traversed typical auth chains.
        self.is_authenticated(request)

        trip = trip_utils.get_trip_detail_for_profile(
            request.user_profile, kwargs['pk'])
        trip_info_json = trip_utils.TripInfo(trip).serialize()
        return JSONAPIResponse(request, trip_info_json)

    def dispatch_detail(self, request, **kwargs):
        """
        POST /trips/<trip_pk>/
        Updates trip using same expected POST body as new trip.
        """
        if request.method == 'POST':
            return self.dispatch_list(request, **kwargs)
        elif request.method == 'DELETE':
            # Manually authenticate/authorize, as dispatch request
            # has yet traversed typical auth chains.
            self.is_authenticated(request)

            json_data = {}
            try:
                trip = trip_utils.get_trip_detail_for_profile(
                    request.user_profile, kwargs['pk'])
                trip.delete()
                json_data['status'] = 'deleted trip: %s' % kwargs['pk']
                status_code = 201
            except:
                json_data['status'] = 'trip does not exist'
                status_code = 410
            return self.json_response(json_data, status_code)
        else:
            return super(TripsResource, self)\
                .dispatch_detail(request, **kwargs)

    def post_discussion(self, request, pk, **kwargs):
        # Manually authenticate/authorize, as dispatch request
        # has not traversed typical auth chains.
        self.is_authenticated(request)

        try:
            trip = TrackedObject.objects.get(id=pk, category__slug='trip')
        except TrackedObject.DoesNotExist:
            return self.json_response(
                {'status': 'error', 'message': 'trip not found'},
                404)

        json_data = json.loads(request.body)
        json_data, status_code = discussion_resource.post_discussion(
            trip, request.user_profile, json_data, **kwargs)

        return self.json_response(json_data, status_code)

    def alter_list_data_to_serialize(self, request, data_dict):
        request.resource_name = TripsResource().Meta.resource_name
        return super(TripsResource, self)\
            .alter_list_data_to_serialize(request, data_dict)

    def prepend_urls(self):
        resource = "(?P<resource_name>%s)" % self._meta.resource_name
        return [url(r"^%s/(?P<pk>\d+)/discussions/$" %
                    resource,
                    self.wrap_view('post_discussion'),
                    name="api_post_discussion"),
                url(r"^%s/$" %
                    resource,
                    self.wrap_view('dispatch_list'),
                    name="api_dispatch_list"),
                url(r"^%s/(?P<pk>\d+)/$" %
                    resource,
                    self.wrap_view('dispatch_detail'),
                    name="api_dispatch_detail"),
                url(r"^%s/all/$" %
                    resource,
                    self.wrap_view('get_full_list'),
                    name="get_full_list")
            ]

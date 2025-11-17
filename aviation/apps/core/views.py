import os
import time
from datetime import datetime
import json

from django.shortcuts import get_object_or_404, render
from django.http import JsonResponse, Http404
from django.template.loader import render_to_string

from django import http
from django.contrib import messages
from django.contrib.contenttypes.models import ContentType
from django.contrib import auth
from aviation.apps.core.exceptions import Bail
from actstream.models import Action
from aviation.apps.track.models import TrackedObject
from aviation.apps.expenses.models import Expense
from aviation.apps.account.models import Client
from aviation.apps.location.models import Location

#BailMixin class is unchanged as it is being used in the other views
class BailMixin(object):
    def dispatch(self, request, *args, **kwargs):
        try:
            return super(BailMixin, self).dispatch(request=request,
                                                   *args, **kwargs)
        except Bail as e:
            if e.msg:
                messages.error(request, e.msg)
            return http.HttpResponseRedirect(e.url)

# Utility function to replace BailMixin
def handle_exception(view_func):
    def wrapper(request, *args, **kwargs):
        try:
            return view_func(request, *args, **kwargs)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    return wrapper

@handle_exception
def refresh_activities(request, app, model, pk):
    content_type = get_object_or_404(ContentType, app_label=app, model=model)
    obj = get_object_or_404(content_type.model_class(), pk=pk)
    history = Action.objects.for_object(obj)

    title = render_to_string('includes/activity-title.html', {'count': history.count()})

    latest = request.GET.get('latest')
    if latest:
        history = history.filter(pk__gt=latest)

    contents = render_to_string('activity/activity-refresh.html', {'history': history})

    data = {
        'title': title,
        'latest': history and list(history)[0].pk or None,
        'contents': contents,
    }
    return JsonResponse(data)

@handle_exception
def ping(request):
    timeout = int(os.environ.get('AUTO_LOGOUT_DELAY', 0))

    if request.session.get('remember_me'):
        return JsonResponse({'is_logged_in': True, 'remember_me': True})

    if 'sessionid' not in request.COOKIES:
        return JsonResponse({'is_logged_in': False})

    now_int = time.mktime(datetime.now().timetuple())
    last_touch_int = time.mktime(request.session.get('last_touch', datetime(1970, 1, 1)).timetuple())

    expire_int = now_int - last_touch_int

    if expire_int > timeout:
        auth.logout(request)
        request.session.pop('last_touch', None)
        request.COOKIES.pop('sessionid', None)
        return JsonResponse({
            'session_expiry_warning': False,
            'session_expiry': True,
            'is_logged_in': False,
            'expire_in': expire_int
        })

    return JsonResponse({'is_logged_in': True, 'expire_in': expire_int})

@handle_exception
def get_trip_code(request):
    request_body = json.loads(request.body.decode('utf-8'))
    trip_data = request_body['data']

    start_date, end_date, ac = None, None, {}

    for leg in trip_data['legs']:
        asset_used = TrackedObject.objects.get(id=leg['asset_used'])
        ac_tail = asset_used.tail_number

        start_location = Location.objects.get(id=leg['start_location']['id']).main_code
        ac[ac_tail] = [start_location]

        end_location = Location.objects.get(id=leg['end_location']['id']).main_code
        ac[ac_tail].append(end_location)

        if leg.get('start_date'):
            start_date = min(start_date or leg['start_date'], leg['start_date'])
        if leg.get('end_date'):
            end_date = max(end_date or leg['end_date'], leg['end_date'])

    start_date = datetime.strptime(start_date, '%Y-%m-%d')
    end_date = datetime.strptime(end_date, '%Y-%m-%d')

    code = TrackedObject.compile_trip_code(start_date, end_date, ac)
    return JsonResponse({'code': code})

@handle_exception
def memorized_exists(request):
    request_body = json.loads(request.body.decode('utf-8'))
    expense_data = request_body['data']

    name_exists = Expense.objects.filter(
        client_id=expense_data['client'],
        memorized_name=expense_data['memorized_name'],
        memorized=True).exists()

    memorized_exists = Expense.objects.filter(
        client_id=expense_data['client'],
        payee=expense_data['payee'],
        memorized=True).exists()

    return JsonResponse({'memorized_exists': memorized_exists, 'name_exists': name_exists})

@handle_exception
def replace_memorized(request):
    request_body = json.loads(request.body.decode('utf-8'))
    expense_data = request_body['data']

    memorized_objects = Expense.objects.filter(
        client_id=expense_data['client'], payee=expense_data['payee'], memorized=True)

    for expense in memorized_objects:
        expense.delete()

    return JsonResponse({'expenses_replaced': True})

@handle_exception
def rename_memorized(request):
    request_body = json.loads(request.body.decode('utf-8'))
    expense_data = request_body['data']

    client = get_object_or_404(Client, slug=expense_data['client_slug'])
    client_id = client.id

    name_exists = Expense.objects.filter(
        client_id=client_id,
        memorized_name=expense_data['memorized_name'],
        memorized=True).exists()

    if name_exists:
        return JsonResponse({'name_exists': name_exists})

    try:
        memorized_expense = Expense.objects.get(id=expense_data['memorized_id'])
        memorized_expense.memorized_name = expense_data['memorized_name']
        memorized_expense.save()
    except Expense.DoesNotExist:
        raise Http404("Expense does not exist")

    return JsonResponse({'expense_renamed': True})

@handle_exception
def delete_memorized(request):
    request_body = json.loads(request.body.decode('utf-8'))
    expense_data = request_body['data']

    memorized_expense = get_object_or_404(Expense, id=expense_data['memorized_id'])
    memorized_expense.delete()

    client = get_object_or_404(Client, slug=expense_data['client_slug'])

    expenses_remaining = Expense.objects.filter(client_id=client.id, memorized=True).exists()

    return JsonResponse({'expense_deleted': True, 'expenses_remaining': expenses_remaining})

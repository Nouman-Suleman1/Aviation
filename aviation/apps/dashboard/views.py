from django import http
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.shortcuts import redirect, render
from django.conf import settings
import json
from aviation.apps.core.models import SystemComment
from aviation.apps.dashboard import utils as dashboard_utils
from aviation.apps.dashboard import forms
from aviation.apps.account.models import ClientProfile
from django.urls import reverse
import logging

logger = logging.getLogger(__name__)

def dashboard_view(request, panel=None):
    """
    Function-based view to display the dashboard.
    The view handles expenses, bills, invoices, trips, and review panels.
    """
    if not request.user.is_authenticated:
        url = '{0}?next={1}'.format(settings.LOGIN_URL, request.path)
        return redirect(url)

    if not hasattr(request, 'user_profile') or request.user_profile is None:
        if len(request.awarnys_client_list['client_list']) == 1:
            # no choice to be made, switch to the only client
            return dashboard_utils.redirect_to_client(
                request, request.awarnys_client_list['client_list'][0].slug)
        else:
            # handle the case where redirect_to_non_client is not present
            return redirect(reverse('choose-client'))

    paginate_by = 10
    latest_panel = request.session.get('awarnys-dashboard', 'expenses')

    if panel == 'invoices' and not request.awarnys_service_level.has_invoicing:
        raise http.Http404()

    form_user_pk = request.GET.get('profiles', '')

    if request.user_profile and hasattr(request.user_profile, 'permissions'):
        can_admin = 'edit' in request.user_profile.permissions
    else:
        can_admin = False

    if form_user_pk and can_admin:
        request.session['dash_user'] = form_user_pk

    session_dash_user = request.session.get('dash_user')
    if session_dash_user:
        if session_dash_user == request.user_profile.pk:
            user_profile = request.user_profile
        else:
            try:
                user_profile = ClientProfile.objects.get(pk=session_dash_user)
            except ClientProfile.DoesNotExist:
                user_profile = request.user_profile
    else:
        user_profile = request.user_profile

    if user_profile.client != request.awarnys_client:
        user_profile = request.user_profile

    if not panel:
        panel = latest_panel

    if panel == 'review' and not user_profile.executive_reviewer:
        panel = 'expenses'

    ctx = {
        'allow_preview': False,
        'panel': panel,
        'form': forms.DashboardUserForm(request=request, initial=user_profile),
        'viewing_as': user_profile
    }

    ctx['expense_count'] = dashboard_utils.get_expense_count(user_profile)
    ctx['bill_count'] = dashboard_utils.get_bill_count(user_profile)
    ctx['invoices_count'] = dashboard_utils.get_invoice_count(user_profile)
    ctx['trip_count'] = dashboard_utils.get_trip_count(user_profile)
    ctx['unapproved_count'] = dashboard_utils.get_review_unapproved_count(user_profile)

    logger.info("Getting panel data: {}".format(panel))

    if panel == 'expenses':
        expenses = dashboard_utils.get_expenses(user_profile)
        paginator = Paginator(expenses, paginate_by)
        page = request.GET.get('page')

        try:
            expenses = paginator.page(page)
        except PageNotAnInteger:
            expenses = paginator.page(1)
        except EmptyPage:
            expenses = paginator.page(paginator.num_pages)

        ctx['expenses'] = expenses

        logger.info("Getting attachments")
        for expense in ctx['expenses']:
            attachment_list = [attachment.filename for attachment in expense.attachments.all()]
            expense.attachment_names = ',\n'.join(attachment_list)
        logger.info("Got attachments")
        return render(request, 'dashboard/expenses.html', ctx)

    elif panel == 'bills':
        ctx['bills'] = dashboard_utils.get_bills(user_profile)
        return render(request, 'dashboard/bills.html', ctx)

    elif panel == 'invoices':
        ctx['invoices'] = dashboard_utils.get_invoices(user_profile)
        return render(request, 'dashboard/invoices.html', ctx)

    elif panel == 'trips':
        ctx['trips'] = dashboard_utils.get_trips(user_profile)
        return render(request, 'dashboard/trips.html', ctx)

    elif panel == 'review':
        review_items, unapproved_count = dashboard_utils.get_review(user_profile)
        ctx['review_items'] = review_items
        ctx['unapproved_count'] = unapproved_count
        return render(request, 'dashboard/review.html', ctx)

    return render(request, 'dashboard/dashboard.html', ctx)

def set_time_zone(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        time_zone = data['timezone']
        request.session['time_zone'] = time_zone
    return redirect("/")

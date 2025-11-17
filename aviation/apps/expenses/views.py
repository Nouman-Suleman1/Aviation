"""
Awarnys expenses views.
"""
import json, datetime

from django import http
from django.contrib import messages
from django.core.exceptions import ObjectDoesNotExist
from django.core.exceptions import MultipleObjectsReturned
from django.core.serializers.json import DjangoJSONEncoder
from django.urls import reverse
from django.db import connection
from django.db.models import Q
from django.forms.models import inlineformset_factory
from django.shortcuts import redirect
from django.template.loader import render_to_string, get_template
from django.utils.timezone import now
from django.utils.translation import gettext, gettext_lazy as _
from django.views import generic
from django.views.generic.detail import SingleObjectMixin, SingleObjectTemplateResponseMixin
from django.views.generic.edit import FormMixin, ProcessFormView
from django.shortcuts import render
from django.http import HttpRequest
from django.contrib.auth.decorators import login_required

from actstream import action
from jsonit.views import AJAXFormMixin, AJAXMixin

from aviation.api.v1_2.serializers.review import BaseExecReviewSerializer
from aviation.apps.client.forms import InvoiceeChoicesMixin
from aviation.apps.execreview import utils as execreview_utils
from aviation.apps.expenses import forms, models, utils
from aviation.apps.expenses.models import Expense, Payment
from aviation.apps.invoices import utils as invoice_utils

from aviation.apps.account.views import ClientOnlyMixin, ObjPermissionMixin
from aviation.apps.enterprise.models import BillingInfo
from aviation.apps.financial import models as financial_models
from aviation.apps.financial import utils as financial_utils
from aviation.apps.notifications import models as notification_models
from aviation.apps.track import models as track_models
from aviation.apps.utils import changes, record_history
from aviation.apps.utils.forms import get_form_kwargs
from aviation.apps.utils.generic_views import AddOrEditView
from aviation.apps.location import models as location_models
from aviation.apps.utils.utils import is_ajax

import logging

logger = logging.getLogger(__name__)


LINEITEM_ORDERING = (
    '-date',
    'tracked_object__category__slug',
    'tracked_object__tail_number',
    'tracked_object__code',
    'tracked_object__title',
    'account__account_type',
    '-transaction__transaction_expense__date_submitted',
    '-transaction__transaction_expense__date_created',
)


class ExpenseMixin(ClientOnlyMixin):
    """
    Base mixin class for expense views.
    """
    draft = False
    model = models.Expense
    context_object_name = 'expense_list'

    def get_queryset(self):
        """
        Return a queryset of transactions this profile can view.
        """
        qs = (models.Expense.objects.for_profile(self.request.user_profile))
        return qs

    def get_context_data(self, *args, **kwargs):
        """
        Add transaction_count to the template context.
        """
        context = super(ExpenseMixin, self).get_context_data(*args, **kwargs)
        context['expense_count'] = self.get_queryset().count()
        return context


class LineItemMixin(ClientOnlyMixin, utils.ExpenseFilterMixin):
    """
    Base mixin class for lineitem views.
    """

    def get_queryset(self):
        """
        Return a queryset of line items this profile can view.
        """
        queryset = super(LineItemMixin, self).get_queryset()
        queryset = self.filter_expense_lineitems(queryset,
                                                 self.request.user_profile)
        return queryset


class List(LineItemMixin, generic.ListView):
    """
    Show a list of expense line items in response to an AJAX request.
    Non-AJAX request returns rendered template without any list.
    """
    template_name = 'expenses/expense_list.html'
    model = financial_models.LineItem
    paginate_by = 50
    context_object_name = 'lineitem_list'

    def get_queryset(self):
        """
        Return the Queryset for this view.

        If FilterForm is valid, then the queryset will be filtered down
        appropriately.

        """
        # If we've already done the hard work here, reuse the queryset.
        if getattr(self, 'queryset', None) is not None:
            return self.queryset

        query_dict = self.request.GET.copy()
        if self.request.GET.get('amount'):
            query_dict['amount'] = \
                financial_utils.normalize_amount(self.request.GET['amount'])

        self.filter_form = forms.ExpenseFilterForm(
            profile=self.request.user_profile,
            client=self.request.awarnys_client,
            data=query_dict)

        # Only return results for an AJAX request.
        # This code must follow self.filter_form assignment.
        if not is_ajax(self.request):
            return self.model.objects.none()

        queryset = super(List, self).get_queryset()

        if self.filter_form.is_valid():
            filter_params = self.filter_form.cleaned_data
            queryset = self.filter_expense_queryset(queryset, filter_params)
        else:
            filter_params = {}

        queryset = self.empty_date_first(queryset)

        submitted_status = filter_params.get('submitted_status')
        if submitted_status == 'draft':
            queryset = utils.lineitems_draft(queryset)
        elif submitted_status == 'submitted':
            queryset = utils.lineitems_submitted(queryset)
        queryset = queryset.filter().order_by(*LINEITEM_ORDERING)
        self.queryset = queryset

        return queryset

    def get_context_data(self, *args, **kwargs):
        """
        Add in the transaction queryset and totals to the context data.
        """
        if not is_ajax(self.request):
            # Fool MultipleObjectMixin.get_context_data
            # If there's a ``page`` request param AND pagination is expected
            # AND the queryset is empty, things come to a halt.
            # This workaround temporarily says "no pagination needed"
            # so that the regular GET request can continue without meeting
            # those conditions
            orig_paginate_by = self.paginate_by
            self.paginate_by = None
            context = super(List, self).get_context_data(*args, **kwargs)
            self.paginate_by = orig_paginate_by
        else:
            context = super(List, self).get_context_data(*args, **kwargs)

        context['form'] = self.filter_form

        if is_ajax(self.request):
            context['lineitem_count'] = self.queryset.count()

            # Optimize getting the recurring items for each expense.
            if self.filter_form.has_changed():
                context['lineitem_total'] = (utils.get_expenses_total
                                            (self.queryset))
            # Pull all the collaborators for the currently selected set
            # of Expenses. This will help avoid having to use is_collaborator
            # and incurring an extra query per expense row
            # ***NOTE***: We should be allowing the API to handle proper
            # escaping but when I passed transaction_ids as a query parameter
            # to the ``execute`` call it was causing
            # "current transaction aborted" every time.
            transaction_ids = ','.join([str(li.transaction_id)
                                        for li in context['lineitem_list']])
            if not transaction_ids:
                collaborators = []
            else:
                cursor = connection.cursor()
                cursor.execute("""
                    SELECT clientprofile_id
                    FROM financial_transaction_collaborators
                    WHERE transaction_id IN (%s)""" % transaction_ids)
                collaborators = [row[0] for row in cursor.fetchall()]
                cursor.close()
            context['collaborators_list'] = collaborators

        if is_ajax(self.request):
            # Use snippet template
            self.template_name = 'expenses/includes/list.html'
            context['filtered'] = True
        else:
            context['filtered'] = False

        return context


@login_required
def MemorizedList(request) :

    created_by_id = request.user_profile.pk

    queryset = Expense.objects.filter(
        created_by_id=created_by_id, memorized=True
    ).order_by('memorized_name')
    
    context = {
        'memorized_list': queryset
    }
        
    return render(request, 'expenses/includes/memorized_expense_list.html', context)


class ExpenseSubmitMixin(object):

    """
    Mixin class for checking expense submission requirements.
    """

    def check_submit_requirements(self):
        """
        Checks if `self.object` meets requirements for submission.
        Sets self.submittable to True or False.
        Sets self.submit_errors.
        """
        if not hasattr(self, 'submittable'):
            self.submittable, self.submit_errors = \
                utils.check_submit_requirements(
                    self.object,
                    self.get_displayable_lineitems(),
                    self.request.user_profile
                )

    def check_post_requirements(self):
        """
        Checks if `self.object` meets requirements for posting.
        Sets self.postable to True or False.
        Sets self.post_errors.
        """
        if not hasattr(self, 'postable'):
            self.postable, self.post_errors = \
                utils.check_post_requirements(
                    self.object,
                    self.get_displayable_lineitems(),
                    self.request.user_profile
                )

    def submit_expense(self):
        """
        Validate and submit an expense.

        Expects `self.object` is set.
        """
        self.check_submit_requirements()
        if self.submittable:
            logger.info('Expense is submittable')
            self.object.submit(self.request.user_profile)
            if self.object.is_submitted:
                messages.success(self.request._request, _("Expense submitted."),
                                 fail_silently=True)
                action.send(self.request.user_profile,
                            verb='submit', action_object=self.object)
                reviewers = (self.request.awarnys_client.profiles
                             .filter(receive_system_comments=True))
                utils.submit_notify_reviewers(
                    self.object,
                    self.request.user_profile,
                    reviewers
                )

    def post_expense(self):
        """
        Posts expense and creates system notification

        Expects `self.object` is set
        """
        logger.info("Checking is submitted")
        if self.object.is_submitted:
            logger.info("Is submitted, posting")
            self.object.post(self.request.user_profile)
            logger.info("Checking posted")
            if self.object.is_posted:
                logger.info("Posted")
                action.send(self.request.user_profile,
                            verb='post', action_object=self.object)
                utils.clear_transaction_pending_notifications(
                    self.object,
                    self.request.user_profile
                )
                if self.request.awarnys_service_level.has_invoicing:
                    reviewers = (self.request.awarnys_client.profiles
                                 .filter(executive_reviewer=True))
                    utils.post_notify_executive_reviewers(
                        self.object,
                        self.request.user_profile,
                        reviewers
                    )
                    # Create invoice line items if needed.
                    invoice_utils.update_expense_charges(
                        self.object,
                        self.request.user_profile,
                        self.request.legacy_client,
                    )
        else:
            logger.info("Cannot post, expense is not yet submitted")

    def get_displayable_lineitems(self):
        """
        Cache and return displayable line items.
        """
        if not hasattr(self, '_displayable_lineitems'):
            self._displayable_lineitems = (utils.ExpenseInfo(self.object)
                                           .get_displayable_lineitems())
        return self._displayable_lineitems


class ExpenseEditMixin(object):

    """
    Mixin class for editing an expense.
    """

    model = models.Expense
    template_name = 'expenses/expense_form.html'
    context_object_name = 'expense'
    form_class = forms.ExpenseDraftForm
    lineitem_form_class = forms.LineItemDraftForm
    paid_bill = False
    ajax_redirect = True

    def get_inlineformset(self):
        """
        Return the inline formset.
        """
        return inlineformset_factory(
            model=financial_models.LineItem,
            parent_model=financial_models.Transaction,
            form=self.lineitem_form_class,
            formset=forms.LineItemFormSet,
            extra=0, can_delete=True)

    def get_form(self, *args, **kwargs):
        """
        Setup the expense form and line item formset.
        """
        form = super(ExpenseEditMixin, self).get_form(*args, **kwargs)

        if form.instance.pk:
            transaction = form.instance.transaction
        else:
            transaction = financial_models.Transaction(
                transaction_type=financial_models.Transaction.EXPENSE_TYPE,
                posted=False
            )

        # Get all non-payment lineitems
        if self.object:
            lineitems = (utils.ExpenseInfo(self.object)
                         .get_displayable_lineitems())
        else:
            lineitems = []

        # Create three form-field querysets:
        # categories, invoicees, and associations
        categories_used = []
        invoicees_used = []
        associations_used = []
        for lineitem in lineitems:
            if lineitem.account:
                categories_used.append(lineitem.account.pk)
            if lineitem.invoicee:
                invoicees_used.append(lineitem.invoicee.pk)
            if lineitem.tracked_object:
                associations_used.append(lineitem.tracked_object.pk)

        self.category_queryset = (
            financial_models.Account.objects.categories()
            .active_for_client(self.request.awarnys_client,
                               include=categories_used)
            .extra(select={
                'lower_title':
                'lower("financial_account"."title")'})
            .order_by('lower_title')
        )

        if self.request.user_profile.is_admin():
            self.invoicee_queryset = (BillingInfo.objects
                                      .active_for_client(
                                          self.request.awarnys_client,
                                          include=invoicees_used))
        else:
            self.invoicee_queryset = BillingInfo.objects.none()

        self.association_queryset = (
            track_models.TrackedObject.objects
            .active_for_client(self.request.awarnys_client,
                               include=associations_used)
            .select_related('category'))

        formset = self.get_inlineformset()
        self.lineitem_formset = formset(
            instance=transaction,
            category_queryset=self.category_queryset,
            invoicee_queryset=self.invoicee_queryset,
            association_queryset=self.association_queryset,
            client=self.request.awarnys_client,
            **get_form_kwargs(self.request))

        if not form.instance.pk:
            form.instance.created_by = self.request.user_profile
            form.instance.client = self.request.awarnys_client

        self.form = form
        return form

    def get_form_kwargs(self, *args, **kwargs):
        kwargs = super(ExpenseEditMixin, self).get_form_kwargs(*args, **kwargs)
        kwargs['profile'] = self.request.user_profile
        # Request is used by AttachmentsFormMixin
        kwargs['request'] = self.request
        return kwargs

    def save_lineitem_formset(self, form):
        """
        Save expense line items and their transaction.
        Set line item transaction type.
        """
        is_paid = form.cleaned_data['paid']
        # Cannot change transaction type once a bill has been paid.
        if not self.paid_bill:
            if is_paid:
                self.lineitem_formset.instance.transaction_type = \
                    financial_models.Transaction.EXPENSE_TYPE
            else:
                self.lineitem_formset.instance.transaction_type = \
                    financial_models.Transaction.BILL_TYPE
        self.lineitem_formset.instance.amount = form.cleaned_data['amount']

        # Save the Transaction and its LineItems
        self.lineitem_formset.instance.save()
        self.lineitem_formset.save()

    def save_payee_set_payments(self, form):
        """
        Save expense payee, set bill payment info.
        """
        data = form.cleaned_data
        self.store_payee(data['payee'])

        if not data.get('paid', True):
            if not (self.request.awarnys_service_level
                    .multiple_companies_allowed):
                # Client should only have one accounts payable
                # Add this to cleaned data for utils.update_payment_lineitem()
                accounts_payable = (
                    financial_models.Account.objects
                    .active_for_client(self.request.awarnys_client)
                    .select_related('company')
                    .filter(account_type=financial_models.Account.PAYABLE_TYPE,
                            company__isnull=False)
                    .order_by('company')
                )[0]
                data['account_unpaid'] = accounts_payable

        utils.update_payment_lineitem(self.object, data)

        if data['paid']:
            payments = self.object.payments.all()
            if payments:
                payment = payments[0]
                if self.object.is_bill:
                    payment.transaction.date_transacted = data['date_paid']
                    payment.transaction.save()
                else:
                    self.object.transaction.date_transacted = data['date_paid']
                # `payment_number` field only appears for paid bills.
                # Use this field for payment check number.
                if 'payment_number' in data and data['account'].account_type\
                   in [financial_models.Account.BANK_TYPE]:
                    payment.check_number = data['payment_number']
                    payment.save()
                else:
                    payment.check_number = ''
                    payment.save()

    def get_success_url(self):
        """
        Return the expense detail url.
        """
        return utils.ExpenseInfo(self.object).detail_url()

    def form_totals_match(self, form, childformset):
        """
        Returns True if form.amount equals the sum of lineitem forms .amount.
        """
        expense_amount = form.cleaned_data['amount']
        deleted_forms = childformset.deleted_forms
        lineitem_total = 0
        for lineitem_form in self.lineitem_formset.forms:
            if lineitem_form in deleted_forms:
                continue
            lineitem_amount = lineitem_form.cleaned_data['amount'] or 0
            lineitem_total += lineitem_amount
        return expense_amount == lineitem_total

    def get_context_data(self, **kwargs):
        """
        Setup extra template context
        """
        # user list
        user_list = []

        users = self.request.awarnys_client.profiles.all()\
            .select_related('user', 'user__identity')

        for user in users:
            user_list.append({
                'id': user.pk,
                'name': str(user),
            })

        # company list
        company_qs = self.request.awarnys_client.companies.all()\
            .extra(select={'lower_name': 'lower(name)'})\
            .order_by('lower_name')\
            .filter(active=True)\
            .values_list('pk', 'name', 'lower_name')

        company_list = []
        for company in company_qs:
            company_list.append({
                'id': company[0],
                'name': company[1]
            })

        # The loop/appending is going to order the companies
        # backwards. Flip it around.
        company_list.reverse()

        lineitems = []

        is_locked = False
        self.get_form()
        for obj in self.lineitem_formset.queryset.order_by(*LINEITEM_ORDERING).all():
            # if any lineitems have been invoice AND any single invoice
            # has been sent, then we need to lock this expense from editing
            # certain fields.
            # Add `is_invoiced` context to json object for use in
            # locking individual lineitems
            item = obj.serialize()
            try:
                if obj.invoice_charge.get().charge.transaction.\
                        transaction_invoice.get().is_sent():
                    item['is_invoiced'] = True
                    is_locked = True
            except (ObjectDoesNotExist, AttributeError):
                pass

            lineitems.append(item)

        accounts = self.form.fields['account'].queryset
        bank_accounts = accounts.filter(
            account_type=financial_models.Account.BANK_TYPE)
        bank_pk_list = [a.pk for a in bank_accounts]

        # Note these choices must be identical to those specified for
        # the 'invoicee' field in DraftLineItemForm.
        self.to_choices[0] = ['', _('Invoicee')]
        invoicee_choices = self.get_choices(self.invoicee_queryset,
                                            self.to_choices)

        client = self.request.awarnys_client
        service_level = client.subscription.level

        # TODO
        # Determine if FE needs associations_queryset.

        return super(ExpenseEditMixin, self).get_context_data(
            lineitem_formset=self.lineitem_formset,
            user_list=user_list,
            company_list=company_list,
            account_list=accounts,
            is_locked=is_locked,
            lineitems=json.dumps(lineitems, cls=DjangoJSONEncoder),
            allowed_categories=financial_utils.get_categories(
                self.request.awarnys_client,
                queryset=self.category_queryset),
            invoicees=invoicee_choices,
            bank_account_pk_list=bank_pk_list,
            service_level=service_level,
            **kwargs)

    def get_json_details(self, details):

        if self.form.errors or not self.lineitem_formset.is_valid():
            errors = dict(self.form.errors)
            json_details = {
                'status': 'error',
                'status_code': 400,
                'errors': errors
            }

            json_details.get('errors').update({'lineitems': []})

            count = 0
            for form in self.lineitem_formset:
                if form.errors:
                    lineitem_errors = json_details['errors']['lineitems']
                    lineitem_errors.append({count: dict(form.errors)})
                count = count + 1

        elif self.form.is_valid():
            # TODO: may be able to remove update_proposed kwarg,
            # and determine transaction's existence internally
            #
            # @kylerturner let's figure this out.
            #
            if details and details.get('update_proposed') is True:
                status = 'updated'
            else:
                status = 'created'

            json_details = {
                'id': self.object.id,
                'status': status,
                'status_code': 201
            }
        else:
            json_details = {
                'status': 'bad request',
                'status_code': 400
            }
        json_details.update(super(ExpenseEditMixin, self)
                            .get_json_details(details))
        return json_details

    def store_payee(self, payee):
        if payee:
            models.Payee.objects.get_or_create(
                name=payee,
                client=self.request.awarnys_client
            )


class Add(AJAXFormMixin,
          ExpenseMixin, ExpenseSubmitMixin, ExpenseEditMixin,
          InvoiceeChoicesMixin, changes.RecordChanges, AddOrEditView):
    """
    Add a new expense.
    """

    def form_valid(self, form):
        """
        Handle saving the child formset and sending action/history items.
        """
        if not self.lineitem_formset.is_valid():
            return self.form_invalid(form)

        form.instance.memorized = False
        form.instance.memorized_name = None

        self.save_lineitem_formset(form)

        # Assign the newly created transaction to the expense.
        form.instance.transaction = self.lineitem_formset.instance

        # Save the expense
        response = super(Add, self).form_valid(form)

        self.save_payee_set_payments(form)

        action.send(self.request.user_profile,
                    verb='create',
                    action_object=self.object)

        return response


class Memorize(AJAXFormMixin,
          ExpenseMixin, ExpenseSubmitMixin, ExpenseEditMixin,
          InvoiceeChoicesMixin, changes.RecordChanges, AddOrEditView):
    """
    Memorize the expense
    """
    def form_valid(self, form):
        # validate the form and make sure we are good to save
        if not is_ajax(self.request):
            return self.form_invalid(form)

        if not self.lineitem_formset.is_valid():
            return self.form_invalid(form)

        self.lineitem_formset.forms[0].data.id = None

        # check if the expense is already memorized
        logger.info('-------------------------------------')
        logger.info(self.lineitem_formset.forms[0].cleaned_data)
        logger.info('-------------------------------------')

        self.save_lineitem_formset(form)

        # Assign the newly created transaction to the expense.
        form.instance.transaction = self.lineitem_formset.instance

        # Save the expense
        response = super(Memorize, self).form_valid(form)

        self.save_payee_set_payments(form)

        return response


class AddFromMemorized(ObjPermissionMixin, AJAXFormMixin,
           ExpenseMixin, ExpenseSubmitMixin, ExpenseEditMixin,
           InvoiceeChoicesMixin, changes.RecordChanges, AddOrEditView):
    """
    Add a new expense with fields prepopulated from memorized expense
    """
    permission = 'edit'

    def get_object(self, *args, **kwargs):
        obj = super(AddFromMemorized, self).get_object(*args, **kwargs)
        if (obj.is_bill and obj.is_posted and obj.payments.count()):
            self.paid_bill = True
        self.object = obj
        return obj

    def get_context_data(self, *args, **kwargs):
        data = super(AddFromMemorized, self).get_context_data(*args, **kwargs)

        current_day = datetime.datetime.now().date()
        data['object'].select_from_memorized = True

        # clear out pk so templates think this a new expense
        data['object'].pk = None
        data['object'].transaction_id = None

        # expenses created from memorized expense should not have the following data
        if data['object'].date_due:
            data['object'].date_due = current_day.strftime('%Y-%m-%d')
        if data['object'].date_paid:
            data['object'].date_paid = current_day.strftime('%Y-%m-%d')
        data['object'].reimburse = False
        data['object'].no_receipt = False
        data['object'].check_number = ''

        if hasattr(data['object'], 'transaction'):
            data['object'].transaction.posted = None

        data['object'].date_submitted = None
        data['object'].date_posted = None

        lineitems = json.loads(data['lineitems'])

        for lineitem in lineitems:
            lineitem['date'] = current_day.strftime('%Y-%m-%d')
            lineitem['attachments'] = []
            if lineitem['association'] != {}:
                if lineitem['association']['type'] == 'trip':
                    lineitem['association'] = []

        data['lineitems'] = json.dumps(lineitems)

        return data

    def get_form_class(self):
        if self.object.is_posted:
            self.form_class = forms.ExpensePostedForm
            self.lineitem_form_class = forms.LineItemPostedForm
        elif self.object.is_submitted:
            self.form_class = forms.ExpenseSubmitForm
            self.lineitem_form_class = forms.LineItemPostedForm

        if self.paid_bill:
            return forms.PaidBillForm
        else:
            return super(AddFromMemorized, self).get_form_class()

    def get_template_names(self):
        if self.paid_bill:
            return ['expenses/paid_bill_form.html']
        else:
            return super(AddFromMemorized, self).get_template_names()

    def form_valid(self, form):
        """
        Handle saving the child formset and sending action/history items.
        """
        if not self.lineitem_formset.is_valid():
            return self.form_invalid(form)

        # duplicate the current memorized expense for future use
        Expense.duplicate(form.instance)

        # make sure we don't keep this version as a memorized expense
        form.instance.memorized = False
        form.instance.memorized_name = None

        self.save_lineitem_formset(form)

        # Assign the newly created transaction to the expense.
        form.instance.transaction = self.lineitem_formset.instance

        # Save the expense
        response = super(AddFromMemorized, self).form_valid(form)

        self.save_payee_set_payments(form)

        action.send(self.request.user_profile,
                    verb='create',
                    action_object=self.object)

        return response


class Edit(ObjPermissionMixin, AJAXFormMixin,
           ExpenseMixin, ExpenseSubmitMixin, ExpenseEditMixin,
           InvoiceeChoicesMixin, changes.RecordChanges, AddOrEditView):
    """
    Edit an existing expense.
    """
    permission = 'edit'

    def get_object(self, *args, **kwargs):
        obj = super(Edit, self).get_object(*args, **kwargs)
        if (obj.is_bill and obj.is_posted and obj.payments.count()):
            self.paid_bill = True
        self.object = obj
        return obj

    def get_form_class(self):
        if self.object.is_posted:
            self.form_class = forms.ExpensePostedForm
            self.lineitem_form_class = forms.LineItemPostedForm
        elif self.object.is_submitted:
            self.form_class = forms.ExpenseSubmitForm
            self.lineitem_form_class = forms.LineItemPostedForm

        if self.paid_bill:
            return forms.PaidBillForm
        else:
            return super(Edit, self).get_form_class()

    def get_template_names(self):
        if self.paid_bill:
            return ['expenses/paid_bill_form.html']
        else:
            return super(Edit, self).get_template_names()

    def get_context_data(self, *args, **kwargs):
        data = super(Edit, self).get_context_data(**kwargs)

        lineitems = json.loads(data['lineitems'])

        # put state name in location object for tooltip info
        for lineitem in lineitems:
            if 'id' in lineitem['location']:
                location_id = lineitem['location']['id']
                lineitem['location']['tooltip'] = location_models.Location.objects.get(pk=location_id).tooltip

        data['lineitems'] = json.dumps(lineitems)

        return data

    def form_valid(self, form):
        """
        Handle saving the child formset and sending action/history items.
        """
        # extra validity checks
        if not self.lineitem_formset.is_valid():
            return self.form_invalid(form)

        if ((self.object.is_submitted or self.object.is_posted) and
                not self.form_totals_match(form, self.lineitem_formset)):
            return self.form_invalid(form)

        if self.object.is_posted:
            # If payment method has changed, or if a line item has
            # either been deleted or its invoicee updated,
            # remove any associated invoice line items.
            payment_method_changed = 'account' in changes.changed_data(form)
            deleted_forms = self.lineitem_formset.deleted_forms
            for lineitem_form in self.lineitem_formset.forms:
                if (lineitem_form in deleted_forms or
                        'invoicee' in changes.changed_data(lineitem_form) or
                        (payment_method_changed and
                         lineitem_form.cleaned_data.get('invoicee', False))):
                    try:
                        val = lineitem_form.instance.id or 0
                        invoice_lineitem = \
                            (financial_models.LineItem
                             .objects.filter(
                                 expensecharges__expense=val)
                             )
                    except financial_models.LineItem.DoesNotExist:
                        pass
                    else:
                        for line_item in invoice_lineitem:
                            invoice = line_item.transaction.transaction_invoice.filter()
                        # Delete the related invoice line item.
                            line_item.delete()
                            for inv in invoice:
                                inv.recalculate_amount()

        self.save_lineitem_formset(form)

        # Save the expense
        response = super(Edit, self).form_valid(form)

        self.save_payee_set_payments(form)

        # record changes
        self.record_changes(
            form=form, formset=self.lineitem_formset,
            formset_item_name=gettext("line item"))

        if self.object.is_posted:
            # Create invoice line items if needed.
            invoice_utils.update_expense_charges(
                self.object,
                self.request.user_profile,
                self.request.legacy_client,
            )
            # Create history entry
            action.send(self.request.user_profile,
                        verb='post', action_object=self.object)
            utils.clear_transaction_pending_notifications(
                self.object,
                self.request.user_profile
            )
            # Notify executive reviewers
            if self.request.awarnys_service_level.has_invoicing:
                reviewers = (self.request.awarnys_client.profiles
                             .filter(executive_reviewer=True))
                utils.post_notify_executive_reviewers(
                    self.object,
                    self.request.user_profile,
                    reviewers
                )

        return response


class Detail(AJAXMixin, ObjPermissionMixin, ExpenseMixin,
             ExpenseSubmitMixin, generic.DetailView):

    """
    Show details of an expense.

    If someone POSTs to this view the expense is posted
    and/or submitted if valid.
    """

    model = models.Expense
    permission = 'view'
    template_name = 'expenses/expense_detail.html'
    context_object_name = 'expense'
    ajax_redirect = True

    def get_queryset(self):
        return super(Detail, self).get_queryset()\
            .select_related('created_by', 'expensed_by', 'collaborate_owner')

    def get_object(self, *args, **kwargs):
        """
        Use an expense form to append any errors that would preclude the draft
        transaction being submitted.
        """
        self.object = super(Detail, self).get_object()
        self.check_submit_requirements()
        self.check_post_requirements()
        return self.object

    def get_context_data(self, **kwargs):
        """
        Add displayable lineitems to the context, and a boolean
        value indicating whether the draft can be submitted.
        """
        data = super(Detail, self).get_context_data(**kwargs)
        data['payment_lineitem'] = utils.get_payment_lineitem(self.object)
        data['is_expense'] = not self.object.is_bill
        data['attachments'] = self.object.attachments.all()

        bank_accounts = (financial_models.Account.objects
                         .for_client(self.request.awarnys_client)
                         .active()
                         .order_by('company')
                         .filter(account_type=
                                 financial_models.Account.BANK_TYPE,
                                 company__isnull=False)
                         )
        # used by FE when marking bill as paid
        data['bank_account_pk_list'] = [a.pk for a in bank_accounts]

        data['is_assigned'] = (self.object.assigned ==
                               self.request.user_profile)
        data['collaborators'] = (self.object.collaborators
                                 .exclude(pk=self.object.collaborate_owner_id))
        data['lineitems'] = self.get_displayable_lineitems()
        data['can_submit'] = self.submittable
        data['can_post'] = self.postable
        review = execreview_utils.get_latest_review(
            self.object,
            self.request.user_profile,
        )
        data['execreview'] = BaseExecReviewSerializer(
            review, context={'profile': self.request.user_profile}
        ).data if review else ''
        data['activity'] = record_history.get_history(self.object)
        return data

    def post(self, request, *args, **kwargs):
        """
        Submit an expense.
        """
        self.object = super(Detail, self).get_object()
        if self.object.is_submitted:
            self.post_expense()
        else:
            self.submit_expense()
            if self.request.user_profile.is_admin() and \
                    self.object.is_submitted:
                self.post_expense()
            if not self.object.is_submitted:
                return redirect(utils.ExpenseInfo(self.object).edit_url())
        return redirect(utils.ExpenseInfo(self.object).detail_url())

    def get_json_details(self, details):
        if not self.submittable:
            json_details = {
                'id': self.object.id,
                'status': 'error',
                'status_code': 400,
                'errors': dict(self.submit_errors),
                'proposed': True
            }
        else:
            json_details = {
                'id': self.object.id,
                'status_code': 201,
                'status': 'submitted',
                'proposed': False
            }
        json_details.update(
            super(Detail, self).get_json_details(details))
        return json_details


class Delete(ObjPermissionMixin, ExpenseMixin, AJAXMixin, generic.DeleteView):
    """
    Deletes an existing expense.
    """
    permission = 'delete'
    success_url_name = 'expenses'
    template_name = 'expenses/expense_delete.html'

    def post(self, request, *args, **kwargs):
        """
        Handle setting notifications before the object is deleted.
        """
        self.object = self.get_object()

        # notify the expense owner
        message = render_to_string(
            'expenses/notifications/delete_owner.html',
            {'profile': request.user_profile,
             'object': self.object,
             }
        )

        # Notify the expense Owner.
        # If this expense is not "owned" notify the expense Creator.
        if self.object.collaborate_owner_id:
            if request.user_profile.pk != self.object.collaborate_owner_id:
                notification_models.Message.objects.create(
                    profile=self.object.collaborate_owner,
                    text=message.strip()
                )
        else:
            if request.user_profile != self.object.created_by:
                notification_models.Message.objects.create(
                    profile=self.object.created_by,
                    text=message.strip()
                )

        # notify collaborators
        message = render_to_string(
            'expenses/notifications/delete_collaborator.html',
            {'profile': request.user_profile,
             'object': self.object,
             }
        )

        for user in self.object.get_invited_collaborators():
            if user != request.user_profile:
                notification_models.Message.objects.create(
                    profile=user,
                    text=message.strip()
                )

        # Delete all related invoice line items.
        if self.object.is_posted:
            (financial_models.LineItem.objects.filter(
                expensecharges__expense__transaction__transaction_expense=
                self.object)
             .delete())

        # Save expense Transaction, must delete manually
        # after Expense is gone.
        transaction = self.object.transaction
        if Payment.objects.filter(expense_id=self.get_object()).exists():
            payment_to_delete = Payment.objects.get(expense_id=self.get_object())
            payment_to_delete.delete()
        result = super().post(request, *args, **kwargs)
        transaction.lineitems.all().delete()
        transaction.delete()
        return result

    def get_success_url(self):
        """
        Setup the return URL to redirect to, and handle notifications.
        """
        if self.object.created_by != self.request.user_profile:
            messages.info(self.request,
                          _("You deleted %(profile)s's expense.") % {
                              'profile': self.object.created_by},
                          fail_silently=True)
        else:
            messages.info(self.request, _('Your expense has been deleted.'),
                          fail_silently=True)

        """
        Return to the correct url.  If `next` is provided in the form
        redirect to that url else redirect to the success_url_name
        """
        if self.request.POST.get('next'):
            return self.request.POST.get('next')
        else:
            return reverse(self.success_url_name)


class PayeeLookup(ExpenseMixin, generic.View):
    """
    Find a Payee for auto-suggest.
    """
    def get(self, request):
        term = request.GET.get('term')
        if term:
            qs = models.Payee.objects.for_client(self.request.awarnys_client)\
                .filter(name__istartswith=term)
            results = list(qs.values_list(str('name'), flat=True)[:30])
        else:
            results = []

        return http.HttpResponse(json.dumps(results))


class MarkAsPaid(ObjPermissionMixin, AJAXFormMixin, FormMixin,
                 SingleObjectMixin, SingleObjectTemplateResponseMixin,
                 ExpenseMixin, ProcessFormView):

    permission = 'edit'
    model = models.Expense
    form_class = forms.MarkAsPaid
    template_name = 'expenses/mark_as_paid.html'
    ajax_redirect = False

    def get(self, request, **kwargs):
        self.object = self.get_object()
        return super(MarkAsPaid, self).get(request=request, **kwargs)

    def post(self, request, **kwargs):
        self.object = self.get_object()
        return super(MarkAsPaid, self).post(request=request, **kwargs)

    def get_context_data(self, **kwargs):
        data = super(MarkAsPaid, self).get_context_data(**kwargs)
        data['object'] = self.object
        data['payment_lineitem'] = utils.get_payment_lineitem(self.object)
        return data

    def get_form_kwargs(self):
        """
        Pass the expense to the form object.
        """
        kwargs = super(MarkAsPaid, self).get_form_kwargs()
        kwargs['expense'] = self.object
        return kwargs

    def get_success_url(self):
        """
        Return the expense's detail URL.
        """
        return utils.ExpenseInfo(self.object).detail_url()

    def form_valid(self, form):
        # update payment line items to reflect the payable account of the
        # company/account used to mark this expense/bill as paid
        data = form.cleaned_data
        paying_company = data['account'].company
        try:
            payable_account = paying_company.accounts.active()\
                .get(account_type=financial_models.Account.PAYABLE_TYPE)
        except financial_models.Account.DoesNotExist:
            # Re-raise with a more useful exception message.
            raise financial_models.Account.DoesNotExist(
                "Missing Accounts-Payable account for {}"
                .format(paying_company))
        except MultipleObjectsReturned:
            # Re-raise with a more useful exception message.
            raise MultipleObjectsReturned(
                "Unexpected multiple Accounts-Payable accounts for {}"
                .format(paying_company))

        # Set dict values for updating payment lineitem
        data['paid'] = False
        data['account_unpaid'] = payable_account
        data['amount'] = self.object.transaction.amount
        utils.update_payment_lineitem(self.object, data)

        payments = self.object.payments.all()
        if not payments:
            form.instance.posted = True
            form.instance.transaction_type = \
                financial_models.Transaction.REMITTANCE
            amount = self.object.transaction.amount
            form.instance.amount = amount
            transaction = form.save()

            # Debit (payable) lineitem.
            transaction.lineitems.create(
                account=utils.get_payment_lineitem(self.object).account,
                amount=amount,
            )
            # Credit lineitem.
            transaction.lineitems.create(
                account=form.cleaned_data['account'],
                amount=-amount,   # Note, negative.
            )
            # Mark the transaction as a payment of the expense.
            models.Payment.objects.create(
                entered_by=self.request.user_profile,
                check_number=form.cleaned_data['check_number'],
                expense=self.object,
                transaction=transaction)

            # Set date paid on the Expense.
            self.object.date_paid = transaction.date_transacted
            self.object.save()

            # add a history item.
            action.send(
                self.request.user_profile,
                verb='pay',
                action_object=self.object
            )

            # clear reviewer notifications
            utils.clear_reviewer_notifications(self.object,
                                               self.request.user_profile)

        return http.HttpResponseRedirect(self.get_success_url())

    def get_json_details(self, details):
        """
        Add the primary key of the object to the JSON details.
        """
        obj = getattr(self, 'object', None)
        json_details = {}

        if obj:
            json_details['pk'] = obj.pk

            t = get_template('expenses/includes/payment_status.html')
            context = {
                'transaction': obj,
                'payment_lineitem': utils.get_payment_lineitem(obj),
                'expense_info': utils.ExpenseInfo(obj)
            }
            json_details['html'] = t.render(context)

        json_details.update(super(MarkAsPaid, self).get_json_details(details))
        return json_details


class AssociationsMixin(ClientOnlyMixin):
    '''
    Show a list of all tracked objects associated with the Client.
    '''

    model = track_models.TrackedObject
    context_object_name = 'tracked_object_list'

    def get_queryset(self, *args, **kwargs):
        return (track_models.TrackedObject.objects
                .for_client(self.request.awarnys_client)
                .active()
                )

    def get_context_data(self, *args, **kwargs):
        context = super(AssociationsMixin, self).get_context_data(**kwargs)
        context['type'] = self.tracked_object_type
        return context


def trip_list(request: HttpRequest, year=None):
    """
    Display the list of trips for the current client, filtered by year.
    """
    client = request.awarnys_client  
    queryset = track_models.TrackedObject.objects.filter(client=client, active=True)
    selected_year = year or now().year

    queryset = queryset.filter(
        Q(start_date__year=selected_year) | Q(end_date__year=selected_year),
        category__slug='trip').order_by('-start_date')

    start_years = set(queryset.dates('start_date', 'year'))
    end_years = set(queryset.dates('end_date', 'year'))
    years = [i.year for i in (start_years | end_years)]

    if selected_year not in years:
        years.append(selected_year)
    context = {
        'tracked_object_list': queryset,  
        'type': 'trip',  
        'years': reversed(sorted(years)), 
        'selected_year': selected_year 
    }
    return render(request, 'expenses/tracked/trips.html', context)



def aircraft_list(request: HttpRequest):
    """
    Display the list of aircraft objects for the current client.
    """

    client = request.awarnys_client  
    queryset = track_models.TrackedObject.objects.filter(client=client, active=True)
    queryset = queryset.filter(category__slug='aircraft').order_by('make', 'model', 'tail_number')
    context = {
        'tracked_object_list': queryset,  
        'type': 'aircraft', 
    }

    return render(request, 'expenses/tracked/aircraft.html', context)



def overhead_list(request: HttpRequest):
    """
    Display the overhead expenses for the current client.
    """
    client = request.awarnys_client  
    queryset = track_models.TrackedObject.objects.filter(client=client, active=True)
    queryset = queryset.filter(category__slug='overhead')
    context = {
        'tracked_object_list': queryset,  
        'type': 'overhead',  
    }

    return render(request, 'expenses/tracked/overhead.html', context)

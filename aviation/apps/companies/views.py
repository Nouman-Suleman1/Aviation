from django import http
from django.contrib.contenttypes.models import ContentType
from django.db.models import ProtectedError
from django.contrib import messages
from django.shortcuts import render
from django.urls import reverse, reverse_lazy
from django.forms.models import inlineformset_factory
from jsonit.http import JSONFormResponse
from django.views import generic
from jsonit.views import AJAXFormMixin,  JSONResponseMixin

from .forms import (AccountForm,
                    BillingInfoForm,
                    CompanyForm,
                    AccountFormSet)
from . import models
from . import utils
from aviation.apps.account.views import (ClientOnlyMixin,
                                        PermissionMixin)
from aviation.apps.account.decorators import check_client_only, client_permission_required
from aviation.apps.enterprise.models import BillingInfo, Company
from aviation.apps.extservices.models import ServiceAccount
from aviation.apps.financial.models import Account
from aviation.apps.utils.forms import get_form_kwargs
from aviation.apps.utils.generic_views import AddOrEditView
from aviation.apps.utils.utils import is_ajax


"""
Company views. 1
"""

class CustomJSONFormResponseMixin(JSONFormResponse):
    def get_form_errors(self):
        """
        Validate the forms, adding the ``form_errors`` key to :attr:`details`
        containing any form errors.
        If any of the forms do not validate, :attr:`success` will be set to
        ``False``.

        Overriding this function as there are some errors which are returned
        in a ``list`` instead of a ``dict``.
        This causes the code to blow up.
        """

        def _process_errors():
            """Just a helper function to help process the errors."""

        forms = self.forms or ()
        for form in forms:
            # Check if the form errors are in a list
            if isinstance(form.errors, list):
                # errors = {}
                # for obj in form.errors:
                #    errors.update(obj)
                pass
            else:

                for field, errors in form.errors.items():
                    self.success = False
                    if field != '__all__':
                        field = form[field].auto_id
                    if field:
                        form_errors = self.details.setdefault('form_errors', {})
                        error_list = form_errors.setdefault(field, [])
                        error_list.extend(errors)


class CustomJSONResponseMixin(JSONResponseMixin):
   def get_json_response(self, response, details=None, redirect=None):
        """
        Override a standard response for AJAX initiated requests, instead
        returning a JSON response.
        :param response: The standard response to return if this is not an AJAX
            initiated request.
        :param details: An optional dictionary of extra JSON details to return.
        :param redirect: The URL to send along as part of successful JSON
            responses. Setting this overrides the standard behaviour of
            :attr:`ajax_redirect`.
        :param forms: The forms to pass to the :class:`JSONFormResponse`. If no
            forms are provided (more specifically, if :meth:`get_forms` doesn't
            return any) then a :class:`JSONFormResponse` will be used instead.
        """
        if not is_ajax(self.request):
            return response
        details = self.get_json_details(details or {}) or None
        kwargs = {'details': details}
        if self.json_success is not None:
            kwargs['success'] = self.json_success
        if redirect is not None:
            kwargs['redirect'] = redirect
        elif self.ajax_redirect and str(response.status_code) in ('301',
                '302'):
            kwargs['redirect'] = response['Location']
        forms = self.get_forms()
        if forms:
            json_response_class = CustomJSONFormResponseMixin
            kwargs['forms'] = forms
        else:
            json_response_class = JSONResponse
        return json_response_class(self.request, **kwargs)
    
@check_client_only
@client_permission_required('edit')
def company_list(request):
    client = request.awarnys_client
    companies = (
        Company.objects
        .for_client(client)
        .extra(select={'lower_name': 'lower(name)'})
        .order_by('lower_name')
    )

    # Check for error messages in the session
    error_message = None
    for message in messages.get_messages(request):
        if message.level == messages.ERROR:
            error_message = message.message
            break  # Only interested in the first error message

    # Context data for rendering
    context = {
        'companies': companies,
        'error_message': error_message,
    }

    return render(request, 'companies/company_list.html', context)


class CompanyMixin(PermissionMixin, AJAXFormMixin, CustomJSONResponseMixin):
    """
    Base view for companies.
    """
    permission = 'edit'
    model = Company
    form_class = CompanyForm

    def get_queryset(self, *args, **kwargs):
        qs = super(CompanyMixin, self).get_queryset(*args, **kwargs)
        return qs.filter(client=self.request.awarnys_client)


class Add(CompanyMixin, AddOrEditView):
    template_name = 'companies/company_add.html'
    ajax_redirect = True
    success_url = reverse_lazy('companies-list')
    billinginfo_form = BillingInfoForm

    def dispatch(self, request, *args, **kwargs):
        response = super(Add, self).dispatch(request, *args, **kwargs)

        if not request.awarnys_service_level.has_invoicing:
            if getattr(self, 'object', False):
                # editing
                return response

            companies = Company.objects.filter(client=request.awarnys_client)
            if companies.count() == 1:
                raise http.Http404()
        return response

    def get_billinginfo_kwargs(self, **kwargs):
        kwargs['client'] = self.request.awarnys_client
        kwargs['is_company'] = True
        return kwargs

    def get_form(self, *args, **kwargs):

        # Set the Client on the CompanyForm
        form = super(Add, self).get_form(*args, **kwargs)
        form.instance.client = self.request.awarnys_client

        # Create the BillingInfoForm
        self.billinginfo_form = BillingInfoForm(
            prefix='billinginfo',
            **self.get_billinginfo_kwargs(
                **get_form_kwargs(self.request)
            )
        )

        # Create the Account formset
        factory_kwargs = {'can_delete': True}
        formset_kwargs = {}
        if not form.instance.id and self.request.method == 'GET':
            formset_kwargs.update(initial=models.INITIAL_ACCOUNTS)
            factory_kwargs.update(extra=2)
        else:
            factory_kwargs.update(extra=0)
            formset_kwargs.update(
                instance=form.instance,
                **get_form_kwargs(self.request))

        if self.request.method == 'POST':
            formset_kwargs.update(data=self.request.POST)
        formset = inlineformset_factory(Company, Account,
            form=AccountForm, formset=AccountFormSet, **factory_kwargs)
        # Only show bank and credit card accounts.
        self.account_formset = formset(
            queryset=Account.objects.for_client(self.request.awarnys_client)
                     .filter(account_type__in=[Account.BANK_TYPE,
                                               Account.CREDIT_CARD_TYPE]),
            prefix='accounts', **formset_kwargs)

        # Track all view forms in a list. This is used by
        # django-jsonit via the get_forms() method
        self.forms_list = [form, self.billinginfo_form, self.account_formset]
        return form

    def get_forms(self):
        """
        Used by jsonit to collect form error information for the
        AJAX response
        """
        return getattr(self, 'forms_list', [])

    def get_context_data(self, **kwargs):
        # Call self.get_form in order to set the account_formset and the billinfo form.
        # They are set in the get_form function

        self.get_form()

        return super(Add, self).get_context_data(
            billinginfo_form=self.billinginfo_form,
            account_formset=self.account_formset,
            **kwargs
        )

    def form_valid(self, form):

        # Was the Company deleted? If so, don't process the other forms
        if form.cleaned_data.get('delete') and not form.instance.id:
            # We don't want jsonit to try to validate the other forms
            # because they won't validate without a proper company
            # and the success flag will be False
            self.forms_list = []
            return self.render_to_response(self.get_context_data(form=form))

        # make sure every account form instance has a client
        # currently this needs to happen before attempting validation
        for acct_form in self.account_formset:
            print(acct_form)
            try:
                acct_form.instance.client
            # Couldn't get Python to match the DoesNotExist type - some weird
            # import/type mismatch I guess. Hence the catch-all:
            except Exception:
                acct_form.instance.client = self.request.awarnys_client

        if not self.billinginfo_form.is_valid() \
           or not self.account_formset.is_valid():
            self.json_success = False
            return self.render_to_response(self.get_context_data(form=form))

        # Create or update the company
        response = super(Add, self).form_valid(form)

        # If Billing Info name not provided, use Company name
        if not self.billinginfo_form.instance.name:
            self.billinginfo_form.instance.name = self.object.name
        self.billinginfo_form.instance.billing_object = self.object
        self.billinginfo_form.save()

        # Set Account.company as the company may have just been created.
        account_instances = self.account_formset.save(commit=False)
        for acct in account_instances:
            acct.company = self.object
            acct.save()

        return response

    def get_json_details(self, details):
        if self.object and not getattr(self, 'delete', False):
            json_details = {
                'pk': self.object.pk,
                'name': self.object.name,
                'active': self.object.active,
                'edit_url': reverse('companies-edit-company',
                                    args=[self.object.pk]),
                'billing': [
                    {
                        'remittance_email': billing.remittance_email,
                        'remittance_address': billing.remittance_address,
                        'billing_name': billing.name,
                        'billing_email': billing.billing_email,
                        'billing_address': billing.billing_address
                    }
                    for billing in self.object.billing.all()
                ],
                'accounts': [
                    {
                        'pk': acct.pk,
                        'title': acct.title,
                        'payable': (acct.account_type == acct.PAYABLE_TYPE),
                        'deletable': acct.can_delete
                    }
                    for acct in utils.displayable_accounts(self.object)
                ]
            }
        else:
            json_details = {}
        json_details.update(super(Add, self).get_json_details(details))
        return json_details


class Edit(Add):
    """
    Edit a company.
    """
    template_name = 'companies/company_edit.html'
    delete = False
    ajax_redirect = True
    success_url = reverse_lazy('companies-list')

    def get_billinginfo_kwargs(self, **kwargs):
        kwargs = super(Edit, self).get_billinginfo_kwargs(**kwargs)
        object_type = ContentType.objects.get_for_model(self.object)
        try:
            instance = BillingInfo.objects.get(
                content_type__pk=object_type.pk,

                object_id=self.object.pk
            )
        except BillingInfo.DoesNotExist:
            instance = None
        kwargs['instance'] = instance
        return kwargs

    def form_valid(self, company_form):
        if company_form.cleaned_data.get('delete', False):
            self.delete = True
            # Keep a reference to PK so we can send it back in response
            self.deleted_pk = self.object.pk

            # As company is created initial accounts are created for them.
            # Delete them as well.
            try:
                Account.objects.filter(company=self.object).delete()

                # Finally delete the company
                self.object.delete()
            except ProtectedError:
                messages.error(self.request, "This company cannot be deleted because it has other data associated to it.")
                return http.HttpResponseRedirect(self.success_url)
        if company_form.cleaned_data.get('active', None) is False:
            # This company's displayable accounts must also be made inactive.
            qs = utils.displayable_accounts(company_form.instance)
            for account in qs:
                account.active = False
                account.save()
        # process account formsets only if company is not being deleted
        if not company_form.cleaned_data.get('delete', False):
            ctx = self.get_context_data()
            billing_forms = ctx.get('billinginfo_form')
            bill_info = self.get_billinginfo_kwargs()['instance']

            for bill in billing_forms:
                if bill.name == 'payment_terms' and bill.value() == None:
                    pass
                else:
                    setattr(bill_info, bill.name, bill.value())
            bill_info.save()

            account_forms = ctx.get('account_formset').forms
            for acct_form in account_forms:
                if len(getattr(acct_form, 'service_accounts', [])):
                    # determine if account form data has changed and is still valid
                    if acct_form.has_changed() and acct_form.is_valid():
                        counter = 0
                        for key in acct_form.service_accounts:
                            new = acct_form.cleaned_data.get(key['field_name'])
                            print(new)
                            existing = acct_form.service_accounts[counter]['service_account'].profile

                            if new != existing:
                                update_svc_account = acct_form.service_accounts[counter]['service_account']
                                update_svc_account.profile = new
                                update_svc_account.save()
                            counter += 1
                else:
                    acct_form.is_valid()
                    should_delete = acct_form.cleaned_data.get('DELETE')
                    if should_delete:
                        try:
                            acct_form.instance.delete()
                        except AssertionError:
                            pass
                        # Remove the account form
                        del acct_form
                    else:
                        print(self.object.client)
                        acct_form.instance.client = self.object.client
                        acct_form.save()

        # If the company is deleted then we do not get to obtain this variable
        try:
            acct_formset = ctx.get('account_formset')
            del acct_formset
            company_form.save()
        except UnboundLocalError:
            pass

        print("noerror")
        return http.HttpResponseRedirect(self.success_url)
        # return super(Edit, self).form_valid(company_form)

    def get_json_details(self, details):
        json_details = {
            'pk': self.object.pk or getattr(self, 'deleted_pk', ''),
            'name': self.object.name,
            'deleted': self.delete,
            'active': self.object.active,
        }
        json_details.update(super(Edit, self).get_json_details(details))

        return json_details


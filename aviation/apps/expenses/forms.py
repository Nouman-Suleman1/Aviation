from django import forms
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from aviation.apps.client import forms as client_forms
from aviation.apps.expenses import utils, models
from aviation.apps.location.models import Location
from aviation.apps.vehicles import utils as vehicle_utils
from aviation.apps.account import models as account_models
from aviation.apps.attachmentsform import forms as attachments_forms
from aviation.apps.enterprise import models as enterprise_models
from aviation.apps.financial import models as financial_models, \
    utils as financial_utils
from aviation.apps.track.models import TrackedObject
from aviation.apps.utils.forms import optgroup_choices, \
    optgroup_choices_from_json


def get_active_profiles(client, includes=[]):
    qs = (account_models.ClientProfile.objects
          .active_for_client(client, include=includes)
          .extra(select={
        'lower_first': 'lower("client_clientprofile"."first_name")',
        'lower_last': 'lower("client_clientprofile"."last_name")'
    })
          .select_related('user', 'user__identity')
          .order_by('lower_first', 'lower_last')
          )
    return qs


class CompanyAccountChoiceField(forms.ModelChoiceField):

    def label_from_instance(self, obj):
        return str(obj.company)

class ExpenseFilterForm(client_forms.InvoiceeChoicesMixin, forms.Form):
    """
    Form used to filter expenses.

    It might make sense to combine some of logic in __init__
    with the ExpenseForm ModelForm? Some repetition here.
    """

    account = forms.ModelChoiceField(
        label=_('Paid with'),
        required=False,
        empty_label=_('Paid with'),
        queryset=financial_models.Account.objects.none(),
        widget=forms.Select(attrs={'class': 'persist-state'})
    )
    payee = forms.CharField(
        required=False,
        label=_('Payee'),
        widget=forms.TextInput(attrs={'placeholder': 'Payee',
                                      'class':
                                          'persist-state js-autocomplete'}))

    expense_date_range_start = forms.DateField(required=False,
                                               widget=forms.TextInput(attrs={'placeholder': 'Start Date',
                                                                             'class': 'persist-state'}))
    expense_date_range_end = forms.DateField(required=False,
                                             widget=forms.TextInput(attrs={'placeholder': 'End Date',
                                                                           'class': 'persist-state'}))
    submit_date_range_start = forms.DateField(required=False,
                                              widget=forms.TextInput(attrs={'placeholder': 'Submitted on',
                                                                            'class': 'persist-state'}))
    submit_date_range_end = forms.DateField(required=False,
                                            widget=forms.TextInput(attrs={'placeholder': 'Submitted on',
                                                                          'class': 'persist-state'}))
    amount = forms.DecimalField(
        max_digits=16, decimal_places=2, required=False,
        widget=forms.TextInput(attrs={'placeholder': 'Amount',
                                      'class': 'persist-state'}))
    location = forms.ModelChoiceField(
        label=_('Location'),
        required=False,
        queryset=Location.objects.all(),
        widget=forms.HiddenInput(attrs={'class':
                                            'persist-state js-autocomplete'}),
    )
    description = forms.CharField(required=False,
                                  widget=forms.TextInput(attrs={'placeholder': 'Description',
                                                                'class': 'persist-state'}))

    PAYMENT_CHOICES = (
        ('', _('Payment status')),
        ('paid', _('Paid')),
        ('unpaid', _('Unpaid')))

    payment_status = forms.ChoiceField(
        required=False,
        choices=PAYMENT_CHOICES,
        widget=forms.Select(attrs={'class': 'persist-state'}))

    RECEIPT_CHOICES = (
        ('', _('Receipt status')),
        ('has', _('Has receipt')),
        ('missing', _('Missing receipt')),
        ('no', _('No receipt')))

    receipt_status = forms.ChoiceField(
        required=False,
        choices=RECEIPT_CHOICES,
        widget=forms.Select(attrs={'class': 'persist-state'}))

    SUBMITTED_CHOICES = (
        ('', _('Submitted status')),
        ('draft', _('Draft')),
        ('submitted', _('Submitted')))

    submitted_status = forms.ChoiceField(required=False,
                                         choices=SUBMITTED_CHOICES,
                                         widget=forms.Select(attrs={'class': 'persist-state'}))
    aircraft = forms.ModelMultipleChoiceField(
        label=_('Aircraft'),
        required=False,
        queryset=TrackedObject.objects.none(),
        widget=forms.SelectMultiple(
            attrs={'class': 'chosen persist-state',
                   'data-placeholder': 'Aircraft'}),
    )
    overhead = forms.ModelMultipleChoiceField(
        label=_('Overhead'),
        required=False,
        queryset=TrackedObject.objects.none(),
        widget=forms.SelectMultiple(
            attrs={'class': 'chosen persist-state',
                   'data-placeholder': 'Overhead'}),
    )
    company = forms.ModelChoiceField(
        label=_('Company'),
        required=False,
        empty_label=_('Company'),
        queryset=enterprise_models.Company.objects.none(),
        widget=forms.Select(attrs={'class': 'persist-state'})
    )
    invoicee = forms.ModelChoiceField(
        label=_('Invoicee'),
        required=False,
        empty_label=_('Invoicee'),
        queryset=enterprise_models.BillingInfo.objects.none(),
        widget=forms.Select(attrs={'class': 'persist-state'})
    )

    category = forms.ModelChoiceField(
        label=_('Category'),
        required=False,
        empty_label=_('Category'),
        queryset=financial_models.Account.objects.none(),
        widget=forms.Select(attrs={'class': 'persist-state'})
    )

    REIMBURSEMENT_CHOICES = (
        ('', _('Reimbursement status')),
        ('is_reimburse', _('Is Reimbursement')),
        ('no_reimburse', _('Is not Reimbursement')))
    reimbursement_status = forms.ChoiceField(required=False,
                                             choices=REIMBURSEMENT_CHOICES,
                                             widget=forms.Select(attrs={'class': 'persist-state'}))
    passenger = forms.ModelMultipleChoiceField(
        label=_('Passengers'),
        required=False,
        queryset=account_models.ClientProfile.objects.none(),
        widget=forms.SelectMultiple(
            attrs={'class': 'chosen persist-state',
                   'data-placeholder': 'Passenger'}),
    )
    trip_date_range_start = forms.DateField(
        required=False,
        widget=forms.TextInput(attrs={'placeholder': 'From  yyyy-mm-dd',
                                      'class': 'persist-state'}))
    trip_date_range_end = forms.DateField(
        required=False,
        widget=forms.TextInput(attrs={'placeholder': 'To  yyyy-mm-dd',
                                      'class': 'persist-state'}))

    check_number = forms.CharField(
        required=False,
        label=_('Check Number'),
        widget=forms.TextInput(attrs={'placeholder': 'Check Number',
                                      'class':
                                          'persist-state js-autocomplete'}))

    MISSING_CHOICES = (
        ('tracked_object', _('Association')),  # not a form field
        ('amount', _('Amount')),
        ('category', _('Category')),
        ('company', _('Company Paying')),
        ('description', _('Description')),
        ('date_transacted', _('Expensed On date')),  # not a form field
        ('invoicee', _('Invoicee')),
        ('location', _('Location')),
        ('account', _('Paid with')),
        ('payee', _('Payee')),
    )

    missing = forms.MultipleChoiceField(
        required=False,
        choices=MISSING_CHOICES,
        widget=forms.SelectMultiple(
            attrs={'class': 'chosen persist-state',
                   'data-placeholder': 'Missing information'}),
    )

    def __init__(self, profile, client, data=None, *args, **kwargs):
        super(ExpenseFilterForm, self).__init__(data=data, *args, **kwargs)

        self.client = client

        active_profiles = get_active_profiles(self.client)
        self.fields['expensed_by'] = forms.ModelMultipleChoiceField(
            queryset=active_profiles,
            label=_('Expensed By'),
            required=False,
            widget=forms.SelectMultiple(
                attrs={'class': 'chosen persist-state',
                       'data-placeholder': 'Expensed By'}),
        )

        # TODO? DRY from ExpenseForm
        self.fields['account'].queryset = (financial_models.Account.objects
                                           .for_client(profile.client)
                                           .select_related('company')
                                           .order_by('company')
                                           .filter(account_type__in=
                                                   [financial_models.Account.BANK_TYPE,
                                                    financial_models.Account.CREDIT_CARD_TYPE])
                                           )
        # Use optgroups for accounts.
        optgroup_choices(
            self.fields['account'], func=financial_utils.get_company_name)

        aircraft_choices, all_aircraft = vehicle_utils.aircraft_choices(client)
        field = self.fields['aircraft']
        field.choices = aircraft_choices
        field.queryset = all_aircraft

        overhead_choices, all_overhead = utils.overhead_choices(client)
        field = self.fields['overhead']
        field.choices = overhead_choices
        field.queryset = all_overhead

        self.fields['company'].queryset = enterprise_models.Company.objects \
            .filter(client=client).order_by('name')

        field = self.fields['category']
        field.queryset = financial_utils.get_category_qs(client)
        categories = financial_utils.get_categories(client, field.queryset)
        optgroup_choices_from_json(field=field, json_choices=categories)

        if not profile.is_admin():
            del self.fields['invoicee']
            del self.fields['passenger']
        else:
            field = self.fields['invoicee']
            field.queryset = (
                enterprise_models.BillingInfo.objects.for_client(client)
                    # Only include BillingInfo objects that are tied to
                    # at least one line item.
                    .exclude(lineitem=None)
                    .order_by('name')
            )
            self.to_choices[0] = ['', _('Invoicee')]
            field.choices = self.get_choices(field.queryset, self.to_choices,
                                             filter_active=True)

            self.fields['passenger'].queryset = active_profiles


class MarkAsPaid(forms.ModelForm):
    """
    Form to obtain bill payment data.
    """

    account = forms.ModelChoiceField(label=_('Account'),
                                     queryset=financial_models.Account.objects.none())
    check_number = forms.CharField(max_length=30, required=False)

    class Meta:
        model = financial_models.Transaction
        fields = ('date_transacted',)

    def __init__(self, expense, *args, **kwargs):
        super(MarkAsPaid, self).__init__(*args, **kwargs)

        field = self.fields['account']
        field.queryset = (financial_models.Account.objects
                          .active_for_client(expense.created_by.client)
                          .filter(account_type__in=
                                  [financial_models.Account.BANK_TYPE,
                                   financial_models.Account.CREDIT_CARD_TYPE])
                          .select_related('company')
                          .order_by('company')
                          )

        # Use optgroups for accounts.
        optgroup_choices(
            self.fields['account'], func=financial_utils.get_company_name)

    def clean(self):
        cleaned_data = super(MarkAsPaid, self).clean()
        account = cleaned_data.get('account')
        if account and \
                account.account_type == financial_models.Account.BANK_TYPE:
            if not cleaned_data.get('check_number', None):
                message = _('The check number field is required when '
                            'choosing this account type.')
                self._errors['check_number'] = self.error_class([message])

                del cleaned_data['check_number']

        return self.cleaned_data


class ExpenseFormBase(attachments_forms.AttachmentsFormMixin,
                      client_forms.InvoiceeChoicesMixin, forms.ModelForm):
    """
    Base class subclassed by `DraftExpenseForm` and `PostedExpenseForm`.
    """
    is_paid = False

    amount = forms.DecimalField(required=False)
    paid = forms.BooleanField(label=_('Payment status'), required=False,
                              widget=forms.Select(choices=((True, _('Paid')), (False, _('Unpaid')))))
    account = forms.ModelChoiceField(
        label=_('Account'),
        required=False,
        empty_label=_('Account'),
        queryset=financial_models.Account.objects.none(),
    )
    account_unpaid = CompanyAccountChoiceField(
        label=_('Account Unpaid'),
        required=False,
        queryset=financial_models.Account.objects.none(),
    )
    no_receipt = forms.BooleanField(label=_("No receipts"), required=False)
    reimburse = forms.BooleanField(
        label=_("Personal Reimbursement"), required=False)

    memorized = forms.BooleanField(
        label=_("Memorized"), required=False)

    external_id = forms.CharField(widget=forms.HiddenInput, required=False)
    date_paid = forms.CharField(widget=forms.TextInput, required=False)

    class Meta:
        model = models.Expense
        fields = (
            'payee',
            'expensed_by',
            'date_paid',  # for a "paid" expense
            'check_number',  # for a "paid" expense
            'date_due',  # for an "unpaid" expense
            'reimburse',
            'no_receipt',
            'external_id',
            'memorized',
            'memorized_name'
        )

    def __init__(self, profile, *args, **kwargs):
        """
        Setup initial field querysets and other settings.

        """
        super(ExpenseFormBase, self).__init__(*args, **kwargs)

        self.client = profile.client
        self.profile = profile
        payment_account_pk = None
        self.payment_lineitem = None

        if (not self.profile.client.subscription.level.multiple_companies_allowed or
                not self.use_admin_fields()):
            if 'account_unpaid' in self.fields:
                del self.fields['account_unpaid']
            if not self.use_admin_fields():
                if 'expensed_by' in self.fields:
                    del self.fields['expensed_by']

        if self.instance.pk:
            if 'amount' in self.fields:
                self.initial['amount'] = self.instance.amount

            self.is_paid = ((not self.instance.is_bill) or
                            (self.instance.is_posted and
                             # TODO - this logic is horrible!
                             # It says if there are any payments whatsoever
                             # the bill is paid.
                             self.instance.payments.count() > 0))

            if 'paid' in self.fields:
                self.initial['paid'] = self.is_paid

            self.payment_lineitem = utils.get_payment_lineitem(self.instance)
            if self.payment_lineitem:
                payment_account_pk = self.payment_lineitem.account_id

        if 'account_unpaid' in self.fields:
            field = self.fields['account_unpaid']
            if (self.instance.pk and
                    self.instance.transaction.transaction_type ==
                    financial_models.Transaction.BILL_TYPE and
                    payment_account_pk):
                includes = [payment_account_pk]
                field.initial = payment_account_pk
            else:
                includes = []
            field.queryset = (
                financial_models.Account.objects
                    .active_for_client(profile.client, includes)
                    .select_related('company')
                    .filter(account_type=financial_models.Account.PAYABLE_TYPE,
                            company__isnull=False)
                    .order_by('company')
            )
            self.fields['account_unpaid'].choices = [("", _('Company'))] + list(self.fields['account_unpaid'].choices)[1:]

        if 'expensed_by' in self.fields:
            field = self.fields['expensed_by']
            if self.instance.pk and self.instance.expensed_by:
                includes = [self.instance.expensed_by.pk]
            else:
                includes = []
            active_profiles = get_active_profiles(self.client, includes)
            field.queryset = active_profiles
            field.empty_label = _('Expensed by')
            if not self.instance.pk:
                field.initial = profile

        # Set the form label for payee
        field = self.fields['payee']
        field.widget = forms.TextInput(attrs={'placeholder': _('Payee')})

        # Set the form label for memorized name
        field = self.fields['memorized_name']
        field.widget = forms.TextInput(attrs={'label': _('')})

        # Reset some field labels/help text, etc.
        field = self.fields['account']
        if (self.instance.pk and payment_account_pk):
            includes = [payment_account_pk]
            field.initial = payment_account_pk
        else:
            includes = []
        field.queryset = (financial_models.Account.objects
                          .active_for_client(self.client, includes)
                          .select_related('company')
                          .order_by('company')
                          .filter(account_type__in=
                                  [financial_models.Account.BANK_TYPE,
                                   financial_models.Account.CREDIT_CARD_TYPE])
                          )

        # Use optgroups for accounts.
        optgroup_choices(
            self.fields['account'], func=financial_utils.get_company_name)

    def use_admin_fields(self):
        """
        Determine if admin-only fields should be used in this form.

        """
        return self.profile and self.profile.is_admin()

    def clean_paid(self):
        data = self.cleaned_data
        paid = data['paid']
        if paid:
            if 'date_due' in data:
                data['date_due'] = None
        else:
            if 'date_paid' in data:
                data['date_paid'] = None

        return paid

    def clean_amount(self):
        """
        Verify the amount posted on the form.

        """
        # TODO: is this doing something beyond normal validation?
        value = self.cleaned_data['amount']
        field = self.fields['amount']
        if not value and field.required:
            raise forms.ValidationError(field.error_messages['required'])
        return value

    def clean_memorized(self):
        """
        Saves memorized bool
        """

        return self.cleaned_data['memorized']


class ExpenseDraftForm(ExpenseFormBase):
    """
    A form used to edit a :class:`~expense.models.Expense`.
    """

    attachments = attachments_forms.AttachmentsField(required=False)
    all_filenames = forms.CharField(widget=forms.HiddenInput, required=False)


class ExpensePostedForm(ExpenseDraftForm):
    """
    Form to edit posted expenses.
    """

    def __init__(self, profile, *args, **kwargs):
        super(ExpensePostedForm, self).__init__(profile, *args, **kwargs)

        # Require the `payee` field.
        self.fields['payee'].required = True

        if self.payment_lineitem and self.instance.is_invoiced:
            # Set the account field to just the accounts for the company paying
            field = self.fields['account']
            field.empty_label = None
            field.queryset = field.queryset.filter(
                company=self.payment_lineitem.account.company
            )

            # Use optgroups for accounts.
            optgroup_choices(
                self.fields['account'], func=financial_utils.get_company_name)

    def clean(self):
        """
        Determine if a ledger credit is required.
        If so, ensure the credit account and date field are present.

        """
        data = self.cleaned_data
        if data.get('paid'):
            return self.check_paid_data(data)
        else:
            return self.check_unpaid_data(data)

    def check_paid_data(self, data):
        # Credit account and date always required for paid transactions.
        if not data.get('account'):
            self._errors["account"] = \
                self.error_class(["Missing Paid With."])
            if 'account' in data:
                del data['account']
        if not data.get('date_paid'):
            self._errors["date_paid"] = \
                self.error_class(["Missing Date Paid."])
            if 'date_paid' in data:
                del data['date_paid']
        return data

    def check_unpaid_data(self, data):
        if not data.get('account_unpaid'):
            self._errors["account_unpaid"] = \
                self.error_class(["Missing Company Paying."])
            if 'account_unpaid' in data:
                del data['account_unpaid']
        if not data.get('date_due'):
            self._errors["date_due"] = \
                self.error_class(["Missing Date Due."])
            if 'date_due' in data:
                del data['date_due']
        return data


class ExpenseSubmitForm(ExpensePostedForm):
    """
    Form used to verify an expense can be submitted.
    """

    def clean(self):
        """
        Determine if a ledger credit is required.
        If so, ensure the credit account and date field are present.

        This is less stringent validation than PostedExpenseForm.clean().
        """
        data = self.cleaned_data
        if self.is_paid:
            return self.check_paid_data(data)
        else:
            # Account payable and date due not required for submission.
            return data


class PaidBillForm(ExpensePostedForm):
    """
    Form used to edit a paid bill.
    """

    paid = forms.BooleanField(label=_('Payment status'), required=False,
                              widget=forms.HiddenInput())
    payment_number = forms.CharField(
        max_length=30,
        label=_('Check number'),
        required=False,
    )

    def __init__(self, profile, *args, **kwargs):
        super(PaidBillForm, self).__init__(profile, *args, **kwargs)
        del self.fields['account_unpaid']
        del self.fields['date_due']
        del self.fields['check_number']

        if self.payment_lineitem:
            payment_account_pk = self.payment_lineitem.account_id
            self.fields['account'].initial = self.payment_lineitem.account
            self.initial['payment_number'] = \
                self.payment_lineitem.transaction.payment.check_number

    def clean(self):
        """
        Ensure the credit account and date fields are present, and number
        field if the account is a Bank-type.

        """
        data = self.cleaned_data
        account = data.get('account', None)
        # Credit account and date always required for paid transactions.
        if account and data.get('date_paid', None):
            if account.account_type == financial_models.Account.BANK_TYPE \
                    and not data.get('payment_number', None):
                message = _('The check number field is required when '
                            'choosing this account type.')
                self._errors['payment_number'] = self.error_class([message])

                del data['payment_number']
            return data
        else:
            raise forms.ValidationError(_('Missing payment data.'))


class LineItemDraftForm(client_forms.InvoiceeChoicesMixin, forms.ModelForm):
    location = forms.ModelChoiceField(
        label=_('Location'),
        required=False,
        queryset=Location.objects.all(),
        widget=forms.HiddenInput,
    )

    class Meta:
        model = financial_models.LineItem
        fields = (
            'tracked_object',
            #            'transaction',
            'amount',
            'account',
            'description',
            'charge_units',
            'date',
            'location',
            'invoicee',
        )

    def __init__(self, client, *args, **kwargs):
        category_queryset = kwargs.pop('category_queryset')
        invoicee_queryset = kwargs.pop('invoicee_queryset')
        association_queryset = kwargs.pop('association_queryset')

        super(LineItemDraftForm, self).__init__(*args, **kwargs)

        field = self.fields['account']
        field.label = _('Category')
        field.queryset = category_queryset
        optgroup_choices(
            field=field, func=lambda obj: obj.get_account_type_display())

        if not invoicee_queryset:
            del self.fields['invoicee']
        else:
            field = self.fields['invoicee']
            field.queryset = invoicee_queryset
            self.to_choices[0] = ['', _('Invoicee')]
            field.choices = self.get_choices(field.queryset, self.to_choices,
                                             filter_active=False)

        field = self.fields['tracked_object']
        field.queryset = association_queryset


class LineItemSubmitForm(forms.ModelForm):
    """
    Form used to determine if a line item of a
    :class:`~financial.models.Transaction` is blocking submission.
    """

    class Meta:
        model = financial_models.LineItem
        fields = (
            'tracked_object',
            'amount',
            'account',
            'description',
            'charge_units',
            'date',
            'location',
            'invoicee',
        )

    def __init__(self, data=None, *args, **kwargs):
        super(LineItemSubmitForm, self).__init__(data=data, *args, **kwargs)
        self.fields['account'].required = True
        self.fields['amount'].required = True


class LineItemPostedForm(LineItemDraftForm):
    """
    Class for "posted" line items.
    """

    def __init__(self, *args, **kwargs):
        super(LineItemPostedForm, self).__init__(*args, **kwargs)
        self.fields['account'].required = True
        self.fields['amount'].required = True


class LineItemFormSet(forms.models.BaseInlineFormSet):
    """
    A formset for expense and bill line items.
    Passes special kwargs to each lineitem form.
    """

    class Meta:
        model = financial_models.LineItem

    def __init__(self, *args, **kwargs):
        self.client = kwargs.pop('client')
        self.category_queryset = kwargs.pop('category_queryset')
        self.invoicee_queryset = kwargs.pop('invoicee_queryset')
        self.association_queryset = kwargs.pop('association_queryset')
        # Exclude payment line items from the formset queryset.
        queryset = self.model.objects.filter(Q(account=None) |
                                             Q(account__in=self.category_queryset))
        super(LineItemFormSet, self).__init__(queryset=queryset,
                                              *args, **kwargs)

    def _construct_form(self, i, **kwargs):
        kwargs.setdefault('category_queryset', self.category_queryset)
        kwargs.setdefault('invoicee_queryset', self.invoicee_queryset)
        kwargs.setdefault('association_queryset', self.association_queryset)
        kwargs.setdefault('client', self.client)
        return super(LineItemFormSet, self)._construct_form(i, **kwargs)

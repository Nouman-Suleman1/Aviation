"""
Invoice forms
"""
from django import forms
from django.contrib.contenttypes.models import ContentType
from django.utils.translation import gettext_lazy as _

from aviation.apps.client import forms as client_forms
from aviation.apps.invoices import models
from aviation.apps.vehicles import utils as vehicle_utils
from aviation.apps.account import models as account_models
from aviation.apps.enterprise import models as enterprise_models
from aviation.apps.financial import models as financial_models
from aviation.apps.financial.utils import get_company_name
from aviation.apps.track import models as track_models
from aviation.apps.utils.forms import optgroup_choices


def get_category_qs(client):
    """
    Return a queryset of income accounts belonging to a client.
    """
    return (financial_models.Account.objects
            .for_client(client)
            .active()
            .filter(account_type=financial_models.Account.INCOME_TYPE)
            .extra(select={
                'lower_title': 'lower("financial_account"."title")'})
            .order_by('lower_title')
            )


class InvoiceForm(client_forms.InvoiceeChoicesMixin, forms.ModelForm):
    """
    Form for creating or editing an invoice.
    """
    billing_from = forms.ModelChoiceField(
        required=True, label=_('From'),
        queryset=enterprise_models.BillingInfo.objects.none())
    billing_to = forms.ModelChoiceField(
        required=True, label=_('To'),
        queryset=enterprise_models.BillingInfo.objects.none())
    date_due = forms.DateField(required=False)

    class Meta:
        model = models.Invoice
        fields = (
            'date_send', 'payment_terms', 'description', 'billing_from',
            'billing_to')

    def __init__(self, client=None, *args, **kwargs):
        self.client = client
        super(InvoiceForm, self).__init__(*args, **kwargs)
        self.instance.client = self.client

        # don't include inactive companies
        field = self.fields['billing_from']

        # sorry, but we can't query on the related object. so this will be a
        # two part process
        ctype = ContentType.objects.get_for_model(enterprise_models.Company)

        companies = (
            enterprise_models.Company.objects
            .active_for_client(self.client,
                # If we're working with an existing Invoice instance,
                # explicitly include the Billing From Company since it may be
                # associated with a now inactive object
                include=([self.instance.billing_from.object_id]
                    if self.instance.pk and
                    self.instance.pk and
                    self.instance.billing_from
                    else [])
                )
            .values_list('pk', flat=True)
        )

        field.queryset = (enterprise_models.BillingInfo.objects
            .for_client(self.client)
            .filter(content_type__id=ctype.pk)
            .filter(object_id__in=companies)
            .exclude(is_company=False)
        )
        if field.queryset.exists():
            field.initial = field.queryset.filter(client=self.client).first()

        field = self.fields['billing_to']
        field.queryset = (
            enterprise_models.BillingInfo.objects.active_for_client(
                self.client,
                # If we're working with an existing Invoice instance,
                # explicitly include the Billing To since it may be
                # associated with a now inactive object
                include=([self.instance.billing_to.pk]
                    if self.instance.pk and
                    self.instance.pk and
                    self.instance.billing_to
                    else [])
            )
        )
        # No 'active' filtering needed because we've already taken care
        # of that in the queryset
        field.choices = self.get_choices(field.queryset, self.to_choices)

    def clean(self):
        cd = super(InvoiceForm, self).clean()
        payment_terms = cd.get('payment_terms')
        date_due = cd.get('date_due', None)
        if payment_terms == models.Invoice.SELECT_DATE and not date_due:
            message = _('The date due field is required when payment terms'
                        ' is "Select date".')
            self._errors['date_due'] = self.error_class([message])
        return self.cleaned_data


class LineItemFormSet(forms.models.BaseInlineFormSet):
    """
    An inlineformset to use with :class: `LineItemFormSet` below.
    Allows default fields to be passed to the model form.
    """
    class Meta:
        model = financial_models.LineItem

    def __init__(self, *args, **kwargs):
        self.client = kwargs.pop('client')
        # Exclude receivable line items from the formset queryset.
        kwargs['queryset'] = self.model.objects.exclude(
            account__account_type=financial_models.Account.RECEIVABLE_TYPE)
        self.category_queryset = kwargs.pop('category_queryset')
        self.association_queryset = kwargs.pop('association_queryset')
        super(LineItemFormSet, self).__init__(*args, **kwargs)

    def _construct_form(self, i, **kwargs):
        kwargs.setdefault('client', self.client)
        kwargs.setdefault('category_queryset', self.category_queryset)
        kwargs.setdefault('association_queryset', self.association_queryset)
        return super(LineItemFormSet, self)._construct_form(i, **kwargs)


class LineItemForm(forms.ModelForm):
    class Meta:
        model = financial_models.LineItem
        fields = (
            'tracked_object',
            'description',
            'transaction',
            'amount',
            'account',
            'charge_rate',
            'charge_units',)
        widgets = {'tracked_object': forms.HiddenInput}

    def __init__(self, client, *args, **kwargs):
        self.category_queryset = kwargs.pop('category_queryset')
        self.association_queryset = kwargs.pop('association_queryset')
        super(LineItemForm, self).__init__(*args, **kwargs)

        field = self.fields['account']
        field.label = _('Category')
        # Limit accounts to income accounts owned by the client.
        field.queryset = self.category_queryset

        # Limit tracked objects to those active owned by the client.
        self.fields['tracked_object'].queryset = self.association_queryset

    def clean_amount(self):
        value = self.cleaned_data['amount']
        return -value if value else None


class FilterForm(client_forms.InvoiceeChoicesMixin, forms.Form):
    """
    Form used to filter list of invoices.
    """

    STATUS_CHOICES = (
        ('', _('Status')),
        ('draft', _('Draft')),
        ('late', _('Late')),
        ('paid', _('Paid')),
        ('unpaid', _('Unpaid')),
        ('voided', _('Voided')))

    date_sent_range_start = forms.DateField(
        required=False,
        widget=forms.TextInput(attrs={'placeholder': 'From  yyyy-mm-dd', 'class':'persist-state'}),
    )
    date_sent_range_end = forms.DateField(
        required=False,
        widget=forms.TextInput(attrs={'placeholder': 'From  yyyy-mm-dd', 'class':'persist-state'}),
    )
    amount = forms.DecimalField(
        max_digits=16, decimal_places=2, required=False,
        widget=forms.TextInput(attrs={'placeholder':'Amount','class':'persist-state'}),
    )
    status = forms.ChoiceField(
        required=False, choices=STATUS_CHOICES,
        widget=forms.Select(attrs={'class':'persist-state'}),
    )
    billing_from = forms.ModelChoiceField(
        required=False, label=_('From'),
        queryset=enterprise_models.BillingInfo.objects.none(),
        widget=forms.Select(attrs={'class':'persist-state'}),
    )
    billing_to = forms.ChoiceField(
        required=False, label=_('To'),
        widget=forms.Select(attrs={'class':'persist-state'}),
    )
    aircraft = forms.ModelMultipleChoiceField(
        label=_('Aircraft'),
        required=False,
        queryset=track_models.TrackedObject.objects.none(),
        widget=forms.SelectMultiple(
            attrs={'class':'chosen persist-state', 'data-placeholder':'Aircraft'}),
    )
    number = forms.IntegerField(required=False, min_value=0,
        widget=forms.TextInput(attrs={'placeholder': 'From  yyyy-mm-dd', 'class':'persist-state'}),
    )
    passenger = forms.ModelMultipleChoiceField(
        label=_('Passengers'),
        required=False,
        queryset=account_models.ClientProfile.objects.none(),
        widget=forms.SelectMultiple(
            attrs={'class':'chosen persist-state', 'data-placeholder':'Passenger'}),
    )
    trip_date_range_start = forms.DateField(
        required=False,
        widget=forms.TextInput(attrs={'placeholder': 'From  yyyy-mm-dd', 'class':'persist-state'}),
    )
    trip_date_range_end = forms.DateField(
        required=False,
        widget=forms.TextInput(attrs={'placeholder': 'To  yyyy-mm-dd', 'class':'persist-state'}),
    )

    MISSING_CHOICES = (
        ('description', _('Description')),           # not a form field
        ('amount', _('Amount')),
        ('tracked_object', _('Association')),        # not a form field
    )

    missing = forms.MultipleChoiceField(
        required=False,
        choices=MISSING_CHOICES,
        widget=forms.SelectMultiple(
            attrs={'class':'chosen persist-state',
                   'data-placeholder': 'Missing information'})
    )

    def __init__(self, profile, client, *args, **kwargs):
        self.client = client
        super(FilterForm, self).__init__(*args, **kwargs)

        # get companies who have sent invoices.
        from_ids = (
            models.Invoice.objects
            .for_client(self.client)
            .values_list('billing_from__pk', flat=True)
        )
        field = self.fields['billing_from']
        field.queryset = (
            enterprise_models.BillingInfo.objects
            .for_client(self.client)
            .exclude(object_id=None)
            .exclude(is_company=False)
            .filter(pk__in=from_ids)
        )
        field.label = _('From')

        aircraft_choices, all_aircraft = vehicle_utils.aircraft_choices(client)
        field = self.fields['aircraft']
        field.choices = aircraft_choices
        field.queryset = all_aircraft

        if not profile.is_admin():
            del self.fields['billing_to']
            del self.fields['passenger']
        else:
            to_ids = (
                models.Invoice.objects
                .for_client(self.client)
                .values_list('billing_to__pk', flat=True)
            )
            field = self.fields['billing_to']
            field.queryset = (
                enterprise_models.BillingInfo.objects
                .for_client(self.client)
                .filter(pk__in=to_ids)
            )
            field.choices = self.get_choices(field.queryset, self.to_choices)
            field.label = _('To')

            self.fields['passenger'].queryset = (
                account_models.ClientProfile.objects
                .for_client(client)
                .searchable()
                .select_related('user', 'user__identity')
                .order_by('first_name', 'last_name')
            )


class SendLineItem(forms.ModelForm):
    """
    Form used to determine if a line item of a
    :class:`~invoices.models.Invoice` is not valid for sending the invoice.
    """
    class Meta:
        model = financial_models.LineItem
        fields = ('account', 'charge_units', 'description', 'amount')

    def __init__(self, *args, **kwargs):
        """
        Require certain LineItem fields for sending an invoice.
        """
        super(SendLineItem, self).__init__(*args, **kwargs)

        field = self.fields['account']
        field.required = True
        field = self.fields['description']
        field.required = True


class CanSendInvoiceForm(InvoiceForm):
    """
    Require certain InvoiceForm fields before sending an invoice.

    This form is used on the invoice detail page to check if the required
    fields are present in order to send.
    """
    def __init__(self, *args, **kwargs):
        super(CanSendInvoiceForm, self).__init__(*args, **kwargs)

        if self.fields.get('payment_terms', None):
            field = self.fields['payment_terms']
            field.required = True

        if self.fields.get('description', None):
            field = self.fields['description']
            field.required = True


class SendInvoiceForm(CanSendInvoiceForm):
    """
    Collects and validates sending and remittance data for an invoice.
    """
    class Meta:
        model = models.Invoice
        fields = ('from_name', 'to_name',
                  'billing_email', 'billing_cc_email', 'billing_address',
                  'remittance_email', 'remittance_address',
                  'remittance_instructions', 'signature', )

    def __init__(self, *args, **kwargs):
        super(SendInvoiceForm, self).__init__(*args, **kwargs)

        if 'billing_from' in self.fields:
            del self.fields['billing_from']
        if 'billing_to' in self.fields:
            del self.fields['billing_to']

        bill_from = self.instance.billing_from
        bill_to = self.instance.billing_to

        field = self.fields['from_name']
        field.required = True
        field.label = _('Name')
        field.widget = forms.TextInput(attrs={'placeholder': _('Name')})
        self.initial['from_name'] = bill_from.name

        field = self.fields['remittance_email']
        field.required = True
        field.label = _('Email')
        field.widget = forms.TextInput(
            attrs={'placeholder': _('Email Address')})
        self.initial['remittance_email'] = bill_from.remittance_email

        field = self.fields['remittance_address']
        field.label = _('Address')
        field.widget = forms.Textarea(
            attrs={'placeholder': _('Postal Address')})
        self.initial['remittance_address'] = bill_from.remittance_address

        field = self.fields['remittance_instructions']
        field.label = _('Instructions')
        field.widget = forms.Textarea(
            attrs={'placeholder': _('Payment Instructions')})
        self.initial['remittance_instructions'] = (
            bill_from.remittance_instructions)

        field = self.fields['signature']
        field.label = _('Email Signature')
        field.widget = forms.Textarea(
            attrs={'placeholder': _('Email Signature')})
        if bill_from.signature:
            self.initial['signature'] = (bill_from.signature)
        else:
            self.initial['signature'] = (
                'Thanks for your business and prompt payment,\n{}'.format(
                    bill_from.name))

        field = self.fields['to_name']
        field.required = True
        field.label = _('Name')
        field.widget = forms.TextInput(attrs={'placeholder': _('Name')})
        self.initial['to_name'] = bill_to.name

        field = self.fields['billing_email']
        field.required = True
        field.label = _('Email')
        field.widget = forms.TextInput(
            attrs={'placeholder': _('Email Address')})
        self.initial['billing_email'] = bill_to.billing_email

        field = self.fields['billing_cc_email']
        field.required = False
        field.label = _('CC Email')
        field.widget = forms.TextInput(
            attrs={'placeholder': _('CC Email Address')})
        self.initial['billing_cc_email'] = bill_to.billing_cc_email

        field = self.fields['billing_address']
        field.label = _('Address')
        field.widget = forms.Textarea(
            attrs={'placeholder': _('Postal Address')})
        self.initial['billing_address'] = bill_to.billing_address


class ExternalBillingInfoForm(forms.ModelForm):
    """
    Form for external people and companies.
    """
    class Meta:
        model = enterprise_models.BillingInfo
        fields = ('name', 'billing_email', 'billing_address', )

    def __init__(self, is_company=False, client=None, *args, **kwargs):
        super(ExternalBillingInfoForm, self).__init__(*args, **kwargs)
        self.instance.is_company = is_company
        self.instance.client = client

        # field = self.fields['is_company']


class CollectionForm(forms.Form):
    """
    Form used to create/record payment for an invoice.
    """
    date_paid = forms.DateField(
        label=_('Paid On'), help_text='when paid', required=True)
    amount = forms.DecimalField(
        label=_('Amount'), help_text='amount', max_digits=16, decimal_places=2,
        required=True)
    received_from = forms.CharField(
        label=_('Received From'), help_text='who sent the payment',
        required=True)
    comment = forms.CharField(
        label=_('Comment'), help_text='comments, check number, wire info',
        required=False)
    deposit_to = forms.ModelChoiceField(
        label=_('Deposit to'),
        required=True,
        empty_label=_('Deposit to account'),
        queryset=financial_models.Account.objects.none())

    def __init__(self, instance, *args, **kwargs):
        self.invoice = instance
        super(CollectionForm, self).__init__(*args, **kwargs)
        field = self.fields['deposit_to']
        field.queryset = (
            self.invoice.billing_from.billing_object.accounts
            .filter(account_type=financial_models.Account.BANK_TYPE)
        )
        optgroup_choices(field, func=get_company_name)

        field = self.fields['date_paid']
        field.widget = forms.TextInput(attrs={'placeholder': _('Paid On')})

        field = self.fields['amount']
        field.widget = forms.TextInput(attrs={'placeholder': _('Amount')})

        field = self.fields['received_from']
        field.widget = forms.TextInput(
            attrs={'placeholder': _('Received From')})

        field = self.fields['comment']
        field.widget = forms.Textarea(attrs={
            'placeholder': _('Comments, check number, wire info, etc.')})

    def clean_amount(self):
        """
        Verify the amount is non-zero.
        """
        value = self.cleaned_data['amount']
        field = self.fields['amount']
        if not value and field.required:
            raise forms.ValidationError(field.error_messages['required'])
        return value

    def save(self):
        return self.invoice


class VoidInvoice(forms.Form):
    """
    Void an invoice form.
    """
    memo = forms.CharField(
        label=_('Memo'), help_text='Reason the invoice is being voided.',
        required=True,
        widget=forms.TextInput(attrs={'placeholder': _('Memo')}))
    void_and_copy = forms.BooleanField(
        label=_('Void and copy'),
        required=False)

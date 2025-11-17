from django import forms
from django.utils.translation import gettext_lazy as _

from aviation.apps.companies import models as company_models
from aviation.apps.account.models import Client
from aviation.apps.enterprise.models import Company, BillingInfo
from aviation.apps.extservices.models import ServiceAccount
from aviation.apps.financial import models
from aviation.apps.core.forms import SetDeleteFieldMixin

from aviation.apps.expenses.forms import get_active_profiles


class CompanyForm(forms.ModelForm, SetDeleteFieldMixin):
    name = forms.CharField(label=_('Name'))
    delete = forms.BooleanField(label=_('Delete'))

    class Meta:
        fields = ('name', 'active')
        model = Company

    def __init__(self, *args, **kwargs):
        super(CompanyForm, self).__init__(*args, **kwargs)

        field = self.fields['name']
        field.widget = forms.TextInput(
                attrs={'placeholder': _('Company Name')})

        if not self.instance.id:  # New Object
            del self.fields['active']
            del self.fields['delete']
        else:  # Editing an existing object
            field = self.fields['active']
            field.label = _('Active')
            field.required = False
            field.help_text = _("%(company)s can be associated with "
                "expenses or invoices.") % {"company": self.instance.name}
            self.initial['active'] = self.instance.active

            self.set_delete_field(
                help_text=_("Permanently remove %(company)s") % {
                    'company': self.instance.name})

    def clean_name(self):
        value = self.cleaned_data['name']
        if self.instance.name == value:
            return value

        if Company.objects.filter(client=self.instance.client)\
                  .filter(name__iexact=value):
            raise forms.ValidationError(_("A company with the same name "
                "already exists."))
        return value


class AccountForm(forms.ModelForm, SetDeleteFieldMixin):
    """ Form to create and edit accounts."""

    delete = forms.BooleanField(label=_('Delete'))

    ACCOUNT_CHOICE_TYPES = [
        ("", _('Account Type')),
        (models.Account.BANK_TYPE, _('Bank account')),
        (models.Account.CREDIT_CARD_TYPE, _('Credit card')),
    ]

    class Meta:
        model = models.Account
        exclude = ('groups', 'categories', 'company', 'client')

    def __init__(self, *args, **kwargs):
        super(AccountForm, self).__init__(*args, **kwargs)

        if not self.instance.id:  # New Object
            del self.fields['active']
            del self.fields['delete']
        else:  # Editing an existing object
            field = self.fields['active']
            field.label = _('Active')
            field.required = False
            field.help_text = _("%(account)s can be associated with "
                "journal entries.") % {"account": self.instance.title}
            self.initial['active'] = self.instance.active
            # Editing an existing object
            # fetch all service accounts associated with the
            # current Awarnys Account in context
            service_accounts = ServiceAccount.objects\
                    .filter(account=self.instance)

            if service_accounts.count():
                self.service_accounts = []
                # list of active profiles associated with
                # current client
                active_profiles = get_active_profiles(self.instance.client)

                # create profile field for each service account
                # to be added to service_accounts list on the form
                for counter, svc_account in enumerate(service_accounts):
                    profile_field = forms.ModelChoiceField(
                        label=_('Used By'),
                        required=False,
                        queryset=active_profiles,
                        widget=forms.Select(
                            attrs={'class':'chosen persist-state',
                               'data-placeholder':'Used By'})
                    )
                    # set existing service_account's profile
                    # if one exists
                    if svc_account.profile:
                        profile_field.initial = svc_account.profile.pk

                    field_name = 'service-account-{}-profile-{}'\
                        .format(self.instance.id, counter)
                    self.fields[field_name] = profile_field

                    # add indexed field to list of service_accounts fields
                    self.service_accounts.append({
                        'field_name': field_name,
                        'service_account': svc_account
                    })

            # can the object be deleted?
            self.set_delete_field(
                help_text=_('Permanently remove %(account)s' % {
                    'account': self.instance.title}))

        field = self.fields['account_type']
        field.choices = self.ACCOUNT_CHOICE_TYPES
        field.error_messages = {'required': 'Please select an Account Type'}

        field = self.fields['title']
        field.label = _('Name')
        field.widget = forms.TextInput(attrs={'placeholder': _('Name')})

        field = self.fields['description']
        field.widget = forms.Textarea(attrs={'placeholder': _('Description')})

        # Account.account_type cannot be changed for existing Accounts.
        if self.instance.id is not None:
            del self.fields['account_type']

        field = self.fields['parent']
        parent_queryset = self.instance.valid_parents()
        if not parent_queryset:
            del self.fields['parent']
        else:
            field.empty_label = _('Parent account (optional)')
            field.queryset = parent_queryset


    def clean_title(self):
        value = self.cleaned_data.get('title')
        reserved_titles = [company_models.DEFAULT_ACCOUNTS_PAYABLE_TITLE,
                           company_models.DEFAULT_ACCOUNTS_RECEIVABLE_TITLE,
                           models.managers.AccountManager.AUTO_EQUITY_NAME,
                           ]
        if value in reserved_titles:
            raise forms.ValidationError(_("Sorry, this account title is "
                "reserved."))
        return value

    def clean(self):
        cd = self.cleaned_data
        title = cd.get('title')
        account_type = cd.get('account_type') or self.instance.account_type
        cd['account_type'] = account_type
        parent = cd.get('parent')
        try:
            company = self.instance.company
        except Company.DoesNotExist:
            # If the Company has been deleted already in the CBV request
            # pipeline, it won't be here at this point
            return cd
        try:
            client = self.instance.client
        except Client.DoesNotExist:
            # In cases where the Company form fails to validate, we won't
            # have a valid instance to operate on. We just bail out here.
            return cd

        try:
            a = models.Account.objects.get(
                title=title,
                parent=parent,
                client=client,
                account_type=account_type,
                company=company)
        except models.Account.DoesNotExist:
            pass
        else:
            if not self.instance or \
               not self.instance.pk or \
               a.pk != self.instance.pk:
                type_str = a.get_account_type_display()
                raise forms.ValidationError(
                    _("This Account already exists:"
                       " type = '%(type_str)s', name = '%(title)s',"
                       " subaccount-of = '%(parent)s',"
                       " company = '%(company)s'" % {
                           'type_str': type_str,
                           'title': title,
                           'parent': parent,
                           'company': company
                       }))
        return cd



class BillingInfoForm(forms.ModelForm):
    """
    This form is used when creating/updating Companies and ClientProfiles
    """
    class Meta:
        model = BillingInfo
        fields = (
            'name', 'billing_email', 'billing_address',
            'remittance_email', 'remittance_address',
            'remittance_instructions', 'payment_terms')

    def __init__(self, client=None, is_company=False, *args, **kwargs):
        super(BillingInfoForm, self).__init__(*args, **kwargs)

        self.instance.client = client
        self.instance.is_company = is_company

        self.fields['payment_terms'].required = False

        field = self.fields['name']
        field.widget = forms.TextInput(attrs={'placeholder': _('Name')})
        field.required = False

        for field_name in ('billing_email', 'remittance_email'):
            field = self.fields.get(field_name)
            field.widget = forms.TextInput(attrs={
                'placeholder': _('Email Address')})
        for field_name in ('billing_address', 'remittance_address'):
            field = self.fields.get(field_name)
            field.widget = forms.Textarea(attrs={
                'placeholder': _('Postal Address')})
        field = self.fields.get('remittance_instructions')
        field.widget = forms.TextInput(attrs={
            'placeholder': _('Payment Instructions')})

    def clean_payment_terms(self):
        value = self.cleaned_data['payment_terms']

        if value == '':
            value = BillingInfo.RECEIPT

        return value


class AccountFormSet(forms.models.BaseInlineFormSet):
    """
    """
    def clean(self):
        for form in self.forms:
            if form.cleaned_data:
                if form.cleaned_data.get('DELETE') \
                   and not form.instance.can_delete:
                    raise forms.ValidationError('This account is in use and cannot be deleted')

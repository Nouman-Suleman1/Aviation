from django import forms
from django.utils.translation import gettext_lazy as _
from aviation.apps.financial.models import Account


class CategoryChoiceField(forms.ModelChoiceField):

    def label_from_instance(self, obj):
        return str(obj.full_title())

    def _custom_get_choices(self):
        return sorted(list(self._get_choices()), key=lambda x: x[1].lower())

    choices = property(_custom_get_choices, forms.ModelChoiceField._set_choices)


class CategoryForm(forms.ModelForm):
    TYPE_CHOICES = (
        # ("", _('Account Type')),
        (Account.INCOME_TYPE, _('Income')),
        (Account.EXPENSE_TYPE, _('Expense'))
    )

    account_type = forms.ChoiceField(widget=forms.RadioSelect(),
                                     choices=TYPE_CHOICES)
    parent = CategoryChoiceField(
        label=_('Parent category'),
        empty_label=_('- Parent Category (optional) -'),
        required=False,
        queryset=Account.objects.none(),
    )

    class Meta:
        model = Account
        exclude = ('client', 'company', 'groups')

    def __init__(self, client, *args, **kwargs):
        super(CategoryForm, self).__init__(*args, **kwargs)
        self.instance.client = client

        field = self.fields['title']
        field.label = _('Name')

        field = self.fields['title']
        field.widget = forms.TextInput(attrs={'placeholder': _('Name')})

        field = self.fields['parent']
        field.widget.attrs['class'] = 'chosen-no-search'
        queryset = (Account.objects \
                    .for_client(client).active().categories())
        if self.instance.pk:
            # Only allow parents of the same account_type.
            queryset = queryset.filter(account_type=self.instance.account_type)
            # No sense in a category being a sub category of itself
            # or one of it's descendants.
            descendants = self.instance.descendants(include_self=True)
            queryset = queryset.exclude(pk__in=[cat.pk for cat in descendants])
        field.queryset = queryset

        if not self.instance.pk:
            # New accounts are always active. Do not
            # allow new account set as "inactive".
            del self.fields['active']
            # Hide the parent field
            self.fields['parent'].widget = forms.HiddenInput()
        else:
            field = self.fields['active']
            field.label = _('Active')
            field.required = False
            field.help_text = _("%(account)s can be associated with "
                                "journal entries") % {'account': self.instance.title}
            self.initial['active'] = self.instance.active

            # Remove the account type field; account type cannot
            # be changed once the account is created.
            del self.fields['account_type']

        field = self.fields['categories']
        field = forms.ModelMultipleChoiceField(
            required=False,
            queryset=self.fields['categories'].queryset,
            widget=forms.SelectMultiple(),
        )
        self.fields['categories'].widget.attrs['class'] = 'chosen persist-state'

    def clean_account_type(self):
        value = self.cleaned_data.get('account_type')
        if value not in (Account.INCOME_TYPE, Account.EXPENSE_TYPE):
            raise forms.ValidationError(_('Choose a category type.'))
        return value

from django import forms
from django.utils.translation import gettext as _

from aviation.apps.enterprise import models as enterprise_models


class ExternalLesseeForm(forms.ModelForm):
    """
    Form used to edit external lessees (their billing details).
    """

    class Meta:
        model = enterprise_models.BillingInfo
        fields = ('name', 'billing_email', 'billing_address', 'is_company')
        widgets = {
            'is_company': forms.RadioSelect
        }

    def __init__(self, client=None, *args, **kwargs):
        self.client = client
        super(ExternalLesseeForm, self).__init__(*args, **kwargs)

        self.instance.client = self.client

        self.fields['name'].required = True
        self.fields['name'].widget = forms.TextInput(
            attrs={'placeholder': 'Name'})
        self.fields['billing_email'].required = True
        self.fields['billing_email'].widget = forms.TextInput(
            attrs={'placeholder': 'Email Address'})
        self.fields['billing_address'].widget = forms.Textarea(
            attrs={'placeholder': 'Postal Address'})

        self.fields['is_company'].widget.choices = (
            (False, _('Individual')),
            (True, _('Company')),
        )

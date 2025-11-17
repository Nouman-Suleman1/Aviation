from django import forms
from django.utils.translation import gettext_lazy as _

from aviation.apps.expenses.models import Payee


class RenameForm(forms.Form):
    """
    Form used to submit an expense.
    """
    name = forms.CharField(
        required=True,
        widget=forms.TextInput(attrs={'placeholder': 'New Payee Name',
                                      'name': "new-name"}))
    payees = forms.ModelMultipleChoiceField(
        label=_('Payees'),
        required=False,
        queryset=Payee.objects.none(),
    )

    def __init__(self, *args, client=None, **kwargs):  # Change here
        super(RenameForm, self).__init__(*args, **kwargs)
        field = self.fields['payees']
        field.queryset = Payee.objects.for_client(client)

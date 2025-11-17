from django import forms
from django.utils.translation import gettext_lazy as _

from aviation.apps.account import models as account_models


class DashboardUserForm(forms.Form):
    """
    Form to allow admins to switch to and view users todos
    for the dashboard only.

    """

    profiles = forms.ModelChoiceField(
        label=_('View Dashboard As'),
        required=False,
        empty_label=_('-- Select User--'),
        queryset=account_models.ClientProfile.objects.none()
    )

    def __init__(self, *args, **kwargs):
        self.request = kwargs.pop('request')
        initial = kwargs.pop('initial')
        super(DashboardUserForm, self).__init__(*args, **kwargs)

        qs = (account_models.ClientProfile.objects
            .for_client(self.request.awarnys_client)
            .select_related('user', 'user__identity')
            .active_only()
            .extra(select={
                'lower_first': 'lower("client_clientprofile"."first_name")',
                'lower_last': 'lower("client_clientprofile"."last_name")'
            })
            .order_by('lower_first', 'lower_last'))

        profiles = self.fields['profiles']
        profiles.queryset = qs
        profiles.initial = initial

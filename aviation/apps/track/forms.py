#!/usr/bin/env python
from django import forms
from django.http import QueryDict
from django.utils.translation import gettext_lazy as _

from aviation.apps.account import models as client_models
from aviation.apps.track import models

# pylint: disable=E1102


class FilterForm(forms.Form):
    """
    Filter search form.
    """
    search = forms.CharField(required=False)
    date_type = forms.ChoiceField(
        required=False,
        choices=(
            ('added', _('Added')),
            ('purchase', _('Purchase')),
            ('sale', _('Sale')),
            ('start', _('Start')),
            ('end', _('End')),
        ),
        widget=forms.Select(attrs={'class': 'date-type'}),
    )
    date_range_start = forms.DateField(required=False)
    date_range_end = forms.DateField(required=False)
    location = forms.CharField(required=False)
    non_client_passengers = forms.CharField(required=False)

    def __init__(self, data=None, *args, **kwargs):
        if isinstance(data, QueryDict):
            if not data._mutable:
                data = data.copy()
        super(FilterForm, self).__init__(data=data, *args, **kwargs)
        self.fields['category'] = forms.ModelMultipleChoiceField(
            queryset=models.Category.objects.all(),
            required=False,
        )
        active_profiles = client_models.ClientProfile.objects.filter(
            active=True)
        self.fields['pilots'] = forms.ModelMultipleChoiceField(
            queryset=active_profiles,
            required=False,
        )
        self.fields['passengers'] = forms.ModelMultipleChoiceField(
            queryset=active_profiles,
            required=False,
        )


class TrackedObjectForm(forms.ModelForm):
    """
    Base Tracked Object form.

    Depending on the fields marked on the specific category,
    the form will dynamically add/remove fields.
    """

    class Meta:
        """
        set up the model to use as well as fields.

        Fields are dynamic, so they are altered in the __init__ method.
        """
        model = models.TrackedObject
        fields = '__all__'

    def __init__(self, client, category=None, *args, **kwargs):
        super(TrackedObjectForm, self).__init__(*args, **kwargs)

        self.instance.client = client
        self.instance.category = category

        fields = self.instance.category.get_fields()
        for optional_field in models.TRACKED_OBJECT_FIELDS:
            if optional_field not in fields:
                del self.fields[optional_field]


class TrackedObjectFormSet(forms.models.BaseInlineFormSet):
    """
    This FormSet assumes that it is passed an instance with a category
    attribute. It uses this as a keyword argument when constructing the
    children forms.
    """

    def __init__(self, *args, **kwargs):
        self.category = kwargs.pop('category')
        self.client = kwargs.pop('client')
        super(TrackedObjectFormSet, self).__init__(*args, **kwargs)

    def _construct_form(self, i, **kwargs):
        kwargs.setdefault('category', self.category)
        kwargs.setdefault('client', self.client)
        return super(TrackedObjectFormSet, self)._construct_form(i, **kwargs)

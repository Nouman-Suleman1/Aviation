"""
LocationForm

Gives the ability to add a custom location only available to the
current logged in client.
"""
from django import forms
from django.db.models.query import Q
from aviation.apps.location.models import Location, Region


def location_qs(request):
    """
    Location queryset helper function
    """
    qs = Location.objects.select_related('municipality',
                                         'region',
                                         'region__country')
    qs = qs.filter(Q(client__isnull=True) | Q(client=request.awarnys_client))
    return qs


def mk_search_field(*members):
    """
    Make search fields helper method.

    Populates the `search_field` column in the Location model.
    """
    sfs = ' '.join(members)
    sfs = set(sf.strip().lower() for sf in sfs.split() if sf.strip())
    return ' '.join(sfs)


class LocationForm(forms.ModelForm):
    """
    Location form.
    """
    class Meta:
        """ Meta class. """
        model = Location
        fields = ('name', 'municipality', 'region', 'gps',
                  'main_code', 'other_codes', 'location_type')

    def __init__(self, *args, **kwargs):
        client = kwargs.pop('client')
        super(LocationForm, self).__init__(*args, **kwargs)
        self.instance.client = client
        self.instance.source = Location.SOURCE_CUSTOM

        # Doing prefetch related lowers queries from ~2500 to 22
        field = self.fields['region']
        field.queryset = Region.objects.select_related('country')

        # MUNICIPALITY_TYPE
        field = self.fields['municipality']
        field.queryset = Location.objects\
            .filter(client=None)\
            .filter(location_type=Location.MUNICIPALITY_TYPE)

    def save(self, commit=True, *args, **kwargs):
        self.instance.search_field = mk_search_field(
            self.instance.name, self.instance.region.name)
        return super(LocationForm, self).save(commit=commit, *args, **kwargs)

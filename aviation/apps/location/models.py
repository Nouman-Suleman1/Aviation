""" Location models. """
from django.db import models
from django.utils.translation import gettext_lazy as _

from aviation.apps.account.models import Client


class Country(models.Model):
    class Meta:
        app_label = 'location'

    """
    Country model
    """
    code = models.CharField(_('Code'),
                            max_length=10, unique=True, db_index=True)
    name = models.CharField(_('Name'),
                            max_length=255, unique=True, db_index=True)

    def __unicode__(self):
        return '%s - %s' % (self.code, self.name)

    def __str__(self):
        return '%s - %s' % (self.code, self.name)


class Region(models.Model):
    class Meta:
        app_label = 'location'

    """
    Region model
    """
    code = models.CharField(_('Code'),
                            max_length=10, unique=True, db_index=True)
    local_code = models.CharField(_('Local code'),
                                  max_length=10, db_index=True)
    name = models.CharField(_('Name'),
                            max_length=255, db_index=True)
    country = models.ForeignKey(Country, on_delete=models.PROTECT)
    continent = models.CharField(_('Continent'),
                                 max_length=5, db_index=True)

    def __unicode__(self):
        return '%s - %s (%s)' % (self.code, self.name, self.country.name)

    def __str__(self):
        return '%s - %s (%s)' % (self.code, self.name, self.country.name)

    def verbose_name(self):
        """
        Verbose name of a Region. When calling this, it's a good idea
        to use `select_related` to cut down on number of queries.
        """
        return "%s, %s" % (self.name, self.country.name)


class LocationManager(models.Manager):
    """
    Location Model Manager
    """

    def for_client(self, client):
        """
        Return a QuerySet containing objects associated with a specified
        Client, or with no specific client.
        """
        assert isinstance(client, Client)
        return self.filter(models.Q(client=client) | models.Q(client=None))


class Location(models.Model):
    class Meta:
        app_label = 'location'

    """
    Location Model
    """
    client = models.ForeignKey(Client, blank=True, null=True, on_delete=models.PROTECT)

    name = models.CharField(_('Name'), max_length=255, db_index=True)
    municipality = models.ForeignKey('self', blank=True, null=True, related_name='sublocations', on_delete=models.PROTECT)
    region = models.ForeignKey(Region, null=True, blank=True, on_delete=models.PROTECT)

    gps = models.CharField(_('GPS coordinates'), max_length=100, blank=True, null=True)

    # Consider this as the primary key with respect to the particular source.
    main_code = models.CharField(_('Main code'), max_length=100, db_index=True)
    other_codes = models.CharField(_('Other codes'), max_length=255, blank=True, null=True)

    tooltip = models.TextField(blank=True)

    MUNICIPALITY_TYPE = 1
    AIRPORT_TYPE = 2
    SEAPORT_TYPE = 3
    RAILROAD_TYPE = 4
    HELIPORT_TYPE = 5
    CLOSED_TYPE = 6
    UNSPECIFIED_TYPE = 100
    TYPE_CHOICES = (
        (MUNICIPALITY_TYPE, _('Municipality')),
        (AIRPORT_TYPE, _('Airport')),
        (SEAPORT_TYPE, _('Seaport')),
        (RAILROAD_TYPE, _('Railroad station')),
        (HELIPORT_TYPE, _('Heliport')),
        (CLOSED_TYPE, _('Closed')),
        (UNSPECIFIED_TYPE, _('Unspecified location type')),
    )
    location_type = models.SmallIntegerField(_('Location type'),
                                             choices=TYPE_CHOICES, db_index=True)

    SOURCE_CUSTOM = 1
    SOURCE_OURAIRPORTS = 2
    SOURCE_CHOICES = (
        (SOURCE_CUSTOM, _('Custom entry')),
        (SOURCE_OURAIRPORTS, _('ourairports.com')),
    )
    source = models.SmallIntegerField(_('Source'),
                                      choices=SOURCE_CHOICES, db_index=True)

    search_field = models.TextField(_('Search field'), db_index=True)

    objects = LocationManager()

    def __unicode__(self):
        return self.name

    def __str__(self):
        return self.name

    def verbose_name(self):
        """
        Verbose name of the location instance.
        """
        if self.location_type == Location.MUNICIPALITY_TYPE:
            if self.region.country.code == 'US':
                country = 'US'
            else:
                country = self.region.country.name

            return ', '.join((self.name, self.region.name, country))
        else:
            name = self.name
            codes = ', '.join(c for c in (
                self.main_code, self.other_codes) if c)
            if codes:
                name += ' [{0}]'.format(codes)
            return name

    def short_name(self):
        """
        short name of the location instance.
        """
        if self.location_type == Location.AIRPORT_TYPE:
            return self.main_code  # ICAO code
        else:
            return '{0}, {1}'.format(self.name, self.region.local_code)

    def serialize(self):
        return {
            'id': self.pk,
            'name': self.verbose_name(),
            'main_code': self.main_code or '',
        }

"""
    Airports row:
    {'continent': 'NA',
     'elevation_ft': '3110',
     'gps_code': '00XS',
     'home_link': '',
     'iata_code': '',
     'id': '6575',
     'ident': '00XS',
     'iso_country': 'US',
     'iso_region': 'US-TX',
     'keywords': '',
     'latitude_deg': '33.0334014892578',
     'local_code': '00XS',
     'longitude_deg': '-101.93399810791',
     'municipality': "O'Donnell",
     'name': 'L P Askew Farms Airport',
     'scheduled_service': 'no',
     'type': 'small_airport',
     'wikipedia_link': ''}

    Values left out of the input airports data:
     'type': 'small_airport',
     'wikipedia_link': ''}
"""

import sys
import csv
from django.core.management.base import BaseCommand, CommandError
from aviation.apps.location.models import Country, Region, Location
from aviation.apps.location.forms import mk_search_field


OTHER_CODE_KEYS = ('iata_code', 'gps_code', 'local_code')


class Command(BaseCommand):
    """
    Populate locations from csv files.
    """

    help = "Update the Location models data with the outairports database. " \
           "See http://www.ourairports.com/data/"

    def add_arguments(self, parser):
        parser.add_argument('airports_csv', nargs='+', type=str)
        parser.add_argument('regions_csv', nargs='+', type=str)
        parser.add_argument('countries_csv', nargs='+', type=str)

    # pylint: disable=R0201
    def get_csv_rows(self, csv_filename):
        """ Get csv rows."""
        reader = csv.reader(open(csv_filename))
        header = next(reader)
        for row in reader:
            row = (cell for cell in row)
            yield dict(list(zip(header, row)))

    def handle(self, *args, **options):  # @UnusedVariable
        """
        Called by django to execute the command
        """
        try:
            airports_csv = options['airports_csv'][0]
            regions_csv = options['regions_csv'][0]
            countries_csv = options['countries_csv'][0]
        except:
            raise CommandError(
                "Arguments: airports.csv regions.csv countries.csv")

        new_countries = dict((row['code'], row['name'])
                         for row in self.get_csv_rows(countries_csv))
        new_regions = dict((row.pop('code'), row)
                       for row in self.get_csv_rows(regions_csv))

        db_countries = dict((c.code, c) for c in Country.objects.all())
        db_regions = dict((r.code, r) for r in Region.objects.all())
        db_munic = dict(((m.name, m.region_id), m)
                            for m in Location.objects.filter(
                                client=None,
                                location_type=Location.MUNICIPALITY_TYPE,
                                source=Location.SOURCE_OURAIRPORTS))

        for idx, airport in enumerate(self.get_csv_rows(airports_csv)):
            region_code = airport['iso_region']
            region_dict = new_regions[region_code]
            local_code = region_dict['local_code']
            country_code = region_dict['iso_country']

            country = db_countries.get(country_code)
            if country is None:
                country = Country.objects.get_or_create(
                              code=country_code,
                              name=new_countries[country_code])[0]
                db_countries[country_code] = country

            region = db_regions.get(region_code)
            region_name = region_dict['name']
            continent = region_dict['continent']
            if region is None:
                region = Region.objects.get_or_create(
                    code=region_code,
                    local_code=local_code,
                    defaults={
                        'name': region_name,
                        'country': country,
                        'continent': continent})[0]
                db_regions[region_code] = region

            if region.name != region_name or \
               region.country != country or \
               region.continent != continent:

                region.name = region_name
                region.country = country
                region.continent = continent
                region.save()

            munic_name = airport['municipality']

            munic = db_munic.get((munic_name, region.id))
            if munic is None:
                munic = Location.objects.get_or_create(
                            client=None,
                            name=munic_name,
                            region=region,
                            location_type=Location.MUNICIPALITY_TYPE,
                            source=Location.SOURCE_OURAIRPORTS,
                            defaults={
                                'search_field': mk_search_field(
                                    munic_name,
                                    region.name)})[0]
                db_munic[(munic.name, region.id)] = munic

            other_codes = set(
                airport[k] for k in OTHER_CODE_KEYS if airport[k])
            main_code = airport['ident']  # ICAO code

            if main_code in other_codes:
                other_codes.remove(main_code)

            airport_name = airport['name']
            
            if airport['type'] == "heliport":
                locationtype = Location.HELIPORT_TYPE
            elif airport['type'] == "closed":
                locationtype = Location.CLOSED_TYPE
            else:
                locationtype = Location.AIRPORT_TYPE
                

            data = {
                'other_codes': ', '.join(other_codes),
                'name': airport_name,
                'municipality': munic,
                'region': region,
                'location_type': locationtype,
                'gps': '%(latitude_deg)s,%(longitude_deg)s,%(elevation_ft)s' % airport,
                'search_field': mk_search_field(main_code,
                                                ' '.join(other_codes),
                                                airport_name,
                                                munic_name,
                                                region.name)
            }

            location, created = Location.objects.get_or_create(
                client=None,
                main_code=main_code,
                source=Location.SOURCE_OURAIRPORTS,
                defaults=data)

            # Lets patch deviating values.
            if not created:
                change = False
                for k in data:
                    if getattr(location, k) != data[k]:
                        setattr(location, k, data[k])
                        change = True
                if change:
                    location.save()

            if not idx % 100:
                print('\rProcessed ', idx, end=' ')
                sys.stdout.flush()
        print()

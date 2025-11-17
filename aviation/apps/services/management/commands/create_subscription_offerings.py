import os
import json
import decimal

from django.core.management.base import NoArgsCommand

from aviation.apps.services.models import ServiceLevel
from aviation.apps.track.models import CategoryGroup


class Command(NoArgsCommand):

    def handle_noargs(self, **kwargs):

        import aviation.apps.services
        fixture_path = os.path.join(
            os.path.dirname(aviation.apps.services.__file__),
            'fixtures', 'test_levels.json'
        )
        fixture_data = json.load(open(fixture_path))

        service_levels = [obj for obj in fixture_data if obj['model'] == 'services.servicelevel']
        category_group_map = dict([(cg.name, cg) for cg in CategoryGroup.objects.all()])

        service_level_map = {}
        for service_level_data in service_levels:
            print("Adding ServiceLevel for ", service_level_data['fields']['name'])
            service_level_data['fields']['vertical'] = category_group_map[service_level_data['fields']['vertical']]
            service_level = ServiceLevel.objects.create(**service_level_data['fields'])
            service_level_map[service_level_data['pk']] = service_level

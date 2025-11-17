import json
import os
from django.core.management.base import NoArgsCommand
from aviation.apps.track.models import Category


class Command(NoArgsCommand):

    def handle_noargs(self, **kwargs):
        import aviation.apps.track
        category_file_path = os.path.join(
            os.path.dirname(aviation.apps.track.__file__),
            'fixtures', 'category.json'
        )
        category_defaults = json.load(open(category_file_path))
        for category in category_defaults:
            print("Creating %s" % category['name'])
            Category.objects.create(**category)


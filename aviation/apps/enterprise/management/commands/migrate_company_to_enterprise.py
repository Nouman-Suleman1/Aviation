import fnmatch
import os

from django.conf import settings
from django.contrib.contenttypes.models import ContentType
from django.core.management import call_command
from django.core.management.base import NoArgsCommand
from south.models import MigrationHistory


class Command(NoArgsCommand):
    help = "Adjust ContentType for models that were formerly in aviation.companies"

    def handle_noargs(self, **options):
        # update app_label for django_content_type entries for "company" and "billinginfo".
        # app_label "companies" should be "enterprise".
        print("Adjusting ContentType app_label for Company to 'enterprise'")
        ct = ContentType.objects.get(name='company')
        ct.app_label = 'enterprise'
        ct.save()
        print("Adjusting ContentType app_label for BillingInfo to 'enterprise'")
        ct = ContentType.objects.get(name='billing info')
        ct.app_label = 'enterprise'
        ct.save()

        # Remove South migrations corresponding to old app_label
        print("Clearing out South history for app 'companies'")
        MigrationHistory.objects.filter(app_name='companies').delete()

        # remove all .pyc

        def remove_pyc(dir):
            for root, dirnames, filenames in os.walk(dir):
              for filename in fnmatch.filter(filenames, '*.pyc'):
                  os.remove(os.path.join(root, filename))

        print("Removing all .pyc files for aviation (%s)" % settings.PROJECT_DIR)
        remove_pyc(settings.PROJECT_DIR)

        import awarnys
        dirname = os.path.dirname(aviation.__file__)
        print("Removing all .pyc files for awarnys (%s)" % dirname)
        remove_pyc(dirname)

        # Finally, bring schema and migrations up-to-date
        call_command('syncdb')
        call_command('migrate', 'enterprise', '0001', fake=True)
        call_command('migrate', merge=True, delete_ghost_migrations=True)

import os
import json
from optparse import make_option

from django.core.management.base import LabelCommand

from aviation.apps.account import models as account_models
from aviation.apps.financial import models as financial_models


class Command(LabelCommand):
    help = "Add default categories to Client."
    args = '<client-slug client-slug ...>'
    label = 'client slug'
    option_list = LabelCommand.option_list + (
        make_option(
            '--save', action='store_true',
            help="Save changes to database."),
        make_option(
            '--verbose', action='store_true',
            help="Display information about added categories."),
    )

    def handle_label(self, label, save, verbose, **options):
        try:
            client = account_models.Client.objects.get(slug=label)
            self.create_categories(client, save, verbose)
        except Exception:
            if 0:
                import pdb
                pdb.post_mortem()
            else:
                raise

    def create_categories(self, client, save, verbose):
        import aviation.apps.client

        fixture_path = os.path.join(
            os.path.dirname(aviation.apps.client.__file__),
            'fixtures', 'default_categories.json'
        )

        with open(fixture_path) as f:
            fixture_data = json.load(f)

        categories = [obj for obj in fixture_data]
        for category_data in categories:
            if verbose:
                print("client \"{}\": Adding category [{}] {}".format(
                    client.slug,
                    category_data['fields']['account_type'],
                    category_data['fields']['title']))
            if save:
                category_data['fields']['client'] = client
                financial_models.Account.objects.create(**category_data['fields'])

        if verbose and not save:
            print("New categories for {} not saved to database. Use --save option.".format(client.slug))
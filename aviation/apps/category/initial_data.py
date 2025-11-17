import json
import os

from django.conf import settings
from aviation.apps.financial.models import Account
from aviation.apps.track.models import Category


def dump_categories():
    obj = Account.objects.none()
    client_model = obj.model._meta.get_field('client').related_model
    client = client_model.objects.filter(name__icontains='jerry')[0]
    accounts = Account.objects.filter(client=client, active=True, company=None)

    json_data = []

    def get_categories(acc):
         cats = acc.categories.all()
         return [cat.slug for cat in cats]

    for acc in accounts:
         client = str(client)
         company = None
         parent = None
         if acc.company:
             company = acc.company.slug
         if acc.parent:
            parent = acc.parent.title

         data = {
             'title': acc.title,
             'type': acc.account_type,
             'client': client,
             'company': company,
             'parent': parent,
             'categories': get_categories(acc),
             'description': acc.description
         }
         json_data.append(data)

    with open('/tmp/default_categories.json', 'w+') as data_file:
        json.dump(json_data, data_file, indent=4)


def load_categories(new_client=None, client_slug=None):
    if client_slug:
        obj = Account.objects.none()
        client_model = obj.model._meta.get_field('client').related_model
        client = client_model.objects.filter(slug=client_slug)[0]
        new_client = client
    
    file_path  = os.path.join(settings.PROJECT_DIR, 'apps/category/default_categories.json')
    with open(file_path, 'r') as data_file:
        data = json.load(data_file)

        for record in data:
            record['client'] = new_client
            record['account_type'] = record.pop('type')
            categories = record.pop('categories')
            parent = record.pop('parent')
            try:
                Account.objects.filter(**record)[0]
                print(record)
            except IndexError:

                if parent:
                    try:
                        record['parent'] = Account.objects.filter(title=parent)[0]
                    except IndexError:
                        pass

                acc = Account.objects.create(**record)

                for cat in categories:
                    cat_obj  = Category.objects.get(slug=cat)
                    acc.categories.add(cat_obj)

            

    

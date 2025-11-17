"""
This module contains a utility function to build optgroups from a form field.
"""


def optgroup_choices(field, func):
    """
    Build optgroup choices for a ``ModelChoiceField``, setting them as choices
    on the field.

    :param field: The form field to change to optgroup choices
    :param func: A function to calculate the titles of the optgroups. It should
        accept a model and return a string value.
    """
    grouped_choices = {}
    choices = []
    if field.empty_label:
        choices.append(('', field.empty_label))
    for account in field.queryset:
        choice = (account.pk, account)
        optgroup = func(account)
        if optgroup:
            grouped_choices.setdefault(optgroup, []).append(choice)
        else:
            choices.append(choice)
    choices.extend(sorted(grouped_choices.items()))
    # Updating choices on a ModelChoiceField hard-codes them to that rather
    # than using the queryset.
    field.choices = choices


def optgroup_choices_from_json(field, json_choices):
    """
    Build optgroup choices for a ``ModelChoiceField``, setting them as choices
    on the field.

    :param field: The form field to change to optgroup choices
    :param json_choices: A list containing optgroup dictionaries:
        [
            {'name': <optgroup title>,
             'items': [
                          {'id': <acct pk>,
                          'title': <acct title>
                          },
                          ...
                      ]
            },
          ...
        ]
    """
    grouped_choices = {}
    choices = []
    if field.empty_label:
        choices.append(('', field.empty_label))

    for optgroup in json_choices:
        grouped_choices.setdefault(optgroup['name'], [])
        for choice in optgroup['items']:
            choice = (choice['id'], choice['title'])
            grouped_choices[optgroup['name']].append(choice)

    choices.extend(list(grouped_choices.items()))
    # Updating choices on a ModelChoiceField hard-codes them to that rather
    # than using the queryset.
    field.choices = choices

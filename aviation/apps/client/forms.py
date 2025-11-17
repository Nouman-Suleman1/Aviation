#!/usr/bin/env python
# pylint: disable=E1102

from django.utils.translation import gettext_lazy as _

from aviation.apps.account import models
from aviation.apps.enterprise import models as enterprise_models


class InvoiceeChoicesMixin(object):
    def __init__(self, *args, **kwargs):
        super(InvoiceeChoicesMixin, self).__init__(*args, **kwargs)

        self.to_choices = [
            ['', _('Invoicee')],
            [_('Companies'), []],
            [_('Users'), []]
        ]

    def get_choices(self, qs, choices=[], filter_active=False):
        """
        Set optgroup choices consisting of Companies and ClientProfiles.
        """

        qs = qs.prefetch_related('billing_object')

        for info in qs:
            if type(info.billing_object) == enterprise_models.Company or \
               info.is_company:

                if not info.billing_object or\
                   not filter_active or\
                   info.billing_object.active:
                    choices[1][1].append([info.pk, info.name])
            else:

                if not type(info.billing_object) == models.ClientProfile or\
                   not filter_active or\
                   info.billing_object.active:
                    if not info.name:
                        print(qs)
                        print("Found a billing object without a name ====> {}".format(info))
                    else:
                        choices[2][1].append([info.pk, info.name])

        # remove optgroups if no items in the group
        # careful to remove optgroups in reverse order!
        if len(choices[2][1]) == 0:
            del choices[2]
        if len(choices[1][1]) == 0:
            del choices[1]

        return choices
from itertools import chain

from django.contrib.contenttypes.models import ContentType
from django.db import models

from aviation.apps.account.models import Client
from aviation.apps.utils.db import CustomQuerySetMixin, ActiveFilterMixin


class CompanyQuerySet(models.query.QuerySet, ActiveFilterMixin):
    """
    A queryset for the Company model.
    """

    def for_client(self, client):
        assert isinstance(client, Client)
        return self.filter(client=client)


class CompanyManager(CustomQuerySetMixin, models.Manager):
    """
    A manager for the Company model.
    """
    query_set_class = CompanyQuerySet


class BillingInfoQuerySet(models.query.QuerySet, ActiveFilterMixin):
    """
    A queryset for the BillingInfo model.
    """

    def for_client(self, client):
        """
        Limit the billing info list to those that belong to a specific client.
        """
        from aviation.apps.account.models import Client
        assert isinstance(client, Client)
        return self.filter(client=client)

    def external_only(self):
        """
        Limit the billing info list to those which are external (i.e. don't
        have a billing object).
        """
        return self.filter(content_type=None)

    def invoicees(self):
        """
        Limit the billing info list to those which have some invoicee detail
        filled in (or are external, since those should only be invoicees.
        """
        return self.filter(
            models.Q(content_type=None) |
            ~(models.Q(billing_email='') & models.Q(billing_address=''))
        )

    def get_for_object(self, obj):
        """
        Get the BillingInfo linked to an object.
        """
        return self.get(
            content_type=ContentType.objects.get_for_model(obj),
            object_id=obj.pk)

    def active_for_client(self, client, include=[]):
        """
        Return queryset of active BillingInfo objects for
        specified client, including any objects whose PK is
        in `include` regardless of active status as long as
        they are part of the same client.

        Requires an existing .for_client() method.
        """
        from aviation.apps.account.models import Client
        assert isinstance(client, Client)

        from aviation.apps.account.models import ClientProfile
        from aviation.apps.account.utils import get_company_model

        active_companies = get_company_model().objects.active_for_client(client)
        active_company_billinginfo_ids = list(set(list(
            chain(*
                [
                    [bi.pk for bi in company.billing.all()]
                    for company in active_companies
                ]
            )
        )))

        active_profiles = ClientProfile.objects.active_for_client(client)
        active_profile_billinginfo_ids = list(set(list(
            chain(*
                [
                    [bi.pk for bi in profile.billing.all()]
                    for profile in active_profiles
                ]
            )
        )))

        queryset = self.for_client( client)
        q_args = models.Q(pk__in=active_company_billinginfo_ids)
        q_args |= models.Q(pk__in=active_profile_billinginfo_ids)
        q_args |= models.Q(pk__in=include)
        q_args |= models.Q(object_id=None)
        return queryset.filter(q_args)


class BillingInfoManager(CustomQuerySetMixin, models.Manager):
    """
    A manager for the BillingInfo model.
    """
    query_set_class = BillingInfoQuerySet

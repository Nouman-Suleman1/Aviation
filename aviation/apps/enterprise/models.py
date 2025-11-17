from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.fields import GenericRelation
from django.contrib.contenttypes.models import ContentType
from django.urls import reverse
from django.db import models
from django.utils.translation import gettext_lazy as _

from aviation.apps.account import models as account_models
from aviation.apps.core.utils import info
from aviation.apps.enterprise import managers


class AbstractPaymentTerms(models.Model):
    """
    Default payment terms.
    """
    RECEIPT = 0
    NET_15 = 1
    NET_30 = 2
    NET_45 = 3
    NET_60 = 4
    SELECT_DATE = 5

    PAYMENT_TERMS_CHOICES = (
        (RECEIPT, _('Upon receipt')),
        (NET_15, _('Net 15')),
        (NET_30, _('Net 30')),
        (NET_45, _('Net 45')),
        (NET_60, _('Net 60')),
        (SELECT_DATE, _('Select date'))
    )

    PAYMENT_TERMS_DAYS = {
        RECEIPT: 0,
        NET_15: 15,
        NET_30: 30,
        NET_45: 45,
        NET_60: 60,
    }

    payment_terms = models.IntegerField(
        _('payment terms'), choices=PAYMENT_TERMS_CHOICES, default=RECEIPT)

    class Meta:
        abstract = True


class AbstractBillingInfo(AbstractPaymentTerms):
    """
    Abstract model class to add payment terms and billing
    information to other models.
    """
    billing_email = models.EmailField(
        _('billing email'), max_length=150, blank=True)
    billing_cc_email = models.EmailField(
        _('billing CC email'), max_length=150, blank=True)
    billing_address = models.TextField(_('billing address'), blank=True)
    remittance_email = models.EmailField(
        _('remittance email'), max_length=150, blank=True)
    remittance_address = models.TextField(_('remittance'), blank=True)
    remittance_instructions = models.TextField(_('instructions'), blank=True)
    signature = models.TextField(_('signature'), blank=True)

    class Meta:
        abstract = True


class BillingInfo(AbstractBillingInfo):
    """
    BillingInfo Model
    """
    name = models.CharField(max_length=100)
    client = models.ForeignKey('account.Client', on_delete=models.PROTECT)
    content_type = models.ForeignKey(
        ContentType, related_name='billing_info', null=True, on_delete=models.PROTECT)
    object_id = models.PositiveIntegerField(null=True)
    billing_object = GenericForeignKey('content_type', 'object_id')
    # This is used for external invoicees.
    is_company = models.BooleanField(_('is company'), default=False)

    objects = managers.BillingInfoQuerySet().as_manager()

    class Meta:
        app_label = 'enterprise'
        ordering = ('name',)
        db_table = 'invoices_billinginfo'

    def __unicode__(self):
        """
        Use the name, falling back to the billing object unicode.
        """
        return self.name or str(info(self.billing_object))

    def __str__(self):
        """
        Use the name, falling back to the billing object unicode.
        """
        return self.name or str(info(self.billing_object))

    def edit_url(self):
        """
        For billing objects which have an edit url, use that. Falls back to
        using the lessee edit url.
        """
        if self.billing_object:
            billing_info = info(self.billing_object)
            if hasattr(billing_info, 'edit_url'):
                return billing_info.edit_url()
        return reverse('lessee-edit', kwargs={'pk': self.pk})

    def billing_type(self):
        if not self.billing_object:
            # this is a stand alone person or company
            billing_type = 'company' if self.is_company else 'person'
        else:
            if isinstance(self.billing_object, account_models.ClientProfile):
                billing_type = 'person'
            else:
                billing_type = 'company'
        return billing_type

    def serialize(self):
        return {
            'id': self.pk,
            'name': str(self),
            'type': self.billing_type(),
        }


class Company(models.Model):
    client = models.ForeignKey(account_models.Client, related_name='companies', on_delete=models.PROTECT)
    name = models.CharField(_('Name'), max_length=100)
    active = models.BooleanField(_('Active'), default=True)

    billing = GenericRelation(BillingInfo)

    objects = managers.CompanyManager()

    class Meta:
        app_label = 'enterprise'
        verbose_name_plural = 'companies'
        db_table = 'client_company'

    def __unicode__(self):
        return self.name

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('companies-list', args=[])

    def get_edit_url(self):
        return reverse('companies-edit-company', args=[self.pk])

    @property
    def can_delete(self):
        """
        If a Company has a tracked object, or line item
        associated with it, it can not be deleted.
        """
        from aviation.apps.financial.models import LineItem
        from aviation.apps.track.models import TrackedObject

        if TrackedObject.objects.filter(client=self.client)\
                .filter(owner=self).exists():
            return False

        ct = ContentType.objects.get_for_model(self)

        if LineItem.objects.filter(
                invoicee__content_type=ct,
                invoicee__object_id=self.pk).exists():
            return False

        return True

    def serialize(self):
        return {
            'id': self.id,
            'name': self.name,
        }

from django.utils.translation import gettext_lazy as _
from django.db import models
from timezone_field import TimeZoneField


class ProfileBase(models.Model):
    phone = models.CharField(max_length=100, blank=True, null=True)
    timezone = TimeZoneField(blank=True, null=True, default=None)

    class Meta:
        abstract = True


class SystemComment(object):
    """
    Tuples which define a comment index and comment string for
    system-generated directed discussions.
    """
    COMPANY_PAYING_MISSING = (0, _("Pending review: Company Paying is missing"))
    TRANSACTION_PENDING_REVIEW = (1, _("Please review and post"))
    BILL_PAYMENT_DUE = (2, _("Bill payment due soon"))
    SEND_INVOICE = (3, _("Invoice needs to be sent"))
    INVOICE_PAYMENT_LATE = (4, _("Invoice payment is late"))
    EXECUTIVE_REVIEW_REQUESTED = (5, _("Executive review requested"))

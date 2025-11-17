from django.contrib.contenttypes.fields import GenericRelation
from django.core.exceptions import ObjectDoesNotExist
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from aviation.apps.expenses import managers
from aviation.apps.account import models as account_models
from aviation.apps.collaborate import models as collaborate_models
from aviation.apps.core import utils as core_utils
from aviation.apps.financial import models as financial_models

import logging

logger = logging.getLogger(__name__)


class Expense(collaborate_models.Collaboration):
    """
    Model for expenses (paid and unpaid).

    Unpaid expenses are also known as "bills".
    """

    client = models.ForeignKey(account_models.Client,
                               related_name='%(class)ss', on_delete=models.PROTECT)
    transaction = models.ForeignKey(financial_models.Transaction,
                                    related_name='transaction_expense', on_delete=models.PROTECT)
    payee = models.CharField(max_length=60, blank=True)
    memo = models.TextField(blank=True)
    check_number = models.CharField(max_length=30, blank=True)

    # External transaction data:

    external_id = models.CharField(max_length=200, blank=True,
                                   null=True, default='')
    # meta-data
    date_created = models.DateTimeField(default=timezone.now)
    created_by = models.ForeignKey(
        account_models.ClientProfile, related_name="%(class)s_created_by_set", on_delete=models.PROTECT)
    expensed_by = models.ForeignKey(
        account_models.ClientProfile, related_name="%(class)s_expensed_by_set", on_delete=models.PROTECT)
    # process-related attributes
    date_submitted = models.DateTimeField(null=True, blank=True)
    date_posted = models.DateTimeField(null=True, blank=True)
    date_due = models.DateField(null=True, blank=True)
    date_paid = models.DateField(null=True, blank=True)
    reimburse = models.BooleanField(default=False)
    no_receipt = models.BooleanField(null=True, default=False)
    # columns supporting memorized expenses feature
    memorized = models.BooleanField(null=True, default=False)
    memorized_name = models.CharField(max_length=60, blank=True, null=True)

    attachments = GenericRelation('attachmentsform.Attachment')
    discussions = GenericRelation('discussions.Discussion')

    objects = managers.ExpenseQuerySet().as_manager()

    class Meta:
        app_label = 'expenses'
        ordering = ('-transaction__date_transacted',)
        unique_together = ('id', 'external_id')

    def __unicode__(self):
        if not self.is_submitted:
            return 'Draft %s created %s' % (
                self.transaction.get_transaction_type_display(),
                core_utils.date_format(self.date_created))
        else:
            return '%s %s %.2f' % (
                self.transaction.get_transaction_type_display(),
                self.transaction.date_transacted,
                self.transaction.amount or 0
            )

    def __str__(self):
        if not self.is_submitted:
            return 'Draft %s created %s' % (
                self.transaction.get_transaction_type_display(),
                core_utils.date_format(self.date_created))
        else:
            return '%s %s %.2f' % (
                self.transaction.get_transaction_type_display(),
                self.transaction.date_transacted,
                self.transaction.amount or 0
            )

    @property
    def discussion_type_label(self):
        return 'expense'

    @property
    def is_bill(self):
        return (self.transaction.transaction_type ==
                financial_models.Transaction.BILL_TYPE)

    @property
    def amount(self):
        if hasattr(self, 'transaction'):
            return self.transaction.amount
        else:
            return None

    def submit(self, profile, commit=True):
        """
        Mark expense as submitted.

        Return self.
        """
        from . import forms, utils

        logger.info('Submitting expense')
        if not self.is_submitted:
            # validate via SubmitExpenseForm
            errors = utils.expense_form_errors(
                self,
                forms.ExpenseSubmitForm,
                profile,
            )
            if not errors:
                logger.info('No errors, ready to submit')
                self.date_submitted = timezone.now()
                # A submitted expense has no owner and is not assigned.
                self.collaborate_owner = None
                self.assigned = None
                if commit:
                    logger.info('Calling save')
                    self.save()
        return self

    submit.alters_data = True

    @property
    def is_submitted(self):
        """Return True if expense has been submitted."""
        return bool(self.date_submitted)

    def post(self, profile):
        """
        Mark expense as posted if permitted.

        Set the posted date if expense is posted.

        Return self.
        """
        from . import forms, utils

        # validate via PostedExpenseForm
        errors = utils.expense_form_errors(
            self,
            forms.ExpensePostedForm,
            profile,
        )
        if not errors and profile.is_admin():
            self.transaction.post()
            if self.transaction.is_posted:
                self.date_posted = timezone.now()
                if not self.is_submitted:
                    self.submit(profile, commit=False)
                self.save()
        return self

    post.alters_data = True

    @property
    def is_posted(self):
        """Return True if expense has been posted."""
        return self.transaction.is_posted

    @property
    def is_invoiced(self):
        """Return True if any lineitems have been invoiced"""
        from . import utils
        lineitems = utils.ExpenseInfo(self).get_displayable_lineitems()
        for lineitem in lineitems:
            try:
                invoice = lineitem.invoice_charge.get().charge.transaction. \
                    transaction_invoice.get()
            except (ObjectDoesNotExist, AttributeError):
                continue

            if invoice.is_sent():
                return True

        return False

    def get_extra_collaborators(self):
        extra = account_models.ClientProfile.objects \
            .filter(pk__in=[self.created_by_id])
        return extra | super(Expense, self).get_extra_collaborators()

    def grant_permissions(self, profile):
        """
        Return list of permissions granted to ``profile``.

        Allows creator to edit un-posted expenses and
        view posted expenses.
        """
        perms = super(Expense, self).grant_permissions(profile)

        if profile in [self.created_by, self.expensed_by]:
            # created_by and expensed_by can view their expense.
            if 'view' not in perms:
                perms.append('view')

            # created_by and expensed_by can edit their expense
            # as long as it has not been posted.
            if not self.is_posted:
                if 'edit' not in perms:
                    perms.append('edit')
        return perms

    def revoke_permissions(self, profile):
        """
        Return list of permissions revoked for ``profile``.

        Revokes edit and delete permissions for non-admin on
        a posted transaction.
        """
        perms = super(Expense, self).revoke_permissions(profile)

        if not profile.is_admin():
            if self.is_posted:
                if 'edit' not in perms:
                    perms.append('edit')
                if 'delete' not in perms:
                    perms.append('delete')
            elif self.is_submitted:
                if 'delete' not in perms:
                    perms.append('delete')
        return perms

    @classmethod
    def duplicate(cls, instance):
        transaction = financial_models.Transaction.objects.get(pk=instance.transaction_id)
        transaction.pk = None
        transaction.save()

        line_items = financial_models.LineItem.objects.filter(transaction_id=instance.transaction.pk)
        for line_item in line_items:
            line_item.pk = None
            line_item.transaction_id = transaction.pk
            line_item.save()

        expense = cls.objects.get(pk=instance.pk)
        expense.pk = None
        expense.transaction_id = transaction.pk
        expense.save()

        return expense

    def save(self, *args, **kwargs):
        """
        Save the expense, setting collaborators.

        Defaults to setting collaboration owner to created_by.
        If no owner was set and the assigned to is not set,
        also set the assignee to the creator. This only
        happens if the owner was not already set, avoiding
        the assignee getting inadvertently set if the
        transaction instance is posted.
        """

        logger.info('Saving expense')
        if not self.pk:
            logger.info('No PK, setting owner/expensed_by')
            if not self.collaborate_owner:
                self.collaborate_owner = self.created_by
                if not self.assigned:
                    self.assigned = self.created_by

            if not self.expensed_by_id:
                self.expensed_by = self.collaborate_owner

        """
        Save the payee to the list of current payees if
        its not already there
        """
        if self.payee:
            Payee.objects.get_or_create(
                name=self.payee,
                client=self.client
            )

        return super(Expense, self).save(*args, **kwargs)

    save.alters_data = True

    def serialize(self):
        """Serialize the Expense instance."""
        return {
            'id': self.pk,
            'client': self.client_id,
            'transaction': self.transaction_id,
            'amount': self.amount,
            'created_by': self.created_by_id,
            'memo': self.memo,
            'date_paid': self.date_paid,
            'date_due': self.date_due,
            'date_submitted': self.date_submitted,
            'date_posted': self.date_posted,
            'number': self.check_number,
            'reimburse': self.reimburse,
            'memorized': self.memorized
        }


class Payee(models.Model):
    class Meta:
        app_label = 'expenses'

    """
    An expense's payee for a transaction.

    Exists to provide payee autocompletion for future expenses.
    """
    name = models.CharField(_("Name"), max_length=100)
    client = models.ForeignKey(account_models.Client, related_name='payees', on_delete=models.PROTECT)

    objects = managers.PayeeManager()

    class Meta:
        app_label = 'expenses'
        ordering = ('name',)

    def __unicode__(self):
        return self.name

    def __str__(self):
        return self.name

    @property
    def expense_count(self):
        expense_count = Expense.objects.filter(payee=self.name).count()
        return expense_count


class Payment(models.Model):
    class Meta:
        app_label = 'expenses'

    """
    Link between a payment transaction and the 'parent' bill it is
    paying off.
    """
    entered_by = models.ForeignKey(
        account_models.ClientProfile,
        related_name="%(class)s_entered_by_set",
        blank=True, null=True, on_delete=models.PROTECT
    )
    transaction = models.OneToOneField('financial.Transaction', on_delete=models.PROTECT)
    expense = models.ForeignKey('expenses.Expense',
                                related_name='payments',
                                blank=True, null=True, on_delete=models.PROTECT
                                )
    check_number = models.CharField(max_length=30, blank=True)

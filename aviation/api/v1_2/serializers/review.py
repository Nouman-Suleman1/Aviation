from decimal import Decimal
from django.urls import reverse

from rest_framework import (
    fields,
    serializers,
)

from aviation.apps.expenses import models as expense_models
from aviation.api.core.serializers import BaseModelSerializer
from aviation.apps.core.utils import info
from aviation.apps.track.templatetags.row_tags import currency

import logging

logger = logging.getLogger(__name__)


class BaseExecReviewSerializer(serializers.Serializer):
    """
    Executive review item base data.

    Expects a Mention object, and 'profile' in context.

    {
        status: ['approved' || 'review'],
        action_url: <href to approve or unapprove this item>,
    }
    """
    status = fields.SerializerMethodField('get_review_status')
    action_url = fields.SerializerMethodField('get_action_url')

    def get_review_status(self, obj):
        if self._is_completed(obj):
            return "approved"
        else:
            return "review"

    def get_action_url(self, obj):
        if self._is_reviewer(obj):
            if self._is_completed(obj):
                return reverse('api-review-unapprove',
                               kwargs={'pk': obj.discussion.pk})
            else:
                return reverse('api-review-approve',
                               kwargs={'pk': obj.discussion.pk})
        else:
            # Not a reviewer on this request, no action possible.
            return ''

    def _is_reviewer(self, obj):
        """
        Returns True if Mention profile matches viewing profile.
        """
        return self.context['profile'] == obj.profile

    def _is_completed(self, obj):
        """
        Returns True if Mention has been completed.
        """
        return bool(obj.date_cleared)


class ExpenseSerializer(BaseModelSerializer):
    """
    Serializes `Expense` for Executive Review
        {
        date_paid: <timestamp>,
        expensed_by: <text string>,
        payee: <text string>,
        description: <text string>,
        location: <text string>,
        amount: <text string>
        }
    """
    date_paid = fields.SerializerMethodField('get_date_paid')
    expensed_by = fields.CharField()
    payee = fields.CharField()
    description = fields.SerializerMethodField('get_description')
    location = fields.SerializerMethodField('get_location')
    amount = fields.SerializerMethodField('get_amount')

    class Meta:
        depth = 0
        model = expense_models.Expense
        fields = ('date_paid', 'expensed_by', 'payee',
                  'description', 'location', 'amount')

    def get_date_paid(self, obj):
        return "{}".format(obj.date_paid or '')

    def get_description(self, obj):
        first_lineitem = self._get_first_lineitem(obj)
        if first_lineitem is None:
            return ''
        return ("{}".format(first_lineitem.description)
                if first_lineitem.description else '')

    def get_location(self, obj):
        first_lineitem = self._get_first_lineitem(obj)
        if first_lineitem is None:
            return ''
        return ("{}".format(first_lineitem.location)
                if first_lineitem.location else '')

    def get_amount(self, obj):
        return currency(obj.amount or Decimal('0.00'))

    def _get_first_lineitem(self, obj):
        """
        Return the first lineitem for the expense.
        """
        if not hasattr(self, '_cached_lineitem'):
            lineitems = info(obj).get_displayable_lineitems()
            if lineitems is None:
                logger.info('no line items')
                return None

            if lineitems.count() < 1:
                logger.info('no line items for expense {}'.format(info(obj).detail_url()))
                return None

            self._cached_lineitem = lineitems[0]

        return self._cached_lineitem


class ExecReviewSerializer(BaseExecReviewSerializer):
    """
    Returns a review serialization, including target object data.
    {
        review_pk: <unique approval PK>,
        object_url: <href to object detail>,
        object_type: 'expense',
        object:  <serialization of target object>
    }

    """
    review_pk = fields.SerializerMethodField('get_review_pk')
    object_url = fields.SerializerMethodField('get_object_url')
    object_type = fields.SerializerMethodField('get_type')
    object = fields.SerializerMethodField('get_object')

    def get_review_pk(self, obj):
        return obj.discussion.pk

    def get_object_url(self, obj):
        return info(obj.discussion.attached_to).get_absolute_url()

    def get_object(self, obj):
        """
        Invoke proper serializer for object type.
        """
        data = {
            'date_paid': obj.discussion.attached_to.date_paid,
            'expensed_by': str(obj.discussion.attached_to.expensed_by),
            'payee': obj.discussion.attached_to.payee,
            # 'description': obj.discussion.attached_to.description,
            # 'location': obj.discussion.attached_to.location,
            'amount': obj.discussion.attached_to.amount

        }
        serializer = ExpenseSerializer(obj.discussion.attached_to, data=data)

        if serializer.is_valid():
            return serializer.data
        else:
            print(serializer.errors)
            return None
        return None

    def get_type(self, obj):
        """
        Determine object type string.
        """
        return 'expense'

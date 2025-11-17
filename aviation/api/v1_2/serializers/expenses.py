from decimal import Decimal

from django.db.models import Q

from rest_framework import fields, serializers
# from rest_framework.serializers import ModelSerializerOptions

# from aviation.api.core import utils as api_core_utils
# from aviation.api.v1_2.serializers.review import BaseExecReviewSerializer
from .account import ClientProfileSerializer
from .attachments import AttachmentSerializer
from .enterprise import BillingInfoSerializer
from aviation.apps.core import utils as core_utils
from aviation.apps.expenses import models as expense_models
from aviation.apps.expenses import utils as expense_utils
from aviation.apps.invoices import utils as invoice_utils
from aviation.api.core.serializers import BaseModelSerializer
from aviation.apps.discussions import models as discussion_models
from aviation.apps.financial import models as financial_models
from aviation.apps.execreview import utils as execreview_utils
from aviation.apps.track.models import TrackedObject
from aviation.apps.account import models as core_models


# Doesn't appear to be used?
# class PostModelSerializerOptions(ModelSerializerOptions):
#     """
#     Serializer options to add Meta field, allowing for
#     POST-only fields to be added.
#     """
#     def __init__(self, meta):
#         super(PostModelSerializerOptions, self).__init__(meta)
#         self.postonly_fields = getattr(meta, 'postonly_fields', ())


class LineItemSerializer(BaseModelSerializer):
    transaction = serializers.PrimaryKeyRelatedField(required=True, queryset=financial_models.Transaction.objects.all())
    tracked_object = serializers.PrimaryKeyRelatedField(allow_null=True, required=False, queryset=TrackedObject.objects.all())
    description = fields.CharField(allow_blank=True, required=False)
    payee = fields.SerializerMethodField('get_payee')
    expense = fields.SerializerMethodField('get_expense')

    class Meta:
        depth = 0
        model = financial_models.LineItem
        fields = ('id', 'transaction', 'date', 'amount', 'account',
                  'tracked_object', 'invoicee', 'description', 'location',
                  'charge_rate', 'charge_units', 'payee', 'expense', 'last_modified')

    def get_payee(self, obj):
        """
        Serialized payee associated with the lineitem.
        """
        try:
            expense = expense_models.Expense.objects.get(
                transaction=obj.transaction)
            return expense.payee
        except expense_models.Expense.DoesNotExist:
            return None

    def get_expense(self, obj):
        try:
            expense = expense_models.Expense.objects.get(
                transaction=obj.transaction)
            return {
                'id': expense.pk,
                'payee': expense.payee,
                'is_submitted': expense.is_submitted,
                'date_paid': expense.date_paid,
                'is_invoiced': expense.is_invoiced,
                'is_posted': expense.is_posted,
                'is_approved': self.get_is_approved(expense)
            }
        except expense_models.Expense.DoesNotExist:
            return None

    def get_is_approved(self, obj):
        """
        Figure out if the expense has been approved by an admin or not
        """
        user_profile = self.context.get('profile', None)

        review = execreview_utils.get_latest_review(
            obj,
            user_profile,
        )

        if review is not None:
            return bool(review.date_cleared)
        else:
            return False


class LineItemDetailSerializer(serializers.ModelSerializer):
    tracked_object = fields.SerializerMethodField('get_tracked_object')
    invoicee = fields.SerializerMethodField('get_invoicee')
    expense = fields.SerializerMethodField('get_expense')
    payee = fields.SerializerMethodField('get_payee')

    class Meta:
        depth = 1
        model = financial_models.LineItem
        fields = ('id', 'transaction', 'date', 'amount', 'account',
                  'tracked_object', 'invoicee', 'description', 'location',
                  'charge_rate', 'charge_units', 'expense', 'payee', 'last_modified')

    def get_tracked_object(self, obj):
        """
        Serialized tracked object associated with the lineitem.
        """
        return obj.get_tracked_object()

    def get_invoicee(self, obj):
        return BillingInfoSerializer(obj.invoicee).data

    def get_expense(self, obj):
        try:
            expense = expense_models.Expense.objects.get(
                transaction=obj.transaction)
            return expense.pk
        except expense_models.Expense.DoesNotExist:
            return None

    def get_payee(self, obj):
        """
        Serialized payee associated with the lineitem.
        """
        try:
            expense = expense_models.Expense.objects.get(
                transaction=obj.transaction)
            return expense.payee
        except expense_models.Expense.DoesNotExist:
            return None


class UpdateListSerializer(serializers.ListSerializer):
    
    def update(self, instances, validated_data):
      
        instance_hash = {index: instance for index, instance in enumerate(instances)}

        result = [
            self.child.update(instance_hash[index], attrs)
            for index, attrs in enumerate(validated_data)
        ]

        return result

class LineItemUpdateSerializer(serializers.ModelSerializer):
    class Meta:        
        model = financial_models.LineItem
        fields = ['id', 'transaction', 'date',
                  'amount', 'account', 'location', 'charge_units',
                  'invoicee', 'tracked_object', 'description']
        list_serializer_class = UpdateListSerializer

class TransactionSerializer(BaseModelSerializer):
#     lineitems = serializers.PrimaryKeyRelatedField(required=False, many=True, queryset=financial_models.LineItem.objects.all())
    lineitems = fields.SerializerMethodField('get_lineitems')
#     expensed_by = serializers.PrimaryKeyRelatedField(queryset=core_models.ClientProfile.objects.all())
#     created_by = serializers.PrimaryKeyRelatedField(required=False, queryset=core_models.ClientProfile.objects.all())
    amount = fields.SerializerMethodField('get_amount')

    class Meta:
        depth = 0
        model = financial_models.Transaction
        fields = ('id', 'date_transacted', 'transaction_type',
                  'lineitems', 'amount')

    def get_amount(self, obj):
        return abs(obj.amount or Decimal('0.00'))
      
    def get_lineitems(self, obj):
        """
        Provide serialized representation of only displayable
        lineitems.
        """
        lineitems = (obj.lineitems
                     .filter(Q(account__isnull=True) |
                             ~Q(account__account_type__in=
                                expense_utils.PAYMENT_TYPES))
                     .order_by('tracked_object', 'date', 'account')
                     )
        lineitem_data = []
        for lineitem in lineitems:
            lineitem_data.append(LineItemDetailSerializer(lineitem).data)
        return lineitem_data

    def save_object(self, obj, **kwargs):
        """
        Calls invoice.save() directly to handle auto-number
        generation on the invoice.  This needs to be done in save_object
        in order to bypass DRF's model-level validation and update
        the transaction.amount value correctly.
        """
        is_invoice_transaction = (
                isinstance(obj, financial_models.Transaction)
                and obj.transaction_type == financial_models.Transaction.INVOICE
        )
        if is_invoice_transaction:
            # recalculate the transaction total amount
            invoice_utils.set_invoice_transaction_amount(obj)

        # return expected save_object from superclass
        return super(TransactionSerializer, self).save_object(obj, **kwargs)


class TransactionCreateSerializer(BaseModelSerializer):
    lineitems = LineItemSerializer(required=False, many=True)

    class Meta:
        depth = 0
        model = financial_models.Transaction
        fields = ('id', 'amount', 'lineitems')


class TransactionDetailSerializer(BaseModelSerializer):
    lineitems = fields.SerializerMethodField('get_lineitems')

    class Meta:
        depth = 0
        model = financial_models.Transaction
        exclude = ('assigned',)

    def get_lineitems(self, obj):
        """
        Provide serialized representation of only displayable
        lineitems.
        """
        lineitems = (obj.lineitems
                     .filter(Q(account__isnull=True) |
                             ~Q(account__account_type__in=
                                expense_utils.PAYMENT_TYPES))
                     .order_by('tracked_object', 'date', 'account')
                     )
        lineitem_data = []
        for lineitem in lineitems:
            lineitem_data.append(LineItemDetailSerializer(lineitem).data)
        return lineitem_data


class TransactionUpdateSerializer(serializers.ModelSerializer):
    lineitems = serializers.PrimaryKeyRelatedField(required=False, many=True, queryset=financial_models.LineItem.objects.all())

    class Meta:        
        model = financial_models.Transaction
        fields = '__all__'        


class ExpenseSerializer(serializers.ModelSerializer):
    date_created = serializers.DateTimeField(input_formats=['%Y-%m-%d'],
                                             format='%Y-%m-%d', required=False)
    attachments = fields.SerializerMethodField('get_attachments')
    discussions = fields.SerializerMethodField('get_discussions')

    payee = fields.CharField(required=True)
    memo = fields.CharField(required=False)

    created_by = serializers.PrimaryKeyRelatedField(required=True, queryset=core_models.ClientProfile.objects.all())
    expensed_by = serializers.PrimaryKeyRelatedField(required=True, queryset=core_models.ClientProfile.objects.all())
    transaction = TransactionSerializer()

    is_submitted = fields.SerializerMethodField('get_is_submitted')
    is_invoiced = fields.SerializerMethodField('get_is_invoiced')
    is_approved = fields.SerializerMethodField('get_is_approved')
    amount = fields.SerializerMethodField('get_amount')
    has_attachments = fields.SerializerMethodField('get_has_attachments')
    date_transacted = fields.SerializerMethodField('get_date_transacted')


    class Meta:
        depth = 0
        model = expense_models.Expense
        fields = '__all__' # all model fields will be included

    def get_attachments(self, obj):
        """
        Convenience method for fetching serialized
        attachments associated with given Expense.
        """
        profile = self.context.get('profile', None)
        attachments = []
        for attachment in obj.attachments.all():
            if attachment.attachment_file:
                data = AttachmentSerializer(attachment).data
                attachments.append(data)
        return attachments

    def get_discussions(self, obj):
        """
        Convenience method for fetching serialized
        discussions associated with given Expense.
        """
        discussion_objects = discussion_models.Discussion.objects \
            .comments_for_object(obj)
        profile = self.context.get('profile', None)
        discussions = [self._actionable_discussion_serialize(discussion,
                                                             profile)
                       for discussion in discussion_objects]
        return discussions

    def _actionable_discussion_serialize(self, discussion, profile):
        """
        Add boolean `actionable` flag to discussion data.
        """
        data = discussion.serialize()
        # Adding this boolean directly to the serialized discussion
        # data is not the optimal solution to providing this info,
        # but it works for now and won't break the current API.
        # Presumably Discussions will have their own endpoint eventually.
        data['actionable'] = core_utils.actionable_by_profile(discussion,
                                                              profile)
        return data

    def get_date_transacted(self, obj):
        """
        Convenience method for setting the value for `date_transacted`
        """
        return obj.transaction.date_transacted

    def get_has_attachments(self, obj):
        """
        Convenience method to return boolean if Expense has attachments
        """
        return True if obj.attachments.count() > 0 else False

    def get_is_submitted(self, obj):
        """
        Convenience method to return boolean if Expense sumbitted status
        """
        return obj.is_submitted

    def get_is_invoiced(self, obj):
        """
        Convenience method to return boolean if Expense invoiced status
        """
        return obj.is_invoiced

    def get_amount(self, obj):
        return abs(obj.transaction.amount or Decimal('0.00'))

    def get_is_approved(self, obj):
        """
        Figure out if the expense has been approved by an admin or not
        """
        user_profile = self.context.get('profile', None)

        review = execreview_utils.get_latest_review(
            obj,
            user_profile,
        )

        if review is not None:
            return bool(review.date_cleared)
        else:
            return False


class ExpenseCreateSerializer(ExpenseSerializer):
    transaction = serializers.PrimaryKeyRelatedField(required=True, queryset=financial_models.Transaction.objects.all())
    date_paid = serializers.DateTimeField(
        input_formats=['%Y-%m-%d', '%m-%d-%Y %I:%M:%S'],
        format='%Y-%m-%d',
        required=False)

    class Meta:
        depth = 0
        model = expense_models.Expense
        fields = ['id', 'client', 'created_by', 'expensed_by', 'payee', 'transaction', 'date_paid']


class ExpenseDetailSerializer(ExpenseSerializer):
#     transaction = serializers.PrimaryKeyRelatedField(read_only=True, source=financial_models.Transaction.objects.all())
#     expensed_by = ClientProfileSerializer()
    is_posted = fields.SerializerMethodField('get_is_posted')
    is_submitted = fields.SerializerMethodField('get_is_submitted')
    account = fields.SerializerMethodField('get_account')
    account_unpaid = fields.SerializerMethodField('get_account_unpaid')
    date_paid = serializers.DateField(format='%Y-%m-%d', required=False)

    class Meta:
        depth = 0
        model = expense_models.Expense
        fields = '__all__'
#         exclude = ('assigned', 'collaborate_owner', 'client')

    def get_is_posted(self, obj):
        try:
            return obj.is_posted
        except Exception as e:
            return ''

    def get_is_submitted(self, obj):
        try:
            return obj.is_submitted
        except Exception as e:
            return ''

    def get_account(self, obj):
        """
        Expense has already been paid, using this account.
        """
        lineitem = None
        if not obj.is_bill:
            lineitem = expense_utils.get_payment_lineitem(obj)
        if lineitem:
            return lineitem.account.serialize()
        else:
            return {}

    def get_account_unpaid(self, obj):
        """
        Expense has NOT been paid, and this account is to be used
        to pay for the bill.
        """
        lineitem = None
        if obj.is_bill:
            lineitem = expense_utils.get_payment_lineitem(obj)
        if lineitem:
            return lineitem.account.serialize()
        else:
            return {}

          
class ExpenseUpdateParentSerializer(BaseModelSerializer):
    
    attachments = fields.SerializerMethodField('get_attachments')
    discussions = fields.SerializerMethodField('get_discussions')

    payee = fields.CharField(required=True)
    memo = fields.CharField(required=False)
    
    expensed_by = serializers.PrimaryKeyRelatedField(required=True, queryset=core_models.ClientProfile.objects.all())
    transaction = TransactionSerializer()

    is_submitted = fields.SerializerMethodField('get_is_submitted')
    is_invoiced = fields.SerializerMethodField('get_is_invoiced')
    is_approved = fields.SerializerMethodField('get_is_approved')
    amount = fields.SerializerMethodField('get_amount')
    has_attachments = fields.SerializerMethodField('get_has_attachments')
    date_transacted = fields.SerializerMethodField('get_date_transacted')


    class Meta:
        depth = 0
        model = expense_models.Expense
        exclude = ('assigned', 'collaborate_owner',
                   'client', 'external_id', 'created_by',
                   'date_created', 'date_submitted', 'date_posted')

    def get_attachments(self, obj):
        """
        Convenience method for fetching serialized
        attachments associated with given Expense.
        """
        profile = self.context.get('profile', None)
        attachments = []
        for attachment in obj.attachments.all():
            if attachment.attachment_file:
                data = AttachmentSerializer(attachment).data
                attachments.append(data)
        return attachments

    def get_discussions(self, obj):
        """
        Convenience method for fetching serialized
        discussions associated with given Expense.
        """
        discussion_objects = discussion_models.Discussion.objects \
            .comments_for_object(obj)
        profile = self.context.get('profile', None)
        discussions = [self._actionable_discussion_serialize(discussion,
                                                             profile)
                       for discussion in discussion_objects]
        return discussions

    def _actionable_discussion_serialize(self, discussion, profile):
        """
        Add boolean `actionable` flag to discussion data.
        """
        data = discussion.serialize()
        # Adding this boolean directly to the serialized discussion
        # data is not the optimal solution to providing this info,
        # but it works for now and won't break the current API.
        # Presumably Discussions will have their own endpoint eventually.
        data['actionable'] = core_utils.actionable_by_profile(discussion,
                                                              profile)
        return data

    def get_date_transacted(self, obj):
        """
        Convenience method for setting the value for `date_transacted`
        """
        return obj.transaction.date_transacted

    def get_has_attachments(self, obj):
        """
        Convenience method to return boolean if Expense has attachments
        """
        return True if obj.attachments.count() > 0 else False

    def get_is_submitted(self, obj):
        """
        Convenience method to return boolean if Expense sumbitted status
        """
        return obj.is_submitted

    def get_is_invoiced(self, obj):
        """
        Convenience method to return boolean if Expense invoiced status
        """
        return obj.is_invoiced

    def get_amount(self, obj):
        return abs(obj.transaction.amount or Decimal('0.00'))

    def get_is_approved(self, obj):
        """
        Figure out if the expense has been approved by an admin or not
        """
        user_profile = self.context.get('profile', None)

        review = execreview_utils.get_latest_review(
            obj,
            user_profile,
        )

        if review is not None:
            return bool(review.date_cleared)
        else:
            return False

class ExpenseUpdateSerializer(ExpenseUpdateParentSerializer):
    transaction = serializers.PrimaryKeyRelatedField(queryset=financial_models.Transaction.objects.all())

    class Meta:
        depth = 0
        model = expense_models.Expense
        exclude = ('assigned', 'collaborate_owner',
                   'client', 'external_id', 'created_by',
                   'date_created', 'date_submitted', 'date_posted')

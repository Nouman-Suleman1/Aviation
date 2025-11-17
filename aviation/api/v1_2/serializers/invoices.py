from decimal import Decimal

from actstream.models import Action
from rest_framework import fields, serializers

from .expenses import (
    TransactionSerializer,
    LineItemDetailSerializer,
)
from .enterprise import BillingInfoSerializer
from aviation.apps.invoices import models as invoice_models
from aviation.apps.invoices import utils as invoice_utils
from aviation.api.core.serializers import BaseModelSerializer
from aviation.apps.discussions import models as discussion_models
from aviation.apps.financial import models as financial_models
from aviation.apps.enterprise import models as enterprise_models


class InvoiceBaseSerializer(BaseModelSerializer):
    """
    Shared class for interacting with Invoices API.  The getter
    methods may optionally be used on any invoice child serializer.

    Due to the internal complexities of the invoicing system,
    we have to create different serializers to handle the
    override scenarios from what DjangoRestFramework expects.

    IE,
    1. lineitem amount stored as negative values, with need to "flip" amount
       before returning response.
    2. lineitems stored on transaction must be filtered to only include
       specific types.
    """

    def get_amount_owed(self, obj):
        """
        Amount owed on the invoice.
        """
        return obj.amount_owed()

    def get_can_send(self, obj):
        """
        Boolean validating ability to send invoice.
        """
        info = invoice_utils.InvoiceInfo(obj)
        return info.can_send_invoice()[0]

    def get_is_sent(self, obj):
        """
        Boolean indicating if invoice has been sent or not.
        """
        return obj.is_sent()

    def get_transaction(self, obj):
        """
        Allows override of default key for lineitems,
        and handle the line items that are returned associated
        with the given invoice (not just the transaction).
        """
        lineitems = (invoice_utils.InvoiceInfo(obj)
                     .get_displayable_lineitems())
        line_item_data = (LineItemDetailSerializer(lineitems, many=True).data)
        transaction_data = (TransactionSerializer(obj.transaction).data)
        transaction_data['lineitems'] = line_item_data
        return transaction_data

    def get_activity(self, obj):
        activity = invoice_utils.get_invoice_activity(obj)
        return ActivitySerializer(activity, many=True).data

    def get_is_void(self, obj):
        return obj.is_void

    def get_amount_collected(self, obj):
        return obj.amount_collected

    def get_discussions(self, obj):
        discussion_objects = discussion_models.Discussion.objects \
            .comments_for_object(obj)
        discussions = [discussion.serialize()
                       for discussion in discussion_objects]
        return discussions


class InvoiceListSerializer(InvoiceBaseSerializer):
    amount_collected = fields.SerializerMethodField('get_amount_collected')
    billing_to = BillingInfoSerializer(required=False)
    billing_from = BillingInfoSerializer(required=False)

    class Meta:
        depth = 1
        model = invoice_models.Invoice
        fields = ('id', 'number', 'billing_to', 'billing_from',
                  'from_name', 'to_name', 'payment_terms', 'date_send',
                  'transaction', 'amount_collected')


class InvoiceDetailSerializer(InvoiceBaseSerializer):
    transaction = fields.SerializerMethodField('get_transaction')
    amount_owed = fields.SerializerMethodField('get_amount_owed')
    can_send = fields.SerializerMethodField('get_can_send')
    client = serializers.PrimaryKeyRelatedField(read_only=True)
    amount_collected = fields.SerializerMethodField('get_amount_collected')
    is_sent = fields.SerializerMethodField('get_is_sent')
    is_void = fields.SerializerMethodField('get_is_void')
    activity = fields.SerializerMethodField('get_activity')
    discussions = fields.SerializerMethodField('get_discussions')

    billing_to = BillingInfoSerializer(required=False)
    billing_from = BillingInfoSerializer(required=False)

    class Meta:
        depth = 1
        model = invoice_models.Invoice
        fields = ('id', 'number', 'billing_to', 'billing_from',
                  'from_name', 'to_name', 'payment_terms', 'date_send',
                  'date_due', 'transaction', 'amount_collected',
                  'description', 'client', 'amount_owed', 'can_send',
                  'is_sent', 'is_void', 'activity', 'discussions')


class InvoiceSerializer(InvoiceBaseSerializer):
    transaction = serializers.PrimaryKeyRelatedField(queryset=financial_models.Transaction.objects.all())
    billing_from = serializers.PrimaryKeyRelatedField(required=True, queryset=enterprise_models.BillingInfo.objects.none())
    billing_to = serializers.PrimaryKeyRelatedField(required=True, queryset=enterprise_models.BillingInfo.objects.none())
    client = serializers.PrimaryKeyRelatedField(read_only=True)  # , queryset=financial_models.Account.objects.all())
    date_due = serializers.DateTimeField(input_formats=['%Y-%m-%d'], format='%Y-%m-%d', required=False)

    class Meta:
        depth = 0
        model = invoice_models.Invoice
        fields = ('id', 'number', 'billing_to', 'billing_from',
                  'from_name', 'to_name', 'payment_terms', 'date_send',
                  'date_due', 'transaction', 'description', 'client')

    def save_object(self, obj, **kwargs):
        if type(obj) == invoice_models.Invoice:
            # recalculate the transaction total amount
            invoice_utils.set_invoice_transaction_amount(obj.transaction)
        return super(InvoiceSerializer, self).save_object(obj, **kwargs)


class InvoiceSendSerializer(BaseModelSerializer):
    billing_email = serializers.CharField(required=True)
    remittance_email = serializers.CharField(required=True)
    description = serializers.CharField(required=True)

    class Meta:
        model = invoice_models.Invoice
        fields = (
            'payment_terms',
            'from_name',
            'to_name',
            'description',
            'billing_email',
            'billing_cc_email',
            'billing_address',
            'signature',
            'remittance_email',
            'remittance_address',
            'remittance_instructions',
        )


class InvoiceVoidSerializer(BaseModelSerializer):
    memo = serializers.CharField(required=True)
    void_and_copy = serializers.BooleanField(required=False)

    class Meta:
        model = invoice_models.Invoice
        fields = (
            'memo',
            'void_and_copy'
        )


class InvoiceCollectionSerializer(BaseModelSerializer):
    date_paid = fields.DateField(required=True)
    amount = fields.DecimalField(required=True, max_digits=19, decimal_places=4)
    received_from = fields.CharField(required=True)
    deposit_to = serializers.PrimaryKeyRelatedField(required=True, queryset=financial_models.Account.objects.none())
    comment = fields.CharField(required=False)

    invoice = serializers.PrimaryKeyRelatedField(read_only=True)
    transaction = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = invoice_models.Collection

    def validate_amount(self, attrs, source):
        """
        Collection amount must be greater than 0.
        """
        amount = attrs[source]
        if Decimal(amount) == 0:
            raise serializers.ValidationError("Collection amount cannot be 0.")
        return attrs


class ActivitySerializer(BaseModelSerializer):
    message = fields.SerializerMethodField('get_activity_message')
    timestamp = fields.DateTimeField(required=True, format="%Y-%m-%d %T")

    class Meta:
        model = Action
        fields = (
            'id',
            'timestamp',
            'message'
        )

    def get_activity_message(self, obj):
        return str(obj)

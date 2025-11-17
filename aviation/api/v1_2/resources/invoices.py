from actstream import action
import datetime
from decimal import Decimal
from rest_framework import (renderers, status, viewsets)
from rest_framework.response import Response

from django.shortcuts import render
from django.template import RequestContext
from django.utils.html import strip_spaces_between_tags as short
from django.utils.timezone import now

from aviation.api.core import Paginate, JSONRenderer
from ..serializers import (
    expenses as expense_serializers,
    invoices as invoice_serializers,
)
from aviation.apps.invoices import models as invoice_models
from aviation.apps.invoices import utils as invoice_utils
from aviation.apps.invoices import views as invoice_views
from aviation.api.exceptions import api_exception
from aviation.api.permissions import AwarnysClientPermissions
from aviation.api.v2.apilogger import APILoggingMixin
from aviation.apps.financial import models as financial_models


class InvoicesBaseViewSet(APILoggingMixin, viewsets.ModelViewSet):
    """
    Base class for invoice-related API endpoints.
    """
    model = invoice_models.Invoice
    permission_classes = (AwarnysClientPermissions,)
    renderer_classes = (JSONRenderer, renderers.TemplateHTMLRenderer,)

    def get_object(self, pk=None, permission='view'):
        """
        Return 404 with empty response if object is not found
        or requesting user does not have specified permission
        on existing invoice.
        """
        try:
            invoice = invoice_models.Invoice.objects.get(pk=pk)
        except:
            api_exception(status_code=404)
        if not self.check_permission(invoice, specific_permission=permission):
            api_exception(status_code=404)
        else:
            return invoice


class Invoices(Paginate, InvoicesBaseViewSet):
    """
    All invoice-related API endpoints.
    """
    serializer_class = invoice_serializers.InvoiceSerializer

    def _prepare_filters(self):
        """
        Map fields from API to fields used in Invoice FilterForm.
        Makes modification to GET QueryDict and replaces on request
        to be handled in identical fashion to current internal Invoices
        List view.
        """
        filters = self.request.GET.copy()

        # transforming date_sent ranges
        date_sent_range_start = self.request.GET.get('date_sent_range_start')
        date_sent_range_end = self.request.GET.get('date_sent_range_end')
        if date_sent_range_start:
            date_sent_range_start = datetime.datetime.strptime(
                date_sent_range_start, "%Y-%m-%d")
            filters['date_sent_range_start'] = date_sent_range_start
        if date_sent_range_end:
            date_sent_end = datetime.datetime.strptime(
                date_sent_range_end, "%Y-%m-%d")
            filters['date_sent_range_end'] = date_sent_end

        # transforming date_reminder ranges
        date_reminder_range_start = self.request.GET.get(
            'date_reminder_range_start')
        date_reminder_range_end = self.request.GET.get(
            'date_reminder_range_end')
        if date_reminder_range_start:
            date_reminder_range_start = datetime.datetime.strptime(
                date_reminder_range_start, "%Y-%m-%d")
            filters['date_reminder_range_start'] = date_reminder_range_start
        if date_reminder_range_end:
            date_reminder_range_end = datetime.datetime.strptime(
                date_reminder_range_end, "%Y-%m-%d")
            filters['date_reminder_range_end'] = date_reminder_range_end

        # transforming trip date ranges
        trip_date_range_start = self.request.GET.get('trip_date_range_start')
        trip_date_range_end = self.request.GET.get('trip_date_range_end')
        if trip_date_range_start:
            trip_date_range_start = datetime.datetime.strptime(
                trip_date_range_start, "%Y-%m-%d")
            filters['trip_date_range_start'] = trip_date_range_start
        if trip_date_range_end:
            trip_date_range_end = datetime.datetime.strptime(
                date_reminder_range_end, "%Y-%m-%d")
            filters['trip_date_range_end'] = trip_date_range_end

        # set on request to be handled by internal view
        self.request.GET = filters

    def get_queryset(self):
        # map keys to values expected in internal List class
        self._prepare_filters()

        # fetch QS, filter based on request.GET params
        view = invoice_views.List(request=self.request)
        qs = view.get_queryset()

        # handle pagination, return corresponding object list
        # to be serialized
        return self.paginate_queryset(qs, self.request)

    def list(self, request, *args, **kwargs):
        """
        List all related invoices.
        """
        queryset = self.get_queryset()
        serializer = invoice_serializers.InvoiceListSerializer(queryset,
                                                               many=True)
        return Response(serializer.data)

    def retrieve(self, request, *args, **kwargs):
        """
        Invoice detail.
        """
        invoice = self.get_object()
        serializer = invoice_serializers.InvoiceDetailSerializer(invoice)
        return Response(serializer.data)

    def preview(self, request, *args, **kwargs):
        """
        Returns HTML to display public preview of sent invoice.
        """
        invoice = self.get_object()
        view = invoice_views.PublicInvoice()
        view.object = invoice
        data = view.get_context_data()
        # render the template
        html_response = render('invoices/public_view.html', data, context_instance=RequestContext(request))
        return Response({'html': short(html_response.content)})

    def create(self, request, *args, **kwargs):
        """
        Create new invoice.
        """
        invoice_data = request.data

        # SELECT_DATE payment terms
        # requires date_due
        payment_terms = invoice_data.get('payment_terms')
        date_due = invoice_data.get('date_due', None)
        if payment_terms == invoice_models.Invoice.SELECT_DATE and \
                not date_due:
            errors = {
                'status': 'error',
                'error': 'The date due field is required'
                         ' when payment terms is "Select date".'
            }
            return Response(errors, status=status.HTTP_400_BAD_REQUEST)

        # NOTE: The following steps must happen in order for
        # transaction lineitems to exist before trying to save
        # the Invoice and calculate credits:

        # 1) Create stub transaction for FK reference
        transaction = invoice_utils.create_invoice_transaction()
        transaction_data = invoice_data.get('transaction') or {}

        # Aggregate charge total to set on transaction
        charge_lineitems = transaction_data.get('lineitems') or []
        charge_total = 0
        for charge in charge_lineitems:
            charge['transaction'] = transaction.pk
            charge_total += Decimal(charge.get('amount') or "0")

        # 2) Create lineitem charges related to transaction
        lineitem_serializer = invoice_serializers.LineItemSerializer(
            data=charge_lineitems,
            many=True,
            read_only=False,
        )
        if not lineitem_serializer.is_valid():
            transaction.delete()
            return Response(lineitem_serializer.get_errors,
                            status=status.HTTP_400_BAD_REQUEST)

        lineitem_serializer.save()
        # update FK reference so serializers play nicely
        lineitem_pks = [li.pk for li in lineitem_serializer.object]

        # 3) Update the stub transaction with request data
        transaction_serializer = expense_serializers.TransactionSerializer(
            transaction,
            data={
                'amount': charge_total,
                'date_submitted': now(),
                'lineitems': lineitem_pks
            },
            partial=True)
        if not transaction_serializer.is_valid():
            transaction.delete()
            return Response(transaction_serializer.get_errors,
                            status=status.HTTP_400_BAD_REQUEST)

        transaction_serializer.save()

        # insert FK reference so serializer is happy
        transaction_serializer.object.date_submitted = now()
        transaction_serializer.object.save()
        invoice_data['transaction'] = transaction_serializer.object.pk
        serializer = invoice_serializers.InvoiceSerializer(data=invoice_data,
                                                           exclude=['number'])

        if not serializer.is_valid():
            errors = {}
            transaction.delete()
            return Response(serializer.get_errors,
                            status=status.HTTP_400_BAD_REQUEST)

        serializer.object.client = self.request.user_profile.client
        self.set_payment_terms(serializer.object,
                               invoice_data.get('payment_terms'))
        serializer.save()

        # record history record
        action.send(
            self.request.user_profile, verb='create',
            action_object=serializer.object)

        # regenerate data to include the detailed serialization
        invoice_data = invoice_serializers.InvoiceDetailSerializer(
            serializer.object).data
        return Response(invoice_data, status=status.HTTP_201_CREATED)

    def partial_update(self, request, *args, **kwargs):
        """
        Update existing Invoice.
        """
        # lookup invoice, assurring authenticated user has edit permissions
        invoice = self.get_object()

        invoice_data = request.data.copy()
        transaction_data = invoice_data.get('transaction')
        if transaction_data:
            transaction_data['date_submitted'] = now()
            # update FK reference in lineitem transaction data
            for lineitem in transaction_data['lineitems']:
                lineitem['transaction'] = invoice.transaction.pk
                amount = lineitem.get('amount')
                # assure lineitem data is set to negative so serializer
                # validated accordingly on charges and API does not
                # have to set polarity
                if amount and amount != '':
                    amount = '-{}'.format(abs(Decimal(amount)))
                    lineitem['amount'] = amount

            # Update lineitem charges related to transaction
            lineitem_serializer = expense_serializers.LineItemSerializer(
                invoice.transaction.lineitems.all(),
                data=transaction_data['lineitems'],
                many=True,
                allow_add_remove=True,
                read_only=False)

            if not lineitem_serializer.is_valid():
                return Response(lineitem_serializer.get_errors,
                                status=status.HTTP_400_BAD_REQUEST)

            lineitem_serializer.save()
            # update FK reference so serializers play nicely
            lineitem_pks = [li.pk for li in lineitem_serializer.object]
            transaction_data['lineitems'] = lineitem_pks

            # Update transaction with request data
            transaction_serializer = expense_serializers.TransactionSerializer(
                invoice.transaction,
                data=transaction_data,
                partial=True)
            if not transaction_serializer.is_valid():
                return Response(transaction_serializer.get_errors,
                                status=status.HTTP_400_BAD_REQUEST)

            transaction_serializer.save()

        # cannot modify an already sent invoice
        if invoice.is_sent():
            api_exception(message='You cannot edit sent Invoice #{}.'
                          .format(invoice.pk), status_code=404)

        # update FK reference so serializers play nicely
        invoice_data['transaction'] = invoice.transaction.pk
        serializer = invoice_serializers.InvoiceSerializer(invoice,
                                                           data=invoice_data,
                                                           partial=True)

        if not serializer.is_valid():
            return Response(serializer.get_errors,
                            status=status.HTTP_400_BAD_REQUEST)

        self.set_payment_terms(serializer.object,
                               invoice_data.get('payment_terms'))
        serializer.save()

        # record history record change
        action.send(
            self.request.user_profile, verb='update',
            action_object=serializer.object, data={})

        response_data = invoice_serializers.InvoiceDetailSerializer(
            serializer.object).data
        return Response(response_data, status=status.HTTP_200_OK)

    def set_payment_terms(self, obj, payment_terms):
        # date_due is cleared on the Transaction
        # if the payment term is not SELECT_DATE
        if payment_terms and \
                payment_terms != invoice_models.Invoice.SELECT_DATE:
            obj.date_due = None
            obj.save()

    def send(self, request, *args, **kwargs):
        """
        Send an invoice.
        """
        invoice = self.get_object()
        serializer = invoice_serializers.InvoiceSendSerializer(
            invoice, data=request.data)
        info = invoice_utils.InvoiceInfo(invoice)

        # validate InvoiceSendSerializer for required fields
        if not serializer.is_valid():
            return Response(serializer.get_errors,
                            status=status.HTTP_400_BAD_REQUEST)

        serializer.save()

        # validate sending of invoice
        can_send, send_errors = info.can_send_invoice()
        if not can_send:
            return Response(send_errors, status=status.HTTP_400_BAD_REQUEST)

        invoice_utils.create_receivable_lineitem(invoice, invoice.billing_from)
        invoice_utils.send_invoice(invoice, self.request)

        # create history record
        action.send(
            self.request.user_profile, verb='sent-invoice',
            action_object=invoice)

        return Response(serializer.data, status=status.HTTP_200_OK)

    def void(self, request, *args, **kwargs):
        """
        Void an invoice.
        """
        invoice = self.get_object()
        if not invoice.is_sent():
            api_exception(message='You cannot void an unsent Invoice #{}.'
                          .format(invoice.pk), status_code=400)

        serializer = invoice_serializers.InvoiceVoidSerializer(
            invoice, data=request.data)

        # validate voiding of invoice
        if not serializer.is_valid():
            return Response(serializer.get_errors,
                            status=status.HTTP_400_BAD_REQUEST)

        # void invoice and create history record
        invoice_utils.void_invoice(invoice, request, request.data)

        # determine fields to copy, create new invoice
        # and create "copied-charges" history record
        copy_all = bool(request.data.get('void_and_copy'))
        new_invoice = invoice_utils.copy_invoice(invoice,
                                                 request, copy_all=copy_all)
        detail_data = (invoice_serializers
                       .InvoiceDetailSerializer(new_invoice).data)
        return Response(detail_data, status=status.HTTP_200_OK)

    def collection(self, request, *args, **kwargs):
        """
        Add invoice Collection, a payment received for an invoice.
        """
        invoice = self.get_object()
        data = request.data

        # initialize serializer and set deposit_to QS
        serializer = invoice_serializers.InvoiceCollectionSerializer(
            invoice, data=data)
        deposit_to_qs = (
            invoice.billing_from.billing_object.accounts
                .filter(account_type=financial_models.Account.BANK_TYPE)
        )
        serializer.fields['deposit_to'].queryset = deposit_to_qs

        if not serializer.is_valid():
            return Response(serializer.get_errors,
                            status=status.HTTP_400_BAD_REQUEST)

        # create collection, return dictionary of success/failure
        details = invoice_utils.create_collection(
            invoice, request.user_profile, data)

        if details.get('error'):
            return Response(details, status=status.HTTP_400_BAD_REQUEST)

        return Response(details, status=status.HTTP_200_OK)

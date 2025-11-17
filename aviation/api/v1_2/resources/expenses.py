

from rest_framework import (
    renderers,
    status,
    viewsets,
)
from rest_framework.response import Response

from aviation.api.core import (
    JSONRenderer,
    Paginate,
    utils as core_utils,
)
from ..serializers.expenses import (
    ExpenseSerializer,
    ExpenseCreateSerializer,
    ExpenseDetailSerializer,
    ExpenseUpdateSerializer,
    LineItemSerializer,
    LineItemUpdateSerializer,
    TransactionCreateSerializer,
    TransactionUpdateSerializer,
)
from aviation.api.v1_2.resources import discussions as discussion_resource
from aviation.api.v1_2.serializers.review import BaseExecReviewSerializer
from aviation.apps.execreview import utils as execreview_utils
from aviation.apps.expenses import (
    models as expense_models,
    views as expense_views,
    utils as expense_utils,
)
from aviation.api.permissions import AwarnysClientPermissions
from aviation.api.v2.apilogger import APILoggingMixin
from aviation.apps.financial import models as financial_models
from aviation.apps.core.utils import validate_pos_num, slice_queryset

import numbers

import logging

logger = logging.getLogger(__name__)


class ExpenseBaseViewSet(APILoggingMixin,
                         viewsets.ModelViewSet):
    """
    Base class for expense-related API endpoints.
    """
    model = expense_models.Expense
    permission_classes = (AwarnysClientPermissions, )
    renderer_classes = (JSONRenderer, renderers.TemplateHTMLRenderer,)
    queryset = expense_models.Expense.objects.all()

    def initialize_request(self, request, *args, **kwargs):
        """
        Since internal views require is_ajax(request)
        to be True to return QS, we need this to be present
        in all expense-based requests.

        """
        request = super(ExpenseBaseViewSet, self).initialize_request(
            request, *args, **kwargs)
        request.META['HTTP_X_REQUESTED_WITH'] = 'XMLHttpRequest'
        return request

    def update_payment_lineitem(self, data, expense):
        """
        Convenience to update payment line item, verifying
        required data is present in expense/transaction request.data.
        """
        lineitem = expense_utils.update_payment_lineitem(expense, data)

        if lineitem:
            # Update transaction type based on `paid` value.
            if data['paid']:
                expense.transaction.transaction_type = \
                    financial_models.Transaction.EXPENSE_TYPE
            else:
                expense.transaction.transaction_type = \
                    financial_models.Transaction.BILL_TYPE
            expense.transaction.save()


class Expenses(Paginate,
               ExpenseBaseViewSet,
               expense_views.ExpenseSubmitMixin):

    """
    All expense-related API endpoints.

    Note: inherited class `Paginate` must appear before ExpenseBaseViewSet.
    """
    serializer_class = ExpenseSerializer
    expense_submittable = False

    def filter_queryset(self, queryset):
        return queryset.for_client(
            self.request.awarnys_client,
            include_drafts=True
        )

    def list(self, request, *args, **kwargs):
        """
        List all related expenses.
        """
        qs = (
            expense_models.Expense.objects.for_client(
                self.request.awarnys_client,
                include_drafts=True
            )
        )

        # handle pagination
        expense_list = self.paginate_queryset(qs, self.request)
        serializer = ExpenseSerializer(expense_list, many=True)
        return Response(serializer.data)

    def create(self, request, *args, **kwargs):
        """
        Create a new expense.
        """
        data = request.data.copy()

        # hold reference to lineitems, and remove it from data
        # so transaction can be created via serializer
        transaction_data = data.get('transaction')
        if not transaction_data:
            data['transaction'] = {}
            transaction_data = {}

        lineitems = data['transaction'].get('lineitems')
        if lineitems:
            del(data['transaction']['lineitems'])

        transaction_serializer = (TransactionCreateSerializer(
            data=data['transaction']))
        if not transaction_serializer.is_valid():
            return Response(transaction_serializer.get_errors,
                            status=status.HTTP_400_BAD_REQUEST)
        transaction_obj = transaction_serializer.save()
        # Add Transaction FK reference to lineitems for validation
        if lineitems:
            for lineitem in lineitems:
                lineitem['transaction'] = transaction_obj.pk
                lineitem_serializer = (LineItemSerializer(data=lineitem))
                if not lineitem_serializer.is_valid():
                    return Response(lineitem_serializer.errors,
                            status=status.HTTP_400_BAD_REQUEST)
                lineitem_serializer.save()
            transaction_data['lineitems'] = lineitems

        # del(data['transaction'])
        data['transaction'] = transaction_obj.pk
        # validate expense
        serializer = ExpenseCreateSerializer(data=data)
        if not serializer.is_valid():
            return Response(serializer.errors,
                            status=status.HTTP_400_BAD_REQUEST)
        serializer_obj = serializer.save()
        data['transaction'] = transaction_data
        # Handle updating payment line item based on
        # validated serializer data for expense
        if transaction_data and \
               transaction_data.get('amount') and \
               (data.get('account') or data.get('account_unpaid')):
            data['amount'] = transaction_data.get('amount')
            expense_utils.update_payment_lineitem(serializer_obj, data)

        # Update transaction type based on date_paid existence
        if data.get('date_paid'):
            serializer_obj.transaction.transaction_type = \
                financial_models.Transaction.EXPENSE_TYPE
        else:
            serializer_obj.transaction.transaction_type = \
                financial_models.Transaction.BILL_TYPE
        serializer_obj.transaction.save()
        # Create Attachments
        core_utils.create_attachments_from_data(
            serializer_obj,
            attachment_data=data.get('attachments'),
            uploaded_by=self.request.user,
        )
        expense = expense_models.Expense.objects.get(pk=serializer_obj.id)
        expensedetail_serializer = ExpenseDetailSerializer(expense)
#         expensedetail_serializer =  ExpenseDetailSerializer(
#                 serializer_obj,
#                 context={'request': request,
#                          'profile': request.user_profile,})
        response_data = (
            expensedetail_serializer.data
        )
        return Response(response_data, status=status.HTTP_201_CREATED)

    def retrieve(self, request, *args, **kwargs):
        """
        Return expense detail.
        """
        expense = self.get_object()
        serializer = ExpenseDetailSerializer(expense)

        print(serializer.data)
        return Response(serializer.data)


    def partial_update(self, request, *args, **kwargs):
        """
        Update existing Expense.
        """
        # lookup and validate permissions for requesting user
        expense = self.get_object()
        expense_data = request.data.copy()

        transaction_data = expense_data.get('transaction')
        if transaction_data:
            lineitems = transaction_data.get('lineitems')
            if lineitems:
                # update FK reference in lineitem transaction data
                for lineitem in lineitems:
                    lineitem['transaction'] = expense.transaction.pk
                """
                Add/Remove existing displayable line items,
                based on whats present within transaction_data['lineitems'].

                The problem we have here is updating the payment_lineitem,
                and understanding when that should be updated.

                This Serializer using original_lineitems and allow_add_remove
                will (correctly) not delete the payment_lineitem currently
                associated with the expense.transaction.  However, we are
                unsure as to how to correctly update the payment_lineitem
                amount if a NEW lineitem has been added through this
                PATCH method.
                """
                info = expense_utils.ExpenseInfo(expense)
                original_lineitems = info.get_displayable_lineitems()
                print("update lineitems")
                lineitem_serializer = (LineItemUpdateSerializer(
                    original_lineitems,
                    data=transaction_data.get('lineitems'),
                    many=True,
                    read_only=False,
                    partial=True,
                ))

                if not lineitem_serializer.is_valid():
                    return Response(lineitem_serializer.get_errors,
                                    status=status.HTTP_400_BAD_REQUEST)

                lineitem_serializer.save()
                print("update lineitem finish")
                # update FK reference so serializers play nicely
                transaction_data['lineitems'] = [] #lineitem_pks

            # Update transaction with request data
            transaction_serializer = (TransactionUpdateSerializer(
                expense.transaction,
                data=transaction_data,
                partial=True))
            if not transaction_serializer.is_valid():
                return Response(transaction_serializer.get_errors,
                                status=status.HTTP_400_BAD_REQUEST)
            transaction_serializer.save()
        expense_data['transaction'] = expense.transaction.pk

        # Create Attachments
        attachments = expense_data.get('attachments')
        if attachments and len(attachments) > 0:
            core_utils.create_attachments_from_data(
                expense,
                attachment_data=attachments,
                uploaded_by=self.request.user,
            )

        serializer = ExpenseUpdateSerializer(
            expense,
            data=expense_data,
            context={'request': request,
                     'profile': request.user_profile,},
            partial=True
        )
        if not serializer.is_valid():
            return Response(serializer.get_errors,
                            status=status.HTTP_400_BAD_REQUEST)

        # Handle updating payment line item based on
        # validated serializer data for expense
        payment_account = (expense_data.get('account') or
                           expense_data.get('account_unpaid'))

        # Return 400 if attempting to update account without paid flag
        if payment_account and not ('paid' in expense_data):
            return Response(
                {
                    'status': 'error',
                    'error': 'Cannot update account without setting '
                             'paid status.'
                },
                status=status.HTTP_400_BAD_REQUEST)

        # validate expected data and call utility to update payment lineitem
        if transaction_data and transaction_data.get('amount'):
            expense_data['amount'] = transaction_data.get('amount')
        serializer_obj = serializer.save()
        try:
            self.update_payment_lineitem(expense_data, serializer_obj)
        except ValueError:
            # This occurs when data is missing either `amount`
            # or `account`, or if `amount` is zero.
            return Response(
                {'error': 'Both "amount" and "account" must be specified '
                          'for posted expenses.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Return fully detailed serialization in response
        expense = expense_models.Expense.objects.get(pk=serializer_obj.id)
        detail_serializer = ExpenseDetailSerializer(expense)
#         detail_serializer = ExpenseDetailSerializer(
#             serializer.object, context={'request': request,
#                                         'profile': request.user_profile,}
#         )
        return Response(detail_serializer.data, status=status.HTTP_200_OK)

    def submit(self, request, *args, **kwargs):
        """
        Submit an expense for admin review.
        """
        # must set `self.object` for self.submit_expense()
        logger.info('Submitting expense')
        self.object = self.get_object()
        self.submit_expense()

        if not self.object.is_submitted:
            data = {
                'message': 'Error submitting expense.',
            }
            status = 400
        else:
            data = {
                'message': 'Expense successfully submitted.',
                'execreview': '',
                'is_submitted': self.object.is_submitted,
                'is_posted': self.object.is_posted,
            }
            status = 200
        return Response(data=data, status=status)

    def post(self, request, *args, **kwargs):
        """
        "Post" an expense to the books for executive review.
        """
        # must set `self.object` for self.post_expense()
        logger.info('Posting expense')
        self.object = self.get_object()

        if request.user_profile.is_admin() and not self.object.is_submitted:
            logger.info('Submitting as admin')
            self.submit_expense()

        logger.info('Posting expense')
        self.post_expense()
        # self.submit_expense()

        if not self.object.is_posted:
        # if not self.object.is_submitted:
            message = 'Error posting expense.'
            execreview = ''
            status = 400
        else:
            message = 'Expense successfully posted.'
            review = execreview_utils.get_latest_review(
                self.object, request.user_profile)
            execreview = BaseExecReviewSerializer(
                review,
                context={'profile': request.user_profile}
                ).data if review else ''
            status = 200

        return Response(data={'message': message,
                              'execreview': execreview,
                              'is_posted': self.object.is_posted,
                              'is_submitted': self.object.is_submitted},
                        status=status)

    def discussions(self, request, *args, **kwargs):
        """
        Create new discussion for this expense.
        """
        self.object = self.get_object()

        # call to Discussion API utility method to create
        # new Expense Discussion
        json_data, status_code = discussion_resource.post_discussion(
            self.object, request.user_profile, request.data, **kwargs)

        return Response(data=json_data, status=status_code)


class LineItemViewSet(Paginate,
                      ExpenseBaseViewSet):
    """
    For fetching line items.

    Note: inherited class `Paginate` must appear before ExpenseBaseViewSet.
    """
    serializer_class = LineItemSerializer

    def get_queryset(self, request):
        # fetch specially processed and filtered queryset
        view = expense_views.List(request=self.request)
        qs = view.get_queryset()

        qs.order_by('-date')

        # Get all records before a certain ID. This is used
        # for infinite scroll behavior in the mobile app.
        before_id = request.GET.get('before_id', -1)
        if validate_pos_num(before_id):
            qs = qs.filter(id__lt=int(before_id))

        # Load only a slice of the data.
        # This is also used for infinite scroll behavior in the mobile app.
        # We can use Python slices since Django's lazy loading will
        # only load the records for the slice we want.
        page = request.GET.get('page', 1)
        page_size = request.GET.get('page_size', 20)
        qs = slice_queryset(qs, page, page_size)

        # handle pagination, return corresponding object list
        # to be serialized
        return qs

    def list(self, request, *args, **kwargs):
        """
        Return line items matching query.
        """
        print(" >>>>>>>>", self.request)
        # TODO - remove print
        print(f'request.user: {self.request.user}')
        self.object_list = self.filter_queryset(self.get_queryset(self.request))
        serializer = self.get_serializer(self.object_list, many=True)
        return Response(serializer.data)

        # Comment out above return statement and uncomment this for testing lineitems API call in browser
        # return JsonResponse(serializer.data, safe=False)



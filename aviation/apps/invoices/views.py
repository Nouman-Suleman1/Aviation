"""
invoices views.
"""
from decimal import Decimal

from django import http
from django.core.exceptions import ObjectDoesNotExist
from django.urls import reverse, reverse_lazy
from django.db.models import Count, F, Q, Sum
from django.forms.models import inlineformset_factory
from django.http import Http404, HttpResponseRedirect
from django.views import generic
from django.utils.translation import gettext
from django.utils.timezone import now
from django.shortcuts import render, get_object_or_404

from actstream import action
from aviation.apps.services.decorators import check_service_level_invoicing
from jsonit.views import AJAXFormMixin, AJAXMixin

from aviation.apps.expenses.views import LINEITEM_ORDERING
from aviation.apps.invoices import models, forms, utils
from aviation.apps.invoices.decorators import invoice_view
from aviation.apps.lessees.forms import ExternalLesseeForm
from aviation.apps.account import views as core_views
from aviation.apps.core.search_filter import DateFilterMixin
from aviation.apps.core.utils import info
from aviation.apps.enterprise import models as enterprise_models
from aviation.apps.financial import models as financial_models
from aviation.apps.financial import utils as financial_utils
from aviation.apps.track import models as track_models
from aviation.apps.utils import changes, record_history
from aviation.apps.utils.db import distinct_sum
from aviation.apps.utils.db.multi_qs import SimpleMultiQuerySet
from aviation.apps.utils.forms import get_form_kwargs
from aviation.apps.utils.generic_views import AddOrEditView
from aviation.apps.services.mixins import ServiceLevelInvoiceMixin
from aviation.apps.utils.utils import is_ajax


class InvoiceMixin(object):
    """
    Base mixin class for invoice views.
    """
    model = models.Invoice
    context_object_name = 'invoice'
    invoice_sendable = False

    def get_displayable_lineitems(self):
        """
        Return the object's displayable lineitems, appended with any errors to
        each that would preclude this invoice from being sent.

        The lineitems are cached so that multiple calls to this method doesn't
        do any additional work.
        """
        if not hasattr(self, '_lineitems'):
            lineitems = utils.InvoiceInfo(self.object)\
                .get_displayable_lineitems()
            for lineitem in lineitems:
                form_data = forms.forms.model_to_dict(lineitem)
                lineitem.errors = forms.SendLineItem(data=form_data).errors
            self._lineitems = lineitems
        return self._lineitems


class InvoiceNumberMixin(object):
    """
    This mixin is to be used in classes that inherit from
    :class:``SingleObjectMixin``.  Instead of exposing the invoice ``pk``
    in the URL to determine the invoice to show, the client's invoice number
    will be used.
    """
    number_kwarg = 'number'

    def get_object(self, *args, **kwargs):
        """
        Get the invoice object
        """
        queryset = self.get_queryset().select_related('transaction')\
            .filter(number=self.kwargs.get(self.number_kwarg, None))

        try:
            obj = queryset.get()
        except ObjectDoesNotExist:
            raise Http404(
                gettext("No %(verbose_name)s found matching the query") %
                {'verbose_name': queryset.model._meta.verbose_name})

        # Does the user have specific global permission?
        if self.permission in self.request.user_profile.permissions_set:
            return obj

        # Check object permissions.
        if not self.check_permission(obj):
            raise Http404
        return obj


@check_service_level_invoicing
def add_invoice(request, invoice_id=None):
    """
    Add or edit an invoice using a function-based view.
    """
    obj = get_object_or_404(models.Invoice, pk=invoice_id) if invoice_id else None
    transaction = obj.transaction if obj else utils.create_invoice_transaction(commit=False)

    # Define inline formset
    lineitem_formset_class = inlineformset_factory(
        parent_model=financial_models.Transaction,
        model=financial_models.LineItem,
        formset=forms.LineItemFormSet,
        form=forms.LineItemForm,
        fk_name='transaction',
        extra=0,
        can_delete=True
    )

    # Prepare category and association querysets
    categories_used = []
    associations_used = []

    if obj:
        lineitems = utils.InvoiceInfo(obj).get_displayable_lineitems()
        for lineitem in lineitems:
            if lineitem.account:
                categories_used.append(lineitem.account.pk)
            if lineitem.tracked_object:
                associations_used.append(lineitem.tracked_object.pk)

    categories_used = list(set(categories_used))
    associations_used = list(set(associations_used))

    category_queryset = (
        financial_models.Account.objects.active_for_client(client=request.awarnys_client, include=categories_used)
        .filter(account_type=financial_models.Account.INCOME_TYPE)
        .extra(select={"lower_title": 'lower("financial_account"."title")'})
        .order_by("lower_title")
    )

    association_queryset = track_models.TrackedObject.objects.active_for_client(
        client=request.awarnys_client, include=associations_used
    )

    # Handle POST request
    if request.method == 'POST':
        form = forms.InvoiceForm(request.POST, instance=obj, client=request.awarnys_client)
        lineitem_formset = lineitem_formset_class(
            request.POST,
            instance=transaction,
            category_queryset=category_queryset,
            association_queryset=association_queryset,
            client=request.awarnys_client,
        )

        if form.is_valid() and lineitem_formset.is_valid():
            invoice = form.save(commit=False)

            # Save transaction instance and assign it to the invoice
            if not lineitem_formset.instance.pk:
                lineitem_formset.instance.save()
            invoice.transaction = lineitem_formset.instance

            # Handle deleted auto-created line items
            if obj:
                deleted_forms = lineitem_formset.deleted_forms
                auto_created_lineitem_pks = utils.InvoiceInfo(invoice).get_auto_created_lineitems().values_list('pk', flat=True)
                auto_created_deleted_forms = [
                    form for form in deleted_forms if form.instance.pk in auto_created_lineitem_pks
                ]

                if auto_created_deleted_forms:
                    new_invoice = (
                        models.Invoice.objects.exclude(pk=invoice.pk)
                        .most_recent_draft(
                            billing_from=invoice.billing_from, billing_to=invoice.billing_to
                        )
                    )
                    pks = [form.instance.pk for form in deleted_forms]
                    financial_models.LineItem.objects.filter(pk__in=pks).update(transaction=new_invoice.transaction)
                    new_invoice.recalculate_amount()

            # Save the invoice and line items
            lineitem_formset.save()
            invoice.save()

            if not obj:
                # Action logging for new invoice
                action.send(
                    request.user_profile, verb="create", action_object=invoice
                )
            else:
                # Record changes
                changes.record_changes(request, invoice, form, lineitem_formset, gettext("line item"))

                # Update invoicee on linked objects if billing_to has changed
                if "billing_to" in form.changed_data:
                    financial_models.LineItem.objects.filter(
                        invoice_charge__charge__transaction=invoice.transaction_id
                    ).update(invoicee=invoice.billing_to_id)
                    track_models.TrackedObject.objects.filter(
                        invoice_charge__charge__transaction=invoice.transaction_id
                    ).update(invoicee=invoice.billing_to_id)

            # Recalculate transaction total amount
            utils.set_invoice_transaction_amount(lineitem_formset.instance)
            return HttpResponseRedirect(invoice.detail_url())
    else:
        form = forms.InvoiceForm(instance=obj, client=request.awarnys_client)
        lineitem_formset = lineitem_formset_class(
            instance=transaction,
            category_queryset=category_queryset,
            association_queryset=association_queryset,
            client=request.awarnys_client,
        )

    # Prepare additional context for rendering
    user_list = [{"id": user.pk, "name": str(user)} for user in request.awarnys_client.profiles.all()]
    company_list = [
        {"id": company.pk, "name": company.name}
        for company in request.awarnys_client.companies.filter(active=True).order_by("name")
    ]

    lineitems = []
    automatic_charges = utils.InvoiceInfo(obj).get_automatic_charges() if obj else {}

    for lineitem in lineitem_formset.queryset.prefetch_related(
        "attachments",
        "tracked_object",
        "tracked_object__asset_used",
        "tracked_object__start_location",
        "tracked_object__end_location",
        "tracked_object__category",
    ):
        lineitem.amount = -lineitem.amount if lineitem.amount else 0
        item_data = lineitem.serialize()

        # Add charge info if the line item is a charge
        charge_type = "S"  # Standalone charge
        if lineitem.pk in automatic_charges:
            charge_info = utils.InvoiceInfo(automatic_charges[lineitem.pk])
            item_data["charge"] = charge_info.serialize()
            charge_type = charge_info.charge_type
        item_data["charge_type"] = charge_type
        lineitems.append(item_data)

    context = {
        "form": form,
        "lineitem_formset": lineitem_formset,
        "lineitems": lineitems,
        "user_list": user_list,
        "company_list": company_list,
        "allowed_categories": financial_utils.get_categories(
            request.awarnys_client, category_queryset, expense=False
        ),
    }

    return render(request, "invoices/form.html", context)


class Add(
    ServiceLevelInvoiceMixin,
    AJAXFormMixin,
    changes.RecordChanges,
    AddOrEditView
):
    """
    Add an invoice.
    """
    permission = 'edit'
    model = models.Invoice
    template_name = 'invoices/form.html'
    form_class = forms.InvoiceForm
    context_object_name = 'invoice'
    ajax_redirect = False

    def get_form(self, *args, **kwargs):
        """
        Setup the form and line item formset.
        """
        form = super(Add, self).get_form(*args, **kwargs)

        if form.instance.pk:
            transaction = form.instance.transaction
        else:
            transaction = utils.create_invoice_transaction(commit=False)

        form.fields['date_due'].initial = form.instance.date_due

        # Get all non-payment lineitems
        if self.object:
            lineitems = (utils.InvoiceInfo(self.object)
                         .get_displayable_lineitems())
        else:
            lineitems = []

        # Obtain all categories and associations used in lineitems.
        categories_used = []
        associations_used = []
        for lineitem in lineitems:
            if lineitem.account:
                categories_used.append(lineitem.account.pk)
            if lineitem.tracked_object:
                associations_used.append(lineitem.tracked_object.pk)

        categories_used = list(set(categories_used))
        associations_used = list(set(associations_used))

        # set the category querset
        self.category_queryset = (financial_models.Account.objects
            .active_for_client(client=self.request.awarnys_client,
                include=categories_used)
            .filter(account_type=financial_models.Account.INCOME_TYPE)
            .extra(select={
                'lower_title': 'lower("financial_account"."title")'})
            .order_by('lower_title')
            )

        # set the association queryset
        self.association_queryset = (track_models.TrackedObject.objects
            .active_for_client(client=self.request.awarnys_client,
                               include=associations_used)
            )

        self.lineitem_formset = self.get_inlineformset()(
            instance=transaction,
            category_queryset=self.category_queryset,
            association_queryset=self.association_queryset,
            client=self.request.awarnys_client,
            **get_form_kwargs(self.request))

        self.form = form

        return form

    def get_inlineformset(self):
        """
        Return the inline formset.
        """
        return inlineformset_factory(
            parent_model=financial_models.Transaction,
            model=financial_models.LineItem,
            formset=forms.LineItemFormSet,
            form=forms.LineItemForm,
            fk_name='transaction',
            extra=0, can_delete=True)

    def get_success_url(self):
        """
        URL to redirect to.
        """
        return utils.InvoiceInfo(self.object).detail_url()

    def get_form_kwargs(self):
        kwargs = super(Add, self).get_form_kwargs()
        kwargs['client'] = self.request.awarnys_client
        return kwargs

    def form_valid(self, form):
        """
        Handle saving the child formset and sending action/history items.

        Note, this could be an opportunity for a refactor, as this is very
        similar to what happens with Transactions.
        """
        if not self.lineitem_formset.is_valid():
            return self.form_invalid(form)

        # Are we adding or editing?
        obj = form.instance
        new = not obj.pk

        new_transaction = not self.lineitem_formset.instance.pk
        # Only use date_due if the payment type matches
        cd = form.cleaned_data

        # Set invoice date due.
        if cd['payment_terms'] == models.Invoice.SELECT_DATE:
            obj.date_due = cd['date_due']
        else:
            obj.date_due = None

        self.lineitem_formset.instance.save()
        if new_transaction:
            # Assign the newly created transaction to the invoice.
            obj.transaction = self.lineitem_formset.instance

        if not new:
            deleted_forms = self.lineitem_formset.deleted_forms
            auto_created_lineitem_pks = (
                info(obj).get_auto_created_lineitems()
                .values_list('pk', flat=True))
            auto_created_deleted_forms = [
                f for f in deleted_forms
                if f.instance.pk in auto_created_lineitem_pks]

            # Move all the deleted auto-created invoice lineitems to a new
            # invoice.
            if auto_created_deleted_forms:
                other_invoices = models.Invoice.objects.exclude(pk=obj.pk)
                new_invoice = other_invoices.most_recent_draft(
                    billing_from=obj.billing_from, billing_to=obj.billing_to)
                pks = []
                for lineitem_form in deleted_forms:
                    pks.append(lineitem_form.instance.pk)
                    # Avoid the line item actually getting deleted now, since
                    # it is just getting moved to a new invoice (i.e. "deleted"
                    # from this one).
                    lineitem_form.instance.delete = lambda *args, **kwargs: 1
                obj.transaction.lineitems.filter(pk__in=pks).update(
                    transaction=new_invoice.transaction)
                # Update the invoice transaction aggregate total.
                new_invoice.recalculate_amount()

        # Save the transaction's line items.
        self.lineitem_formset.save()

        response = super(Add, self).form_valid(form)

        if new:
            action.send(
                self.request.user_profile, verb='create',
                action_object=self.object)
        else:
            self.record_changes(
                form=form, formset=self.lineitem_formset,
                formset_item_name=gettext("line item"))

            if 'billing_to' in form.changed_data:
                # Update the invoicee on all linked expense lineitems to point
                # to the newly selected invoice recipient.
                financial_models.LineItem.objects.filter(
                    invoice_charge__charge__transaction=obj.transaction_id
                ).update(invoicee=obj.billing_to_id)

                # Update the invoicee on all linked trip legs to point
                # to the newly selected invoice recipient.
                track_models.TrackedObject.objects.filter(
                    invoice_charge__charge__transaction=obj.transaction_id
                ).update(invoicee=obj.billing_to_id)

        # recalculate the transaction total amount
        utils.set_invoice_transaction_amount(self.lineitem_formset.instance)

        return response

    def get_context_data(self, **kwargs):
        """
        Setup extra template context
        """
        context = super(Add, self).get_context_data()

        # user list
        user_list = []
        for user in self.request.awarnys_client.profiles.all():
            user_list.append({
                'id': user.pk,
                'name': str(user),
            })

        # company list
        company_qs = self.request.awarnys_client.companies.all()\
            .extra(select={'lower_name': 'lower(name)'})\
            .order_by('lower_name')\
            .filter(active=True)

        company_list = []
        for company in company_qs:
            company_list.append({
                'id': company.pk,
                'name': company.name
            })

        # The loop/appending is going to order the companies
        # backwards. Flip it around.
        company_list.reverse()

        lineitems = []

        automatic_charges = self.object.get_automatic_charges() \
            if self.object else {}
        for obj in (self.lineitem_formset.queryset
                    .prefetch_related(
                        'attachments',
                        'tracked_object',
                        'tracked_object__asset_used',
                        'tracked_object__start_location',
                        'tracked_object__end_location',
                        'tracked_object__category').all()):
            obj.amount = -obj.amount if obj.amount else 0
            lineitem = obj.serialize()

            # if this invoice line item is a charge, add charge info
            charge_type = 'S'  # standalone charge
            if obj.pk in automatic_charges:
                charge_info = info(automatic_charges[obj.pk])
                lineitem['charge'] = charge_info.serialize()
                charge_type = charge_info.charge_type
            lineitem['charge_type'] = charge_type
            lineitems.append(lineitem)

        return dict(context,
                    lineitem_formset=self.lineitem_formset,
                    user_list=user_list,
                    company_list=company_list,
                    lineitems=lineitems,
                    allowed_categories=financial_utils.get_categories(
                        self.request.awarnys_client,
                        self.category_queryset,
                        expense=False),
                    **kwargs
                    )


class Edit(InvoiceNumberMixin, Add):
    """
    Edit an existing invoice.
    """

    def get_queryset(self):
        """
        Limit the queryset to unsent invoices.
        """
        queryset = self.model.objects.for_client(self.request.awarnys_client)\
            .filter(transaction__date_transacted=None)
        return queryset


class List(ServiceLevelInvoiceMixin,
           core_views.PermissionMixin, DateFilterMixin, generic.ListView):
    """
    List of invoices
    """
    permission = 'edit'
    template_name = 'invoices/list.html'
    context_object_name = 'invoices'
    model = models.Invoice
    paginate_by = 50

    def get_queryset(self):
        """
        Return the queryset for this view.

        If the FilterForm is valid, the queryset will be filtered based on the
        choices in the form.
        """
        if getattr(self, 'queryset', None):
            return self.queryset

        queryset = self.model.objects.for_client(self.request.awarnys_client)

        query_dict = self.request.GET.copy()
        if self.request.GET.get('amount'):
            query_dict['amount'] = \
                financial_utils.normalize_amount(self.request.GET['amount'])

        self.filter_form = forms.FilterForm(
            profile=self.request.user_profile,
            client=self.request.awarnys_client,
            data=query_dict)

        # Optimize query.
        queryset = (
            queryset.select_related('transaction')
            .prefetch_related('billing_to', 'billing_from')
            # NOTE: Do not trust this annotation!
            #       Subsequent filtering may result in erroneous values.
            #       Pretty sure this is a known Django issue.
            .annotate(amount_paid=Sum('collections__transaction__amount'))
        )

        if self.filter_form.is_valid():
            queryset = self.filter_queryset(queryset, data=query_dict)
        else:
            #No results if filter form not valid
            self.queryset = queryset.none()
            return self.queryset

        if self.filter_form.cleaned_data.get('number'):
            self.base_queryset = queryset
        else:
            # Only continue with filtering if an invoice number was not given.
            filter_status = self.filter_form.cleaned_data.get('status')
            # voided is a special case for status filter. if selected,
            # kick out any invoices that don't have a void transaction
            if filter_status == 'voided':
                queryset = queryset.exclude(void=None)

            self.base_queryset = queryset

            if not filter_status:
                # If searching for invoices of a certain status, this part
                # doesn't matter and may confuse the DB with some cases having
                # two foreign keys to financial_transaction.  So only do this
                # special filtering if the user is not asking for a specific
                # type of invoice.

                # Order invoices thusly:
                # 1. Overdue invoices sorted by date chronologically with no
                #    date first
                # 2. draft invoices sorted by date chronologically with no
                #    date first
                # 3. Sent but not late invoices sorted by date chronologically
                # 4. Paid invoices sorted reverse chronologically with no date
                #    first
                # 5. Voided invoices sorted reverse chronologically with no
                #    date first

                # Filter down the queryset into sub-queries for each status
                # listed in the order list above starting with drafts then
                # chain them together with `SimpleMultiQuerySet`
                # TODO: Check the individual order_by of each query
                drafts = (queryset.filter(transaction__date_transacted=None)
                          .annotate(null_amount=Count('transaction__amount'))
                          .order_by('-null_amount', '-transaction__amount')
                          )

                # filter paid invoices before sent_not_late so we don't include paid
                # in sent_not_late queryset
                queryset = queryset.exclude(pk__in=[obj.pk for obj in drafts])
                paid = (
                    queryset.annotate(
                        amount_paid=Sum('collections__transaction__amount'))
                    .filter(
                        Q(transaction__amount__gt=F('amount_paid'))
                    )
                    .order_by(
                        '-transaction__transaction_invoice__date_due',
                        '-transaction__amount'
                    )
                )

                # filter voided invoices before overdue so overdue does not include
                # voided invoices
                queryset = queryset.exclude(pk__in=[obj.pk for obj in paid])
                voided = (
                    queryset.filter(void__isnull=False)
                    .order_by(
                        '-transaction__transaction_invoice__date_due',
                        '-transaction__amount'
                        )
                    )

                # filter overdue invoices
                queryset = queryset.exclude(pk__in=[obj.pk for obj in voided])
                overdue = (
                    queryset.filter(
                        Q(amount_paid=None) |
                        Q(transaction__amount__gt=F('amount_paid'))
                    )
                    .filter(transaction__transaction_invoice__date_due__lt=
                            now().date())
                    .exclude(
                        transaction__transaction_invoice__date_due__isnull=True
                        )
                    .order_by('transaction__transaction_invoice__date_due',
                              '-transaction__amount')
                    )

                # filter invoices that are sent but not laste
                queryset = queryset.exclude(pk__in=[obj.pk for obj in overdue])
                sent_not_late = (
                    queryset.filter(
                        transaction__date_transacted__isnull=False,
                        transaction__transaction_invoice__date_due__lt=
                        now().date())
                    .order_by(
                        '-transaction__transaction_invoice__date_due',
                        '-transaction__amount'
                        )
                    )

                # include any invoices remaining at the end of the chain
                queryset = queryset.exclude(pk__in=[obj.pk for obj in
                                                    sent_not_late])
                remainder = (
                    queryset
                    .order_by('-transaction__transaction_invoice__date_due',
                              '-transaction__amount')
                    )

                queryset = SimpleMultiQuerySet(querysets=[overdue,
                                                          drafts,
                                                          sent_not_late,
                                                          paid,
                                                          voided,
                                                          remainder])

        self.queryset = queryset
        return queryset

    def filter_queryset(self, queryset, data=None):
        """
        Filter the query based on results from the search/filter form.
        """
        # default to fetching data from filter form
        if not data:
            data = self.filter_form.cleaned_data

        missing_Q = Q()

        # default to empty list (to allow "if field in is_missing")
        is_missing = data.get('missing', [])

        if data.get('number'):
            queryset = queryset.filter(number=data.get('number'))
        else:
            queryset = self.filter_dates(
                queryset,
                start=data.get('date_reminder_range_start'),
                end=data.get('date_reminder_range_end'),
                field_name='date_send')

            queryset = self.filter_dates(
                queryset,
                start=data.get('date_sent_range_start'),
                end=data.get('date_sent_range_end'),
                field_name='transaction__date_transacted'
            )

            queryset = self.filter_dates(
                queryset,
                start=data.get('trip_date_range_start'),
                end=data.get('trip_date_range_end'),
                field_name='transaction__lineitems__usagecharges'
                           '__source__start_date',
                end_field_name='transaction__lineitems__usagecharges'
                           '__source__end_date'
            )

            if data.get('billing_to'):
                queryset = queryset.filter(
                    billing_to=data.get('billing_to')
                )

            if data.get('billing_from'):
                queryset = queryset.filter(
                    billing_from=data.get('billing_from')
                )

            fieldname = 'amount'
            amount = data.get(fieldname)
            if amount:
                queryset = queryset.filter(
                    transaction__amount=Decimal(amount)
                )
            elif fieldname in is_missing:
                missing_Q |= Q(transaction__lineitems__amount=None)
                missing_Q |= Q(transaction__amount=None)

            status = data.get('status')
            if status == 'draft':
                queryset = queryset.filter(transaction__posted=False)
            elif status:
                # Filtering by any other status limits the invoices to
                # complete ones.
                queryset = queryset.filter(transaction__posted=True)

            if status in ('late', 'paid', 'unpaid'):
                if status == 'paid':
                    queryset = queryset.filter(
                        transaction__amount__lte=F('amount_paid'))
                else:
                    # Unpaid and late use the same base filter
                    queryset = queryset.filter(
                        Q(transaction__amount__gt=F('amount_paid')) |
                        Q(amount_paid=None)
                    )
                    if status == 'late':
                        # Late invoices are unpaid and past the date due.
                        queryset = (
                            queryset.filter(transaction__transaction_invoice__date_due__lt=now())
                            .exclude(transaction__transaction_invoice__date_due__isnull=True)
                        )

            if data.get('trip'):
                queryset = queryset.filter(
                    Q(transaction__lineitems__tracked_object=
                      data.get('trip')) |
                    Q(transaction__lineitems__tracked_object__parent=
                      data.get('trip'))
                ).distinct()

            if data.get('aircraft'):
                aircraft = data.getlist('aircraft')
                queryset = queryset.filter(
                    transaction__lineitems__usagecharges__source__asset_used__in=
                    aircraft)\
                    .distinct()

            if data.get('passenger'):
                passenger = data.getlist('passenger')
                queryset = queryset.filter(
                    transaction__lineitems__usagecharges__source__passengers__pk__in=
                    passenger)\
                    .distinct()

            if 'description' in is_missing:
                missing_Q |= Q(description='')

            if (not data.get('aircraft') and
                    not data.get('passenger') and
                    not data.get('trip_date_range_start') and
                    not data.get('trip_date_range_end') and
                    'tracked_object' in is_missing):
                missing_Q |= Q(transaction__lineitems__tracked_object=None)

            if missing_Q:
                queryset = queryset.filter(missing_Q).distinct()

        return queryset

    def get_context_data(self, **kwargs):
        """
        Add additional variables to the template context
        """
        context = super(List, self).get_context_data(**kwargs)
        context['form'] = self.filter_form
        context['invoice_count'] = self.queryset.count()
        if context['invoice_count'] and self.filter_form.has_changed():
            # Calculate the unpaid amount.
            paid = (
                self.base_queryset.aggregate(total_paid=Sum('amount_paid'))
            )['total_paid']
            total = unpaid = distinct_sum(
                self.base_queryset, field_name='transaction__amount')
            if paid:
                unpaid -= paid
            context['unpaid'] = unpaid
            # Add the total amount in too.
            context['total'] = total

        if is_ajax(self.request):
            # Use snippet template
            self.template_name = 'invoices/includes/list.html'

        return context


class Detail(
        InvoiceNumberMixin, core_views.ObjPermissionMixin,
        InvoiceMixin, generic.DetailView):
    """
    Invoice detail page.
    """
    permission = 'view'
    template_name = 'invoices/detail.html'

    def get_object(self, *args, **kwargs):
        """
        Get the invoice object
        """
        obj = super(Detail, self).get_object(*args, **kwargs)
        invoice_info = utils.InvoiceInfo(obj)
        obj.errors = invoice_info.has_send_errors()
        return obj

    def get_queryset(self):
        """
        Limit the queryset to the current awarnys client
        """
        return self.model.objects.for_client(self.request.awarnys_client)

    def get_context_data(self, *args, **kwargs):
        data = super(Detail, self).get_context_data(**kwargs)
        lineitems = self.get_displayable_lineitems()\
                        .prefetch_related('attachments')
        automatic_charges = self.object.get_automatic_charges()
        for lineitem in lineitems:
            if lineitem.amount:
                # Invert the credit for display.
                lineitem.amount = -lineitem.amount
            if lineitem.pk in automatic_charges:
                lineitem.charge = info(
                    automatic_charges[lineitem.pk]).serialize()

        invoice_info = utils.InvoiceInfo(self.object)
        data['lineitems'] = lineitems
        data['can_send'] = invoice_info.can_send_invoice()[0]
        data['amount_owed'] = self.object.amount_owed()

        if self.object.is_sent():
            collections = [
                collection.transaction for collection in
                self.object.collections.order_by(
                    'transaction__date_transacted'
                )
            ]
            amount = self.object.transaction.amount
            for txn in collections:
                amount -= txn.amount
                txn.amount_owed = amount
            data['collections'] = collections
            data['activity'] = record_history.get_history(self.get_object())
        return data


class Delete(
        InvoiceNumberMixin, core_views.ObjPermissionMixin,
        AJAXMixin, generic.DeleteView):
    """
    Deletes an existing expense.
    """
    permission = 'delete'
    template_name = 'invoices/delete.html'
    model = models.Invoice

    def get_queryset(self):
        """
        Limit the queryset to invoices related to current client.
        """
        queryset = self.model.objects.for_client(self.request.awarnys_client)
        return queryset

    def get_success_url(self):
        """
        Return to the correct url.  If `next` is provided in the form
        redirect to that url else redirect to the invoice-list
        """
        if self.request.POST.get('next'):
            return self.request.POST.get('next')
        else:
            return reverse_lazy('invoice-list')

    def delete(self, request, *args, **kwargs):
        """
        Handle removing the transaction.
        """
        obj = self.get_object()
        invoice_info = info(obj)
        transaction = obj.transaction
        response = super(Delete, self).delete(request, *args, **kwargs)

        # Move all the auto-generated invoice lineitems to a new invoice.
        auto_created_lineitems = invoice_info.get_auto_created_lineitems()
        if auto_created_lineitems:
            other_invoices = models.Invoice.objects.exclude(pk=obj.pk)
            new_invoice = other_invoices.most_recent_draft(
                billing_from=obj.billing_from, billing_to=obj.billing_to)
            auto_created_lineitems.update(transaction=new_invoice.transaction)
            # Update the invoice transaction aggregate total.
            new_invoice.recalculate_amount()

        # The invoice transaction needs to be explicitly deleted too. This
        # won't contain any auto-created lineitems now.
        transaction.delete()
        return response


class Send(InvoiceNumberMixin, core_views.ObjPermissionMixin,
            InvoiceMixin, AJAXFormMixin, generic.edit.UpdateView):
    """
    Send an invoice.
    """
    permission = 'edit'
    template_name = 'invoices/send.html'
    form_class = forms.SendInvoiceForm

    def get_queryset(self):
        """
        Limit the queryset to unsent invoices.
        """
        queryset = self.model.objects.for_client(self.request.awarnys_client)\
            .filter(transaction__date_transacted=None)
        return queryset

    def get_object(self, *args, **kwargs):
        """
        Use an invoice form to append any errors that would preclude the
        invoice from being sent.
        """
        obj = super(Send, self).get_object(*args, **kwargs)
        # Get info about anything preventing this invoice from being sent.
        invoice_info = utils.InvoiceInfo(obj)
        obj.errors = invoice_info.has_send_errors()
        return obj

    def get_success_url(self):
        """
        URL to redirect to.
        """
        return utils.InvoiceInfo(self.object).detail_url()

    def get_form_kwargs(self):
        """
        Set client on the form.
        """
        kwargs = super(Send, self).get_form_kwargs()
        kwargs['client'] = self.request.awarnys_client
        return kwargs

    def form_valid(self, form):
        """
        Send an email with the invoice.
        """
        # ensure the invoice itself is truly valid
        if not utils.InvoiceInfo(self.object).can_send_invoice():
            return self.form_invalid(form)

        response = super(Send, self).form_valid(form)

        utils.create_receivable_lineitem(self.object, self.object.billing_from)
        sent = utils.send_invoice(self.object, self.request)
        if sent:
            action.send(
                self.request.user_profile, verb='sent-invoice',
                action_object=self.object)

        return response


class Collection(
        InvoiceNumberMixin, core_views.ObjPermissionMixin,
        AJAXFormMixin, generic.edit.UpdateView):

    """
    Record payment for an invoice.
    """

    model = models.Invoice
    permission = 'edit'
    template_name = 'invoices/collection.html'
    form_class = forms.CollectionForm

    def get_queryset(self):
        """
        Limit the queryset to sent invoices.
        """
        queryset = self.model.objects.for_client(self.request.awarnys_client)\
            .exclude(transaction__date_transacted=None)
        return queryset

    def get_success_url(self):
        """
        URL to redirect to.
        """
        return utils.InvoiceInfo(self.object).detail_url()

    def form_valid(self, form):
        """
        Record the payment.
        """
        response = super(Collection, self).form_valid(form)
        cd = form.cleaned_data
        invoice = self.object

        # create collection, return dictionary of success/failure
        details = utils.create_collection(invoice,
                                          self.request.user_profile, cd)
        return response


@invoice_view
def public_invoice(request, number, view_key):
    """
    View an invoice as a non-authenticated user.
    """
    invoice = models.Invoice.objects.get(number=number, view_key=view_key)

    invoice_info = utils.InvoiceInfo(invoice)
    lineitems = invoice_info.get_displayable_lineitems()
    automatic_charges = invoice.get_automatic_charges()
    lineitem_attachments = False

    for lineitem in lineitems:
        if lineitem.amount:
            # Invert the credit for display
            lineitem.amount = -lineitem.amount
        if lineitem.pk in automatic_charges:
            lineitem.charge = info(automatic_charges[lineitem.pk])
        if lineitem.attachments.count():
            lineitem_attachments = True

    context = {
        'invoice': invoice,
        'lineitems': lineitems,
        'lineitem_attachments': lineitem_attachments,
        'amount_owed': invoice.amount_owed(),
    }

    return render(request, 'invoices/public_view.html', context)


class BillingInfoAdd(core_views.PermissionMixin, AJAXFormMixin, AddOrEditView):
    """
    Add a :class:`BillingInfo` record for an external entity.
    """
    permission = 'edit'
    template_name = 'invoices/billing_info/form.html'
    form_class = ExternalLesseeForm
    ajax_redirect = False
    success_url = reverse_lazy('dashboard-dashboard')  # temporary

    def get_queryset(self):
        return enterprise_models.BillingInfo.objects\
            .for_client(self.request.awarnys_client)

    def get_form_kwargs(self):
        kwargs = super(BillingInfoAdd, self).get_form_kwargs()
        kwargs['client'] = self.request.awarnys_client
        return kwargs

    def get_json_details(self, details):
        """
        Return json details of the new BillingInfo record.
        """
        json_details = {}

        if self.object:
            json_details = {
                'pk': self.object.pk,
                'name': self.object.name,
                'is_company': self.object.is_company
            }

        json_details.update(
            super(BillingInfoAdd, self).get_json_details(details))
        return json_details


class Void(
        InvoiceNumberMixin, core_views.ObjPermissionMixin,
        AJAXFormMixin, generic.DetailView):
    """
    Voids an invoice.
    """
    permission = 'edit'
    template_name = 'invoices/void.html'
    ajax_redirect = True
    form_class = forms.VoidInvoice
    model = models.Invoice

    def setup_form(self, request):
        """
        Setup the form that creates the new transaction.
        """

        form_kwargs = {}

        if request.POST:
            form_kwargs = get_form_kwargs(request)

        form = self.form_class(**form_kwargs)
        self.form = form
        return form

    def get(self, request, *args, **kwargs):
        """
        setup the form
        """
        self.object = self.get_object()
        self.setup_form(request)
        return super(Void, self).get(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        """
        Setup the form on the POST request.
        """
        self.object = self.get_object()
        self.setup_form(request)

        if not self.form.is_valid():
            return self.get_json_response(
                self.render_to_response(self.get_context_data()))
        else:

            data = self.form.cleaned_data

            # void invoice and create history record
            utils.void_invoice(self.object, request, data)

            # determine fields to copy, create new invoice
            # and create "copied-charges" history record
            copy_all = bool(data.get('void_and_copy'))
            new_invoice = utils.copy_invoice(self.object,
                request, copy_all=copy_all)

            if copy_all:
                redirect = http.HttpResponseRedirect(
                    utils.InvoiceInfo(new_invoice).detail_url())
            else:
                redirect = http.HttpResponseRedirect(reverse('invoice-list'))
        return self.get_json_response(redirect)

    def get_queryset(self):
        """
        limit the queryset to non-voided invoices for the client and only
        invoices that have been sent.
        """
        return (self.model.objects
                .for_client(self.request.awarnys_client)
                .filter(void=None)
                .filter(transaction__posted=True)
                )

    def get_context_data(self, **kwargs):
        """
        Add the form to the context
        """
        return super(Void, self).get_context_data(
            form=self.form,
            **kwargs)


class EditExternalCompany(generic.edit.UpdateView):
    """
    Edit an external company
    """
    permission = 'edit'
    model = enterprise_models.BillingInfo
    template_name = 'companies/external_company_form.html'
    context_object_name = 'company'
    form_class = forms.ExternalBillingInfoForm

    def get_success_url(self):
        return reverse('billinginfo-edit-company', kwargs={
            'pk': self.object.pk})

    def get_form_kwargs(self, **kwargs):
        kwargs = super(EditExternalCompany, self).get_form_kwargs(**kwargs)
        kwargs['client'] = self.request.awarnys_client
        kwargs['is_company'] = True
        return kwargs

    def get_queryset(self, *args, **kwargs):
        qs = super(EditExternalCompany, self).get_queryset(*args, **kwargs)
        return qs.filter(client=self.request.awarnys_client)

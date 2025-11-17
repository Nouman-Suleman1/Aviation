from aviation.apps.invoices import models, forms, utils

def invoice_view(view_func):
    """
    Decorator to enhance a view function with InvoiceMixin-like behavior.
    """
    def wrapper(request, *args, **kwargs):
        # Add attributes similar to those in InvoiceMixin
        view_func.model = models.Invoice
        view_func.context_object_name = 'invoice'
        view_func.invoice_sendable = False

        def get_displayable_lineitems(obj):
            """
            Logic to get displayable line items, with errors appended.
            """
            if not hasattr(wrapper, '_lineitems'):
                lineitems = utils.InvoiceInfo(obj).get_displayable_lineitems()
                for lineitem in lineitems:
                    form_data = forms.forms.model_to_dict(lineitem)
                    lineitem.errors = forms.SendLineItem(data=form_data).errors
                wrapper._lineitems = lineitems
            return wrapper._lineitems

        # Bind the function to the wrapper
        view_func.get_displayable_lineitems = get_displayable_lineitems

        # Proceed to call the original view function
        return view_func(request, *args, **kwargs)

    return wrapper

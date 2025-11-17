$$.InvoiceFormAppView = $$.LineItemFormAppView.extend({
    /*
     * Handles Expense creation JavaScripts
     */

    lineItemViewClass: $$.InvoiceLineItemView,

    initialize: function (options) {
        $$.LineItemFormAppView.prototype.initialize.call(this, options);
        _.bindAll(this, 'checkPaymentTerms', 'lesseeAddSubmit',
            'lesseeAddSuccess','lesseeCancelForm');

        $('#id_payment_terms').on('change', this.checkPaymentTerms);
        $(document).on('submit', '#lessee-new-form', this.lesseeAddSubmit);
        
        $('.js-submit').on('click', function(e){
            e.preventDefault();

            $('.actions button').eq(0).click();
        });

        $(document).on('click', '#cancel-lessee-form', this.lesseeCancelForm);

        $('#id_date_send, #id_date_due').datepicker($$.datepickerSettings);

        //if date is empty (i.e., new invoice), default to today's date
        //must be in a timeout so that datepicker has time to initialize, since it's not a promise-generating operation we can tap into
        if ($('#id_date_send').val() == ''){
            $('#id_date_send').datepicker('setDate', new Date());
        }

        $('#id_billing_from').chosen({ disable_search: true });
        $('#id_billing_to').chosen({ disable_search: true });

        this.checkPaymentTerms();

        
    },

    checkPaymentTerms: function () {
        var paymentTerms = $('#id_payment_terms').val();
        if (paymentTerms === $('#id_payment_terms option:last').attr('value')) {
            $('.date-due').show();
        } else {
            $('.date-due').hide();
        }
    },

    //why not just use the actual validate function as triggered by backbone.Model.save()...
    validateForm: function () {
        var requiredFields = $('#id_billing_from, #id_billing_to')
                .find(':selected[value=""]'),
            isValid = requiredFields.length ? false : true;

        // reseet errors
        $('.error').removeClass('error');

        // add errors to each field
        _.each(requiredFields, function (item, key) {
            var $itemParent = $(item).parents('.field:first');

            $itemParent.addClass('error');
            if ($itemParent.find('.error-text').html() == ''){
                $itemParent.find('.error-text').hide();
            }
        }, this);

        return isValid;
    },

    save: function (e) {
        if (this.validateForm()) {
            // if valid, continue form submission
            $$.LineItemFormAppView.prototype.save.call(this, e);
        } else {
            e.preventDefault();
        }
    },

    lesseeCancelForm: function (e) {
        // close modal dialog
        $('#modal-container').dialog('close');

    },

    lesseeAddSubmit: function (e) {
        log('InvoiceFormAppView:lesseeAddSubmit');
        e.preventDefault();
        $$.ajaxSubmit(e.target, this.lesseeAddSuccess);
    },

    lesseeAddSuccess: function (data) {
        var selectNode;
        // don't do anything if there was an error
        // jsonit handles that
        if (!data.success) {
            return this;
        }

        // close modal dialog
        $('#modal-container').dialog('close');

        // add user to from/to select/autocomplete fields
        if (data.details.is_company) {
            selectNode = $('#id_billing_to optgroup[label=Companies]');
        } else {
            selectNode = $('#id_billing_to optgroup[label=Users]');
        }
        selectNode.append('<option value="'+data.details.pk+'">'+data.details.name+'</option>');
        selectNode.find('option[value='+data.details.pk+']').attr('selected', 'selected');
        //selectNode.trigger('change');
        selectNode.trigger('chosen:updated');
    }
});

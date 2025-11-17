$$.InvoiceDetailAppView = Backbone.View.extend({
    /*
     * Invoice Detail Page
     */

    el: $('#awarnys'),

    initialize: function (options) {
        _.bindAll(this, 'checkPaymentTerms');
        log('InvoiceDetailAppView:initialize');

        var view = this;

        $(document).on('change', '#id_payment_terms', this.checkPaymentTerms);

        $('#id_date_paid').prop('autocomplete', 'off');

        $(document).bind('modalDialog:loaded', function(){
            view.modalPostLoadOps();
        });

        $(document).bind('modalDialog:submitted', function(){
            var $amountField = $('#modal-container').find('#id_amount');
            $amountField.val($amountField.autoNumericGet());
        });

        //for scrolling comments into view; the masthead screws up the calculation by the browser so we have to give it a little boost.
        if (window.location.href.match('#') != null){
            setTimeout(function(){
                newScroll = $('body').scrollTop();

                $('body').animate({
                    scrollTop: newScroll - 95
                }, 500);
            }, 100);
        }

        //bind comment event
        $('.reply .actions').on('click', function(e){
            $$.events.trigger('comment:show-actions', e);
        });
    },

    modalPostLoadOps: function(){
        this.checkPaymentTerms();

        //set defaults
        var $amountField = $('#modal-container').find('#id_amount'),
            $dateField = $('#id_date_paid'),
            $receivedField = $('#id_received_from'),
            $commentsField = $('#id_comment'),
            amount = $('.js-amount').html().trim().slice(1),
            receivedFrom = $('.js-billed-to').html(),
            date = new Date();


        $amountField.val(amount);
        $receivedField.val(receivedFrom);
        

        setTimeout(function(){
            $dateField.datepicker('setDate', date);
        }, 100);

        $commentsField.focus();
    },

    checkPaymentTerms: function () {
        log('InvoiceDetailAppView:checkPaymentTerms');
        var paymentTerms = $('#id_payment_terms').val();
        if (paymentTerms === $('#id_payment_terms option:last').attr('value')) {
            $('#invoice-send-dialog .date-due').show();
        } else {
            $('#invoice-send-dialog .date-due').hide();
        }
    }

});

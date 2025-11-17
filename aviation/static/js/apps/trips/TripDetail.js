$$.TripDetailAppView = Backbone.View.extend({
    /*
     * Trip Detail page
     */

    el: $('#awarnys'),

    initialize: function (options) {
        this.options = options;
        
        this.expenseLoad(this.options.tripExpensesUrl);
        if (this.options.has_invoicing == true) {
            this.chargesLoad(this.options.tripChargesUrl);
        }

        //bind comment event
        $('.reply .actions').on('click', function(e){
            $$.events.trigger('comment:show-actions', e);
        });
    },

    //##expenseLoad
    //function to fire off xhr for loading trip expenses.
    expenseLoad: function (url) {
        log('expenseLoad');
        var view = this;

        $('#expense-list-wrapper').addClass('loading');

        $.get(url, view.expenseLoadSuccess);
    },

    //##expenseLoadSuccess
    //expenseLoad success callback.
    expenseLoadSuccess: function (response) {
        $('#expense-list-wrapper').removeClass('loading');

        $('#expense-list').html(response);

        var count = $('#expenses-table').attr('data-count');

        count = count ? count : 0;

        if(count <= 0) {
            $('#expense-list').html('No Expenses');
        }
        
        $('.js-expense-count').html(count);
    },

    //##chargesLoad
    //function to fire off xhr for loading trip expenses.
    chargesLoad: function (url) {
        log('chargesLoad');
        var view = this;

        $('#charges-list-wrapper').addClass('loading');

        $.get(url, view.chargesLoadSuccess);
    },

    //##chargesLoadSuccess
    //chargesLoad success callback.
    chargesLoadSuccess: function (response) {
        $('#charges-list-wrapper').removeClass('loading');

        var count = $('#charges-table').attr('data-count');

        count = count ? count : 0;

        if(count > 0) {
            $('#charges-list').html(response);
        } else {
            $('#charges-list').html('No Invoice Charges');
        }

        $('.js-charges-count').html(count);
    },

});

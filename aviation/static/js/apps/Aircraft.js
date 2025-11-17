$$.AircraftListAppView = Backbone.View.extend({

    el: $('#awarnys'),

    initialize: function (options) {
        $$.zebrafyTable('#aircraft-table');

        this.$('#inactive-aircraft-collapse').collapsible({
            expandText: 'Inactive aircraft',
            collapseText: "Inactive aircraft"
        });
    }
});

$$.AircraftDetailAppView = Backbone.View.extend({
    /*
     * Handles Expense creation JavaScripts
     */

    el: $('#awarnys'),

    events: {
        'click .receipt a': 'previewReceipt'
    },

    initialize: function (options) {
        _.bindAll(this, 'previewReceipt');
    },

    previewReceipt: function (e) {
        log('previewReceipt');
        var thumbSrc = $(e.target).data('attachment-thumb');
        var previewSrc = $(e.target).data('attachment-preview');

        if (!thumbSrc) {
            return this;
        }

        log('AircraftDetailAppView: previewSrc ' + previewSrc);
        var previewView = new $$.ImagePreviewView({
            id: 'receipt-viewer',
            fileSrc: e.target.href,
            thumbSrc: thumbSrc,
            previewSrc: previewSrc
        }).open();

        e.preventDefault();
    }
});



$$.AircraftFormAppView = Backbone.View.extend({
    /*
     * Handles Expense creation JavaScripts
     */

    el: $('#awarnys'),
    modal: undefined,

    events: {
        'click #has-purchase-information': 'toggleFieldset',
        'click #has-flight-information': 'toggleFieldset',
        'click #has-sale-information': 'toggleFieldset'
    },

    initialize: function (options) {
        _.bindAll(this, 'toggleFieldset');

        //make sure fieldset are visible/hidden by default
        _.each($('input[type="checkbox"]'), this.toggleFieldset);

        //datepickers
        $('#id_date_purchased, #id_date_sold').datepicker($$.datepickerSettings);

        //tooltips
        // $('label[title]', this.el).twipsy({
        //     placement: 'right',
        //     delayOut: 200
        // });

        //chosen since django forms has crappy field output
        $('.select.owner select').chosen({ disable_search: true });

        var $errors = $('.error');
            
        $.each($errors, function(idx, item){
            if ($(item).find('.error-text').html() == ''){
                $(item).find('.error-text').hide();
            }
        });

        $('#modal-message').dialog({ 
            autoOpen: false,
            width: 400,
            modal: true,
        });

        $('.lease-rate-help').click(function() {
            $('#modal-message').dialog('open')
        })

        $('#okay-button').click(function() {
            $('#modal-message').dialog('close')
        })
    },

    toggleFieldset: function (e) {
        /*
         * Show aditional info for Aircraft checkboxes
         */
        var node = e.target ? $(e.target) : $(e),
            fieldset = $('#' + node.data('target'));

        //
        // do nothing if the checkbox doesn't have a fieldset
        //
        if (!node.data('target')) {
            return this;
        }

        if (node.is(':checked')) {
            fieldset.show();
        } else {
            fieldset.hide();
        }

        return this;
    }

});

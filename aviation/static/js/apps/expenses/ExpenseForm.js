$$.ExpenseFormAppView = $$.LineItemFormAppView.extend({
    /*
     * Handles Expense creation JavaScripts
     */

    //TODO: IDEA!
    //What if we create a view property 'form' and populate it with an object that contains references to all form inputs?
    //(kind of irrelevant if we use modelbinder.)

    //ie:
    //form: {
    //  payment:    this.$el.find('.payment'),
    //  reimburse:  this.$el.find('.reimburse')    
    //}
    //
    //and so on.

    name: 'expenseFormAppView',
    lineItemViewClass: $$.ExpenseLineItemView,
    expenseDate: null,
    isSubmitted: false,
    isLocked: false,
    isSummed: false,

    events: {
        'click #expense-form-submit':                         'validate',
        'click #memorized-expense-form-submit':               'validate',
        'submit .line-item-form':                             'save',
        'click #new-lineitem-button':                         'addEmptyLineItem',
        'click #personal-reimbursement':                      'changeReimbursementField',
        'click .no-receipts input[type=checkbox]':            'changeReceiptsField',
        'blur .expense-amount input':                         'keyAmount',
        // 'click .use-memorized':                               'openMemorizedList',
    },

    keyAmount: function(event){
        log('ExpenseFormView:keyAmount');

        //excuse the ridiculous variable names... complex logic.
        var row = $(event.target).parents('tr:first'),
            lineItemsTotalNotEqualToExpenseTotal = $$.lineItems.getLineItemsTotal() !== this.$el.find('#id_amount').val();

        if (lineItemsTotalNotEqualToExpenseTotal){
            $$.events.trigger('lineItem:addEmpty');
        }
    },

    initialize: function (options) {
        var $noReceiptsReason = $('#no_receipts_reason'),
            view = this,
            initValues = this.getData(),
            paid = $('#id_paid').val();

        this.options = options;
        this.options.formChanged = false;
        this.options.saveAsDraft = false;
        this.options.nextUrl = null;
        this.options.useMemorizedModal = false;
        this.$noReceiptsReason = $noReceiptsReason;

        _.bindAll(this, 'calcSum', 'initializeLineItems', 'amountEqualsTotals', 'accountChange', 'lineItemsChanged',
            'getFirstLineItem', 'openRenameMemorized', 'openRenameMemorized', 'openMemorizedList', 'dialogOpen', 'dialogResize');


        //##BACKBONE EVENT BINDINGS

        $$.lineItems.on('add', this.lineItemsChanged);
        $$.lineItems.on('remove', this.lineItemsChanged);
        $$.lineItems.on('change', this.lineItemsChanged);

        //##DOM EVENT BINDINGS

        $('#id_amount').bind('change', this.calcSum).trigger('change');
        $('#id_paid').change(function () {
            var value = $(this).val(),
                node = $('#payment-information');
            if (value === 'True') {
                view.switchToPaid();
            } else {
                view.switchToUnpaid();
            }
        });

        if (paid === 'True') {
            this.$el.find('#payment-information').removeClass('unpaid').addClass('paid');
            this.$el.find('#unpaid .date input').val('');
            if (this.$el.find('#id_date_paid').val() == ''){
                this.$el.find('#id_date_paid').val($.datepicker.formatDate('yy-mm-dd', new Date()));
            }
        } else {
            view.switchToUnpaid();
        }

        $('#id_account').bind('change', this.accountChange).trigger('change');

        // handle save as draft flow
        $('#expense-form-draft-submit').on('click', function(){
            view.options.saveAsDraft = true;
        });

        $('#expense-form-draft-submit-bottom').on('click', function(){
            view.options.saveAsDraft = true;
        });

        $('.js-submit').on('click', function(e){
            e.preventDefault();

            $('#expense-form-submit').click();
        });

        $('#memorized-expense-form-submit-bottom').on('click', function(e){
            e.preventDefault();

            $('#memorized-expense-form-submit').click();
        });

        $('#memorized-expense-form-submit').on('click', function(e){
            e.preventDefault();
            view.handleMemorizeSubmit();
        });

        //##WIDGET ACTIVATION
        $('#expenses-new .payee input').autocomplete({ source: '/' + $$.settings.client + '/expenses/_payee_lookup/' });
        $('#id_date_paid, #id_date_due').datepicker($$.datepickerSettings);
        // this.$el.find('.line-item-delete').twipsy({ live: true });

        //##DOM MANIPULATION AND SETTINGS

        //if no_receipt_reason textarea is not empty/only default text
        if ($('.no-receipts input[type=checkbox]').attr('checked') === 'checked'){
            this.$el.find('.attachment .add').hide();
        }

        //this is hacky, i know, but there's conflicting logic
        this.changeReimbursementField({ init: true });

        $('.error-text, .li-errors .error').each(function(idx, itm){
            if ($(itm).html() == ''){
                $(itm).hide();
            }
        });

        //##OTHER INIT OPS
        $$.LineItemFormAppView.prototype.initialize.call(this, options);
        this.isSubmitted = options.isSubmitted;

        this.initializeFormFields();


        //##INIT MODALS
        // Set up name memorized expense modal
        $('#name-memorized-modal').dialog({
            autoOpen: false,
            width: 600,
            modal: true,
        });

        $('#cancel-name-button').click( function() {
            $('#id_memorized').prop('checked', false);
            $('#id_memorized_name').html('');
            $('#name-memorized-modal').dialog('close');
        });

        // needed for X close button
        $('#name-memorized-modal').on('dialogclose', function() {
            $('#id_memorized').prop('checked', false);
            $('#id_memorized_name').html('');
        });

        $('#save-button').click( function() {
            var $memorizedName = $('#memorized_name_input').val();
            if ($memorizedName !== '') {
                $('#id_memorized_name').val($memorizedName);
                view.memorizeExists();
            } else {
                $('.memorized-error-message').html('Please enter a valid memorized expense name.')
            }
        });

        // Set up rename memorized expense modal
        $('#rename-memorized-modal').dialog({
            autoOpen: false,
            width: 600,
            modal: true,
        });

        $('#leave-warning-modal').dialog({
            autoOpen: false,
            width: 500,
            modal: true,
        });

        $('#cancel-rename-button').click( function() {
            $('#rename-memorized-modal').dialog('close');
        });

        $('#rename-button').click( function() {
            var memorizedName = $('#memorized_rename_input').val();
            var memorizedId = parseInt($('#rename-button').attr('data-id'));
            if (memorizedName !== '') {
                view.renameMemorized(memorizedId, memorizedName);
            } else {
                $('.memorized-rename-error').html('Please enter a valid memorized expense name.')
            }
        });

        // Set up duplicate expense modal handlers
        $('#duplicate-memorized-modal').dialog({
            autoOpen: false,
            width: 700,
            modal: true,
        });

        $('#cancel-replace-button').click( function() {
            $('#duplicate-memorized-modal').dialog('close');
        });

        $('#replace-button').click( function() {
            view.replaceExpense();
            view.closeNameMemorized();
        });

        $('#create-button').click( function() {
            view.memorizeExpense();
            view.closeNameMemorized();
        });

        // set up delete memorized modal
        $('#memorized-delete-modal').dialog({
            autoOpen: false,
            width: 600,
            modal: true,
        });

        $('#cancel-delete-button').click( function() {
            $('#memorized-delete-modal').dialog('close');
        });

        $('#delete-button').click( function() {
            var memorizedId = parseInt($('#delete-button').attr('data-id'));
            view.deleteMemorized(memorizedId)
        });

        // set up overwrite warning modal
        $('#overwrite-warning-modal').dialog({
            autoOpen: false,
            width: 700,
            modal: true,
        });

        $('#cancel-use-memorized').click( function() {
            $('#overwrite-warning-modal').dialog('close');
        });

        $('#ok-use-memorized').click( function() {
            options.formChanged = false;
            view.openMemorizedList();
            $('#overwrite-warning-modal').dialog('close');
        });

        // set up success modal
        $('#memorize-success-modal').dialog({
            autoOpen: false,
            width: 700,
            modal: true,
        });

        $('#ok-success-memorized').click( function() {
            $('#memorize-success-modal').dialog('close');
        });
    
        // checks for
        $('form :input').change( function() {
            options.formChanged = true;
        });
       
        $('.add-association').click( function() {
            options.formChanged = true;
        });

        $('.use-memorized').click( function() {
            if(options.formChanged){
            options.useMemorizedModal = true;
            }
        });

        $('#id_no_receipt').on('change', function() {
            options.formChanged = $(this).is(':checked');
        });

        this.updateSubmitButtonState();
        $('form :input').change($.proxy(this.updateSubmitButtonState, this));

        $('a').on('click', function(e) {
            if (options.formChanged &&
                !($(this).hasClass('chosen-single')) &&
                !($(this).hasClass('add')) && !($(this).hasClass('button-add'))){
                e.preventDefault();
                if (options.useMemorizedModal) {
                    $('#leave-warning-modal').dialog('open');
                } else {
                    options.nextUrl = $(this).attr('href')
                    $('#leave-warning-modal').dialog('open');
                }
            }
        });

        $('#discard-button').on('click', function () { 
            $('#leave-warning-modal').dialog('close')
            if (options.useMemorizedModal) {
                view.openMemorizedList();
                options.useMemorizedModal = false;
            } else {  
                window.location.href = options.nextUrl;
                options.formChanged = false
            }
        })
        
        $("#continue-button").on("click", function() { 
            $("#leave-warning-modal").dialog('close')
        })
        // overwrite fields if memorized expense selected
        if (options.fromMemorized === true) {
            $('#id_date_due').val(options.initialData.date_due);
            $('#id_date_paid').val(options.initialData.date_paid);
            $('#id_check_number').val(options.initialData.number);
            $('#id_reimburse').prop('checked', false);
            $('#id_no_receipt').prop('checked', false);
            $('#id_memorized').prop('checked', false);
            $('#id_memorized_name').html('');
        }
    },

    initializeFormFields: function(){
        // Hide the account field if this expense has been submitted
        //wow, quite the variable list here. refactor?
        var target = $('#id_account'),
            accountText = "",
            selectedOption = $(target).find(':selected'),
            selectedOptionText = selectedOption.text(),
            selectedId = parseInt(selectedOption.val()),
            selectedLabel = $('<span class="field-account-payable-company" />'),
            paidTarget = $('#id_paid'),
            paidValue = paidTarget.val(),
            paidText = 'Unpaid',
            paidLabel = $('<span class="field-paid-value" />'),
            reimburseTarget = $('#id_reimburse'),
            unpaidTarget = $('#id_account_unpaid'),
            unpaidOption = $('option:selected', unpaidTarget),
            unpaidOptionText = unpaidOption.text(),
            unpaidLabel = $('<span class="field-account-payable-company" />');

        if(paidValue === 'True') {
            paidText = 'Paid';
        }

        /*
         * Display the name of the company used to pay
         */
        $('.field-account-payable-company').remove();
        if (selectedId) {
            /*
             * if this expense has been invoiced hide the account select
             * and display its value
             */
            if(this.options.isLocked) {
                accountText = selectedOption.parent('optgroup').attr('label') + ": " + selectedOptionText;
                selectedLabel.text(accountText).insertBefore(target);
                target.hide();
                paidLabel.text(paidText).insertBefore(paidTarget);
                paidTarget.hide();
                if(reimburseTarget.is(':checked')) {
                    $('#personal-reimbursement label').addClass('value');
                    reimburseTarget.hide();
                } else {
                    $('#personal-reimbursement').hide();
                }
                unpaidLabel.text(unpaidOptionText).insertBefore(unpaidTarget);
                unpaidTarget.hide();
            } else {
                accountText = selectedOption.parent('optgroup').attr('label');
                selectedLabel.text(accountText).insertBefore(target);
            }
            selectedLabel.text(accountText).insertBefore(target);
        }
    },

    initializeLineItems: function () {
        log('ExpenseForm:initializeLineItems');
        var firstLineItem = this.getFirstLineItem();
        $$.LineItemFormAppView.prototype.initializeLineItems.call(this);

        if ($('.line-item-date input').val() == ''){
            $('.line-item-date input').val($.datepicker.formatDate('yy-mm-dd', new Date()));
        }

        // add "multiple" option on invoicee select box
        this.$('#id_invoicee option:first')
            .after('<option class="multiple">Multiple</option>');
        this.lineItemsChanged();
    },

    //this kinda sucks, subviews may be in order, with events
    changeReimbursementField: function(opts){
        var view = this;

        //TODO: some of this nonsense could be eliminated if modelBinder was used to sync the form and the model
        function adminToggle(){
            if ($('#personal-reimbursement input').is(':checked')){
                view.$el.find('#payment-information').find('.payment').hide();
                if (!opts.init){
                    view.$el.find('#payment-information #id_paid').prop('selectedIndex', 1);
                    view.$el.find('#id_paid').change(); //same as switchToPaid in init, figure out what's necessary
                }
            } else {
                $('#personal-reimbursement input').removeAttr('checked');
                view.$el.find('#payment-information').find('.payment').show();
                if (!opts.init){
                    view.$el.find('#id_paid').change(); //same as switchToPaid in init, figure out what's necessary
                }
            }
        }

        function nonAdminToggle(){
            if ($('#personal-reimbursement input').is(':checked')){
                view.$el.find('#payment-information').hide();
                view.$el.find('#payment-information #id_paid').prop('selectedIndex', 1);
                view.$el.find('#id_paid').change();
            } else {
                $('#personal-reimbursement input').removeAttr('checked');
                view.$el.find('#payment-information').show();
                if (!opts.init){
                    view.$el.find('#id_paid').change(); //same as switchToPaid in init, figure out what's necessary
                }
            }
        }

        if ($$.settings.userIsAdmin){
            adminToggle();
        } else {
            nonAdminToggle();
        }
    },

    changeReceiptsField: function(){
        if ($('.no-receipts input[type=checkbox]').is(':checked')){
            this.$el.find('.attachment .add').hide();
        } else {
            this.$el.find('.attachment .add').show();
        }
    },

    switchToPaid: function(){
        this.$el.find('#payment-information').removeClass('unpaid').addClass('paid');
        this.$el.find('#unpaid .date input').val('');
        this.$el.find('#id_account_unpaid').prop('selectedIndex', 0).trigger('change');
        this.$el.find('#id_account').prop('selectedIndex', 0).trigger('change');
        this.$el.find('#id_date_paid').val($.datepicker.formatDate('yy-mm-dd', new Date()));
        this.$el.find('#id_date_paid').attr("disabled", false)
    },

    switchToUnpaid: function(){
        this.$el.find('#payment-information').removeClass('paid').addClass('unpaid');
        this.$el.find('#id_date_paid').val('');
        this.$el.find('#id_date_paid').attr("disabled", true)
    },

    accountChange: function (event) {
        /*
         * check if the selected bank account requires a check number field
         */
        var selectedOption = $('option:selected', event.target),
            selectedId = parseInt(selectedOption.val()),
            selectedLabel = $('<span class="field-account-payable-company" />');

        if (!$('#personal-reimbursement input').attr('checked')){
            if (_.indexOf($$.bankAccountPkList, selectedId) === -1) {
                $('.check-number', this.el).hide();
            } else {
                $('.check-number', this.el).show();
            }
            /*
             * Display the name of the company used to pay
             */
            $('.field-account-payable-company').remove();
            if (selectedId) {
                selectedLabel.text(selectedOption.parent('optgroup').attr('label'))
                    .insertBefore(event.target);
            }
        }
    },

    //
    // Calculate the sum of all line amounts
    // and check it against the expense amount
    //
    calcSum: function () {
        log('calcSum');
        var expenseAmount = parseFloat($('#id_amount').autoNumericGet()),
            lineItemsTotal = $$.lineItems.getLineItemsTotal(),
            amount,
            html = '';
        expenseAmount = expenseAmount.toFixed(2);

        // if lineItems != expense amount
        if (lineItemsTotal !== expenseAmount) {
            html = $('#expenseAmountErrorTemplate').tmpl({
                expenseAmount: $.autoNumeric.Format(null, expenseAmount),
                lineItemsTotal: $.autoNumeric.Format(null, lineItemsTotal)
            });
            $('.total-amount').html(html).data('total-sum', lineItemsTotal);

            // disable expense form submit
            if (this.isSubmitted) {
                $('#expense-form-submit, .js-submit').attr('disabled', 'disabled').addClass('disabled');
            }

            this.isSummed = false;
        } else {
            $('.total-amount').html('$' + $.autoNumeric.Format(null, lineItemsTotal))
                .data('total-sum', lineItemsTotal);

            if (this.isSubmitted) {
                $('#expense-form-submit, .js-submit').removeAttr('disabled').removeClass('disabled');
            }

            this.isSummed = true;
        }

        this.updateSubmitButtonState();
    },

    getFirstLineItem: function () {
        return $$.lineItems.find(function (lineItem) {
            return lineItem.get('deleted') !== true;
        });
    },

    lineItemsChanged: function (lineItem) {
        log('LineItemForm:lineItemsChanged');
        var firstLineItem = this.getFirstLineItem(),
            selectedInvoicee,
            invoicee;

        if (lineItem && lineItem.hasChanged('invoicee')) {
            log(lineItem.get('invoicee'));
        }

        if (this.$('.line-item-date input').eq(-1).val() == ''){
            this.$('.line-item-date input').eq(-1).val($.datepicker.formatDate('yy-mm-dd', new Date()));
        }

        this.calcSum();
    },

    amountEqualsTotals: function () {
        return $('.total-amount .error').length == 2 ? false : true;
    },

    openNameMemorized: function() {
        $('.memorized-error-message').html('');
        $('#name-memorized-modal').dialog('open');
    },

    closeNameMemorized: function() {
        $('#duplicate-memorized-modal').dialog('close');
        $('#name-memorized-modal').dialog('close');
    },

    openRenameMemorized: function(memorizedId, memorizedName) {
        $('.memorized-rename-error').html('');
        $('#rename-button').attr('data-id' , memorizedId);
        $('#memorized_rename_input').val(memorizedName);
        $('#rename-memorized-modal').dialog('open');
    },

    closeRenameMemorized: function() {
        $('#rename-memorized-modal').dialog('close');
    },

    renameMemorized: function(memorizedId, memorizedName) {
        axios.defaults.xsrfCookieName = 'csrftoken';
        axios.defaults.xsrfHeaderName = 'X-CSRFToken';

        axios.post($$.renameMemorizedUrl, {
            headers: {'Content-Type': 'application/json'},
            responseType: 'json',
            data: {
                client_slug: $$.settings.client,
                memorized_id: memorizedId,
                memorized_name: memorizedName
            },
            xsrfCookieName: 'csrftoken',
            xsrfHeaderName: 'X-CSRFToken'
        }).then((response) => {
            if(response.data.name_exists) {
                $('.memorized-rename-error').html('This name already exists, please try again.')
            } else {
                $('#rename-memorized-modal').dialog('close');
                this.openMemorizedList();
            }
        }).catch((err) => {
            console.error(err);
        })
    },

    openDeleteMemorized: function(memorizedId, memorizedName) {
	    $('#delete-button').attr('data-id' , memorizedId);
	    $('#memorized-to-delete').html(memorizedName);
	    $('#memorized-delete-modal').dialog('open');
    },

   deleteMemorized: function(memorizedId) {
        axios.defaults.xsrfCookieName = 'csrftoken';
        axios.defaults.xsrfHeaderName = 'X-CSRFToken';

        axios.post($$.deleteMemorizedUrl, {
            headers: {'Content-Type': 'application/json'},
            responseType: 'json',
            data: {
                memorized_id: memorizedId,
                client_slug: $$.settings.client,
            },
            xsrfCookieName: 'csrftoken',
            xsrfHeaderName: 'X-CSRFToken'
        }).then(() => {
            $('#memorized-delete-modal').dialog('close');
            this.openMemorizedList();
        }).catch((err) => {
            console.error(err);
        })
    },

    openMemorizedList: function(event) {
        // test to see if user has begun entering values and decides to begin 'use memorized' process
        // this is an edge case in the ux flow we have to account for
        // by generating a new modal that asks the user if they want to overwrite their current work        
        // if (this.options.formChanged == true) {
        //     event.preventDefault();
        //     $('#overwrite-warning-modal').dialog('open');
        // } else {
            var url = event ? event.currentTarget.href : $$.memorizedModalUrl;

            $('#memorized-list').addClass('loading');
            $.get(url, this.dialogOpen);

            return false;
        // }
	},

	dialogOpen: function (html) {
        log('dialogOpen');
        if (this.modal) {
            this.modal.remove();
        }
        this.modal = $(html).dialog({
            autoResize: true,
            autoOpen: true,
            dialogClass: 'memorized-modal',
            modal: true,
            resizable: false,

            close: function () {
                $(window).unbind('dialog:resize');
            },
			maxHeight: 500,
            width: 900
        });

        $('.rename-memorized').click((event) => {
            var target = $(event.target);
            var memorizedId = target[0].attributes['data-id'].value;
            var memorizedName = $(target[0].parentElement).siblings('td.memorized-name').html();
            this.openRenameMemorized(memorizedId, memorizedName);
        });

        $('.delete-memorized').click((event) => {
            var target = $(event.target);
            var memorizedId = target[0].attributes['data-id'].value;
            var memorizedName = $(target[0].parentElement).siblings('td.memorized-name').html();
            this.openDeleteMemorized(memorizedId, memorizedName);
        });

        $('#memorized-list').removeClass('loading');

        return this;
    },

	dialogResize: function (options) {
        log('ListView:dialogResize');
        this.modal.dialog('close').dialog('option', options).dialog('open');
    },

    handleMemorizeSubmit: function() {
        $('#id_memorized').prop('checked', true);
        if(this.validate()) {
            this.openNameMemorized();
        }
    },

    // checks if memorized expense already exists (checking for same payee and memorized expense name)
    memorizeExists: function() {
        var $payee = $('#id_payee').val();
        var $memorizedName = $('#id_memorized_name').val();

        axios.defaults.xsrfCookieName = 'csrftoken';
        axios.defaults.xsrfHeaderName = 'X-CSRFToken';

        if(this.validate()) {
            axios.post('/memorized-exists/', {
                headers: {'Content-Type': 'application/json'},
                responseType: 'json',
                data: {
                    client: this.options.initialData.client,
                    payee: $payee,
                    memorized_name: $memorizedName
                },
                xsrfCookieName: 'csrftoken',
                xsrfHeaderName: 'X-CSRFToken'
            }).then((response) => {
                if (response.data.name_exists === true) {
                    $('.memorized-error-message').html('This name already exists, please try again.')
                } else if (response.data.memorized_exists === true) {
                    $('#duplicate-memorized-modal').dialog('open');
                } else {
                    this.memorizeExpense();
                    this.closeNameMemorized();
                    // $('#memorized-expense-form-submit').click();
                }
            }).catch((err) => {
                console.error(err);
            })
        }
    },

    //  switch memorized flag on old expense records and save new expense record as memorized=true
    replaceExpense: function() {
        var $payee = $('#id_payee').val();
        var $memorizedName = $('#id_memorized_name').val();
        axios.defaults.xsrfCookieName = 'csrftoken';
        axios.defaults.xsrfHeaderName = 'X-CSRFToken';

        axios.post('/replace-memorized/', {
            headers: {'Content-Type': 'application/json'},
            responseType: 'json',
            data: {
                client: this.options.initialData.client,
                payee: $payee,
                memorized_name: $memorizedName
            },
            xsrfCookieName: 'csrftoken',
            xsrfHeaderName: 'X-CSRFToken'
        }).then(() => {
            this.memorizeExpense();
            $('#duplicate-memorized-modal').dialog('close');
        }).catch((err) => {
            console.error(err);
        })
    },

    memorizeExpense: function() {
        if(this.validate()) {
            // clean up any data that needs cleaning
            this.save();

            // get the form data
            var form = $('.line-item-form')[0];
            var data = new FormData(form);

            // make sure we treate the save as if its a new record on the backend
            data.set('lineitems-INITIAL_FORMS', 0);

            // send it over to the server
            $.ajax({
                type: "POST",
                enctype: 'multipart/form-data',
                url: $$.memorizeExpenseUrl,
                data: data,
                processData: false,
                contentType: false,
                cache: false,
                timeout: 600000,
                success: function (data) {
                    $('#memorize-success-modal').dialog('open');
                    console.log("SUCCESS : ", data);
                },
                error: function (e) {
                    console.log("ERROR : ", e);
                }
            });
        }

        return true;
    },

    validateFields: function (jQueryQ) {
        var validFields = true;
        var validLineItems = true;

        // reset error messages
        $('.expenses-error-message').html('');
        $('.line-item-error-message').html('');

        // check if we have an error message in the total
        if (!this.isSummed) {
            validLineItems = false;
        }

        // check if field is valid
        var topFields = jQueryQ.topFields;
        for (field in topFields) {
            if (topFields[field] === "#id_expensed_by"){
                if ($(topFields[field]).val() === '') {
                    validFields = false;
                }
            } else {
                if ($(topFields[field]).val() === '') {
                    validFields = false;
                }
            }
        }

        var lineItemfields = jQueryQ.lineItemfields
        for (field in lineItemfields) {
            if (lineItemfields[field] === ".category") {
                $(lineItemfields[field]).each(function (index, object) {
                    if ($(this).children('select').val() === '') {
                        validLineItems = false;
                    };
                });
            } else {
                $(lineItemfields[field]).each(function (index, object) {
                    if ($(this).val() === '') {
                        validLineItems = false;
                    }
                });
            }
        }

        return validFields && validLineItems;
    },

    validate: function () {
        if(this.options.saveAsDraft) {
            return true;
        }

        var query = {
            topFields : [
                '#id_payee',
                '[data-target="id_amount"]'
            ],

            lineItemfields : [
                '.category',
                '.line-amount'
            ]
        }

        if ($('#id_expensed_by').val() !== undefined) {
            query.topFields.push('#id_expensed_by')
        }

        if ($('#id_account').val() === "3") {
            query.topFields.push('#id_check_number')
        }

        if ($('#id_paid').val() === "True") {
            query.topFields.push('#id_date_paid', '#id_account')
        } else {
            query.topFields.push('#id_date_due', '#id_account_unpaid')
        }

        return this.validateFields(query);
    },

    updateSubmitButtonState: function() {
        // disable if not valid
        if (this.validate()) {
            $('#memorized-expense-form-submit').removeClass('disabled');
            $('#memorized-expense-form-submit-bottom').removeClass('disabled');

            $('#expense-form-submit').removeClass('disabled');
            $('#expense-form-submit-bottom').removeClass('disabled');

        // enable if valid
        } else {
            $('#memorized-expense-form-submit').addClass('disabled');
            $('#memorized-expense-form-submit-bottom').addClass('disabled');

            $('#expense-form-submit').addClass('disabled');
            $('#expense-form-submit-bottom').addClass('disabled');
        }
    }
});

$$.CompanyAppView = Backbone.View.extend({
    el: $('#company-index'),

    //element shortcuts/cache
    $filter: $('#company-filter'),

    events: {}, //once again, events hash is not used because we aren't using this view properly. modals should be split off. accounts should have own views, models

    templates: {
        accountAdd:     '#template-account-add',
        accountDelete:  '#template-account-delete',
        companyRow:     '#template-company-row'
    },

    initialize: function (options) {
        var view = this;

        _.bindAll(this,
            'accountAdd',
            'accountRemove',
            'companyAddCallback',
            'companyAddSubmit',
            'companyEditCallback',
            'companyEditSubmit',
            'companyNewModal',
            'filter',
            'showActiveCompanies',
            'showInactiveCompanies',
            'showError',
            'warningOk',
        );

        this.modalSettings = {
            modal: true,
            autoOpen: true,
            resizable: false,
            width: 500,
            minHeight: 100
        };

        //precompile templates manually since we can't inherit from genericView due to view/existing complexity
        $$.genericView.prototype.precompileTemplates.call(this);

        //company events
        $(document).on('click', '#company-add', this.companyNewModal);
        $(document).on('submit', 'form#companies-edit-form', this.companyEditSubmit);
        $(document).on('click', '#company-index tr', this.companyEditModal);
        $(document).on('submit', '#new-company-form', this.companyAddSubmit);
        $(document).on('change', '#company-filter', function(e){
            e.preventDefault();
            view.filter($(e.target).val());
        });
        $(document).on('click', '#delete-company-intent', this.deleteCompanyIntent);
        $(document).on('click', '#delete-company-no', this.deleteCompanyNo);
        $(document).on('click', '#delete-company-yes', this.deleteCompanyYes);

        //account events
        $(document).on('click', '.js-add-account', this.accountAdd);
        $(document).on('click', '.js-remove-account', this.accountRemove);
        $(document).on('click', '#ok-button', this.warningOk);

        this.$filter.chosen({ disable_search: true });

        this.showError();

        $$.events.trigger('page:rendered');
    },


    //TODO: these sections below should all be refactored into their own objects to avoid ridiculously long method names.


    //#Page-level/Filter Operations

    //##filter
    //toggles between inactive and active companies.
    filter: function(type){
        $('.js-company').hide();

        if (type === 'show_active'){
            this.showActiveCompanies();
        } else if (type === 'show_inactive'){
            this.showInactiveCompanies();
        } else {
            $('.js-company').show();
        }
    },

    //exactly.
    showInactiveCompanies: function () {
        $('.js-company').hide();
        $('.js-company.inactive').show();
        this.$filter.val('show_inactive');
    },

    //exactly.
    showActiveCompanies: function () {
        $('.js-company').hide();
        $('.js-company.active').show();
        this.$filter.val('show_active');
    },

    showError: function () {
        $('#warning-modal').dialog({
            autoOpen: true,
            width: 500,
            modal: true,
        });
    },

    //close the modal
    warningOk: function () {
        $('#warning-modal').dialog('close');
    },


    //#Company Operations


    //##companyEditModal
    //trigger modal opening and loading of modal window contents via ajax.
    //this is all such spaghetti that it's untestable. refactor TODO
    companyEditModal: function (e) {
        e.preventDefault();
        log('companyEditModal');

        var url = (e.target.nodeName !== 'tr') ? $(e.target).parents('tr').attr('data-href') : $(e.target).attr('data-href');

        $('#modal-container').load(url, function(){
            $$.ajaxModalCallback(arguments);
            $('#modal-container').find('select').chosen({
                disable_search: true,
                width: '200px' //width must be declared here or chosen will render the hidden selects with a width of 0
            });

            // $('.js-remove-account').twipsy({
            //     placement: 'right',
            //     delayOut: 200
            // });
        });
    },

    //##companyNewModal
    //trigger modal opening and loading of modal window contents via ajax.
    companyNewModal: function (e) {
        e.preventDefault();
        var url = $(e.target).attr('href');
        $('#modal-container').load(url, function(){
            $$.ajaxModalCallback(arguments);
            $('#modal-container').find('select').chosen({
                disable_search: true
            });
        });
    },

    //##companyAddSubmit
    //submit company addition form via ajax.
    companyAddSubmit: function (e) {
        e.preventDefault();
        log('CompanyAppView:companyAddSubmit');
        $$.ajaxSubmit(e.target, this.companyAddCallback);
    },

    //##companyEditSubmit
    //submit company edit form via ajax.
    companyEditSubmit: function (e) {
        e.preventDefault();
        log('CompanyAppView:companyEditSubmit');
        $$.ajaxSubmit(e.target, this.companyEditCallback);
    },

    //##companyAddCallback
    //process response to ajax form request to add a company.
    companyAddCallback: function (data) {
        log('CompanyAppView:companyAddCallback');
        var $newRow = $(this.templates.companyRow(data.details)),
            companyList = this.$el.find('table tbody'),
            companyNames = [],
            idx;

         //grab value of name and compare to determine the insertion index
         //todo FACTOR OUT, people and categories do this same sorting
        companyNames.push(data.details.name.toLowerCase());
        companyList.find('tr').each(function(idx, itm){
            companyNames.push($(itm).first('td').find('a').text().toLowerCase());
        });
        idx = companyNames.sort().indexOf(data.details.name.toLowerCase()) - 1;
        if (idx > -1){
            $newRow.insertAfter(companyList.children().eq(idx));
        }
        else {
            companyList.prepend($newRow);
            $('#company-list-table').show();

        }

        // close modal dialog
        $('#modal-container').dialog('close');

        this.$filter.change();
        return this;
    },

    //##companyEditCallback
    //process response to ajax form request to edit a company.
    companyEditCallback: function (data) {
        // navigation node for this company
        var $company = $('#company-nav-' + data.details.pk),
            $newRow;

        // don't do anything if there was an error
        // jsonit handles that
        if (!data.success) {
            return this;
        }

        //if company was deleted, remove the node
        if (data.details.deleted){
            $company.remove();
        } else {
            $newRow = $(this.templates.companyRow(data.details));
            $company.replaceWith($newRow);
        }

        // close modal dialog
        $('#modal-container').dialog('close');
        this.$filter.change();

        return this;
    },

    deleteCompanyIntent: function(){
        var confirm_div = $('#delete-company-confirm');
        confirm_div.toggleClass('hide');

        // Hide the update and cancel buttons
        $('#edit-company-submit').toggleClass('hide')


    },
    deleteCompanyNo: function(){
        var confirm_div = $('#delete-company-confirm');
        confirm_div.toggleClass('hide');

        // Hide the update and cancel buttons
        $('#edit-company-submit').toggleClass('hide');
        var del_checkbox = document.getElementById('id_delete');
        del_checkbox.checked = false;
    },
    deleteCompanyYes: function(){
        var del_checkbox = document.getElementById('id_delete');
        del_checkbox.checked = true;

        var co_edit_form = document.getElementById('companies-edit-form');
        co_edit_form.submit();
    },



    //#Account Operations

    //##accountRemove
    //initiate request to remove an account, and delete the row on a successful response.
    accountRemove: function(e){
        var view = this,
            $totalForms = $('#id_accounts-TOTAL_FORMS'),
            totalForms = parseInt($totalForms.val(), 10),
            $targetItemRow = $(e.target).parents('tr'),
            $target = ($(e.target).hasClass('pictogram')) ? $(e.target).parents('.js-remove-account') : $(e.target);
            //$$.genericView.getData() might work here:
            if (! $targetItemRow.hasClass('js-new')){
                deleteData = {
                    name: $targetItemRow.find('[name*="id"]').attr('name'),
                    id: $targetItemRow.find('[name*="id"]').val(),
                    company: $targetItemRow.find('[name*="company"]').val(),
                    title: $targetItemRow.find('[name*="title"]').val(),
                    idx: $targetItemRow.find('[name*="id"]').attr('name').split('-')[1]
                };
                $deleteRow = this.templates.accountDelete(deleteData);
            }
            else {
                $deleteRow = null;
            }


        e.preventDefault();

        var deleteRow = function($targetItemRow, $deleteRow) {
            $targetItemRow.find('[data-toggle="tooltip"]').each(function(idx, itm) {
                //$(itm).twipsy('hide');
            });
            //check: is it a newly added (i.e. like lineitem, not saved)? if so, no request
            if (!$targetItemRow.hasClass('js-new')){
                //swap it for deleted item template
                $targetItemRow.replaceWith($deleteRow);
            } else {
                var $totalForms = $('#id_accounts-TOTAL_FORMS'),
                    totalForms = parseInt($totalForms.val(), 10);
                $totalForms.val(totalForms - 1);
                $targetItemRow.remove();
            }
        };

        //is it the last item? if so, FORBIDDEN!
        if ($('.account-item').length > 1){
            //is it deletable?
            if ($targetItemRow.attr('data-deletable') !== 'false'){
                //is it a payable type, but NOT the last 'payable' type?
                if ($targetItemRow.attr('data-payable') == 'true'){
                    if ($('.account-item[data-payable="true"]').length > 1) {
                        deleteRow($targetItemRow, $deleteRow);
                        // If only one payable remains, remove its delete button
                        var $accountsPayable = $('.account-item[data-payable="true"]');
                        if ($accountsPayable.length == 1) {
                          $accountsPayable.find('a.js-remove-account').remove();
                        }
                    }
                } else {
                    deleteRow($targetItemRow, $deleteRow);
                }
            }
        } else {
            //do we want to message about this? and the other three scenarios above?
        }
    },

    //##accountAdd
    //renders a new account input row into the formset
    accountAdd: function(e){
        //get total forms
        var $totalForms = $('#id_accounts-TOTAL_FORMS'),
            totalForms = parseInt($totalForms.val(), 10),
            companyId = $('#id_accounts-0-company').val(),
            has_invoicing = $("#companies-edit-form").attr("data-has-invoicing"),
            $newRow = $(this.templates.accountAdd({
                idx: totalForms,
                company_id: companyId,
                editable: true,
                has_invoicing: has_invoicing
            }));

        e.preventDefault();

        $('.js-accounts-table').append($newRow);
        $newRow.find('select').chosen({ disable_search: true });

        $totalForms.val(totalForms + 1);

        // $('.js-remove-account').twipsy({
        //     placement: 'right',
        //     delayOut: 200
        // });
    }
});

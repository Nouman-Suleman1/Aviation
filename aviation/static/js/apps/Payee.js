$$.PayeeAppView = Backbone.View.extend({

    el: $('#payee-list'),

    events: {
        'click #payee-rename-button':       'payeeRename',
        'click .js-payee-search-button' :   'payeeSearch',
        'click input[type=checkbox]':       'enableButton',
        'keyup #id_name':                   'enableButton'
    },

    initialize: function (options) {
		_.bindAll(this,
            'payeeSearch',
            'payeeRename',
            'payeeRenameSubmitCallback',
            'payeeSearchSubmitCallback');

        // This is page load and there are no payees so hide rename form
        $('.payee-rename').hide();
    },

    enableButton:function (e) {
        // Disable rename submit button until any checkbox is checked
        var checkboxes = $("#payee-table-body input[type='checkbox']:checked"),
            submitButton = $('#payee-rename-button'),
            nameField = $('#id_name')

        // show the rename form if any payee is selected
        if (checkboxes.length > 0) {
            $('.payee-rename').show();
        } else {
            $('.payee-rename').hide();
        }

        // disable button until something is entered in the form field
        if (checkboxes.length > 0 && nameField.val().length > 0) {
            submitButton.removeAttr('disabled');
        } else {
            submitButton.prop('disabled', true);
        }
    },

    payeeSearch:function (e) {
        e.preventDefault();
        // hide the rename form in the case that this is a secondary search
        $('.payee-rename').hide();
		this._payeeSearch();
    },

    payeeRename: function (e) {
        e.preventDefault();
    
        var newPayeeName = $('#id_name').val();
        console.log('New Payee Name:', newPayeeName); 
        var url = $('#payee-rename-form').attr('action'),
            view = this,
            payees = document.getElementsByName('payee'),
            payeesSelected = [];
    
        if (newPayeeName.replace(/\s/g, "") == "") {
            console.warn('No new payee name provided');
            return this;
        }
    
        for (var i = 0; i < payees.length; i++) {
            if (payees[i].checked) {
                payeesSelected.push(payees[i].id);
            }
        }
    
        $.ajax({
            type: 'post',
            url: url,
            headers: {
                'X-CSRFToken': $.cookie('csrftoken')
            },
            data: {
                payees: payeesSelected,
                name: newPayeeName
            },
            traditional: true,
            success: function (data) {
                console.log('AJAX Response:', data); 
                view.payeeRenameSubmitCallback(data, newPayeeName, e); 
            },
            error: function (jqXHR, textStatus, errorThrown) {
                console.error('AJAX Error:', textStatus, errorThrown); 
            }
        });
    },
    
    payeeRenameSubmitCallback: function (data, newPayeeName) {
        log('payeeAppView:payeeFormSubmitCallback');
        var view = this;
    
        if (!data || data.success === false) {
            console.error('Rename failed:', data ? data.error : 'No response');  
            return this;
        }
    
        if (newPayeeName) {
            $('#payee-search').val(newPayeeName); 
        } else if (data.details && data.details.name) {
            $('#payee-search').val(data.details.name); 
        } else {
            console.warn('Details are missing in response:', data); 
        }
        view._payeeSearch(newPayeeName);  
    
        return this;
    },
    
    payeeSearchSubmitCallback: function (response) {
        log('payeeAppView:payeeSearchSubmitCallback');    
        $('.index.view').removeClass('loading');        
        $('#payee-table-body').empty().html(response);
    },
    
    _payeeSearch: function (searchQuery) {
        var searchInput = searchQuery || $('#payee-search').val();  
        
        $('.index.view').addClass('loading'); 
        $.ajax({
            type: 'GET',
            url: $('#payee-search-form').attr('action'),  
            data: {
                q: searchInput 
            },
            success: function (response) {
                this.payeeSearchSubmitCallback(response); 
            }.bind(this),
            error: function (jqXHR, textStatus, errorThrown) {
                console.error('Search failed:', textStatus, errorThrown);
                $('.index.view').removeClass('loading');  
            }
        });
    }      
});
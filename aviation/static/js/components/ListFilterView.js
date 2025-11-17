$$.ListFilterAppView = Backbone.View.extend({
    el: $('#search-filter-form'),

    events: {
        'click .clear':             'clearForm',
        'change #id_missing':       'isMissingSelection'
    },

    timeoutId: null,
    lastSearch: '',

    //inherit this from $$.genericView without extending that object for complicated reasons.
    highlightTerm: function(args) { return $$.genericView.prototype.highlightTerm.call(this, args) },

    //##initialize
    //standard Backbone initialize function. Called when view is instantiated.
    initialize: function (options) {
        _.bindAll(this, 'clearForm', 'searchLoad', 'searchLoadSuccess', 
                        'setPayee', 'setLocation', 'fieldChange');

        //##GLOBAL EVENT BINDINGS
        $$.events.on('payee:selected', this.setPayee);

        this.model = new Backbone.Model(this.$el.serializeObject());
        this.model.on('change', this.fieldChange);
        this.modelBinder = new Backbone.ModelBinder();
        this.modelBinder.bind(this.model, this.el);

        //##DOM OPS

        //widgets
        $('.date input').datepicker($$.datepickerSettings);

        //location autocomplete
        $('#location-autocomplete').autocomplete({
            source: $$.locationsUrl,
            select: this.setLocation,
            open: this.highlightTerm,
            minLength: 2,
            focus: function(e, ui){
                e.preventDefault();
                $('#id_location, #location-autocomplete').val(ui.item.label);
            }
        }).blur(function (e) {
            //make sure we reset location when the user deletes the the location filter contents
            if ($(e.target).val().length == 0) {
                $('#id_location').val('').trigger('change', e);
            }
        });
        
        //trigger change event on all form fields so they get saved on this.model
        $('select, input', this.el).trigger('change');
        this.$('select.chosen').trigger('chosen:updated');
        
        //wire up 'view all' links in the
        $('.view').on('click', '.js-clear', this.clearForm);

        //why is it being called so late?
        this.delegateEvents();

        this.setupImagePreview();

        // the default behavior of the enter key is to submit the form.
        // remap enter to tab so we don't clear the form by pressing enter
        $('#search-filter-form input').keydown( function(e) {
            var key = e.charCode ? e.charCode : e.keyCode ? e.keyCode : 0;
            if(key == 13) {
                e.preventDefault();
                var inputs = $(this).closest('form').find(':input:visible');
                inputs.eq( inputs.index(this)+ 1 ).focus();
            }
        });

        //beat it into submission
        $('.persist-state').each(function(idx, itm){
            if ($(itm).val() !== '' && $(itm).val() !== null){ //watch out for nulls from chosen.js inputs!
                $(itm).addClass('active');
                if ($(itm).hasClass('chosen')){
                    $(itm).siblings('.chosen-container').find('.chosen-choices').addClass('active');
                }
            } else {
                $(itm).removeClass('active');
            }
        });

        $('#id_billing_from').children('option:first-child').html('Invoice By')

        $('.extra-filter-field').css('display', 'none');

        function expandForm(e) {
            e.preventDefault();
            // show rest of form if not shown
            $('#advanced-filter-button').children('span').toggleClass('advanced-filter-arrow-up advanced-filter-arrow-down');
            $('#search-filter-form-bottom').toggle();
            $('.extra-filter-field').toggle();
        }

        $('#advanced-filter-button').click(expandForm);

        $$.events.trigger('page:rendered');
    },

    //##fieldChange
    //handler/controller to determine whether we are receiving input from the is:missing field or not.
    fieldChange: function(model){
        if (!('missing' in model.changed)){
            this.isMissingToggle(model);
        }

        if(model.attributes.trip_date_range_end != null && model.attributes.trip_date_range_start != null){
            ds = new Date(model.attributes.trip_date_range_start)
            de = new Date(model.attributes.trip_date_range_end)
            if(ds.getTime() > de.getTime()){
            	alert("End Date Must Be Greater than Start Date")
            	return true
            }
            else{
                this.search(model);
            }
        }
        
        this.search(model);
    },

    setupImagePreview: function () {
        $('td.receipt a[data-receipt-preview]').imgPreview({
            containerID: 'receipt-previewer',
            preloadImages: true,
            distanceFromCursor: {top: 10, left: 'auto'},
            dataAttr: 'receipt-preview'
        });
    },

    //##setLocation
    //special handler to for location autocomplete, we need to do some extra work to make it play nicely.
    setLocation: function (e, ui) {
        var data = this.$el.serialize();
        $('#id_location').val(ui.item.value); 
        $('#location-autocomplete').val(ui.item.label);
        $('#id_location').trigger('change');
        return false;
    },

    //##setPayee
    //special handler to for payee autocomplete, we need to do some extra work to make it play nicely.
    setPayee: function (e, ui) {
        var data = this.$el.serialize();
        $('#id_payee').val(ui.item.value); 
        $('#payee-autocomplete').val(ui.item.label);
        $('#id_payee').trigger('change');
        return false;
    },

    //##clearForm
    //clear all input and associated widgets within the search filter form.
    clearForm: function (e) {
        var $inputs = this.$('input'),
            $chosenSelects = this.$('select.chosen'),
            $defaultOption = this.$('select option[value=""]'),
            $selects = this.$('select').not('.chosen');

        //clear inputs if it was not the enter key that triggered this handler.
        if (e.which !== 1 || e.type == 'click'){
            if ($inputs.length) {
                $inputs.val('').trigger('change');
            }
            if ($defaultOption.length) {
                $defaultOption.attr('selected', 'selected');
                $chosenSelects.val('').trigger('change').trigger('chosen:updated');
                $selects.val('').trigger('change');
            }
        }

        this.$el.find('.active').removeClass('active');

        e.preventDefault();

        this.search(this.model);
    },

    //##search
    //this is really more of a controller method than anything else. searchLoad does the heavy lifting.
    search: function (model) {
        log('search');

        var data = this.$el.serialize(),
            isChosen,
            isAutocomplete,
            $field,
            fields = [],
            $target,
            modelValue = '';

        for (var field in model.changed){
            if (field !== ''){
                $field = $('[name="' + field + '"]');
                $target = $('#id_missing').find('option[value="' + field + '"]');
                modelValue = model.get(field);

                //if this is not a chosen.js styled input, add the active class regularly
                //if it IS a chosen input, find the sibling (element that is actually displayed) and add the class there. 
                isChosen = $field.siblings('.chosen-container').length !== 0;
                isAutocomplete = $field.siblings('.ui-autocomplete-input').length !== 0;

                if (isChosen){
                    $target = $field.siblings('.chosen-container').find('.chosen-choices');
                }

                if (isAutocomplete){
                    $target = $field.siblings('.ui-autocomplete-input');
                } 

                if ($field.siblings('.ui-autocomplete-input').length == 0 && $field.siblings('.chosen-container').length == 0){
                    $target = $field;
                }

                
                if (modelValue !== 'undefined' && modelValue !== null && modelValue.length > 0){
                    $target.addClass('active');
                    $target.css('color', '#4f4f4f')
                } else {
                    $target.removeClass('active');
                    $target.css('color', '#a9a9a9')
                } 
            }
        }

        //don't run a search if no data has really changed.
        if (this.lastSearch != data){
            this.searchLoad(data);
        }
    },

    //##searchLoad
    //function to fire off xhr for searching.
    searchLoad: function (data) {
        log('searchLoad');
        var url = window.location.href,
            view = this;

        $('.index.view').addClass('loading');

        if (this.timeoutId) {
            clearTimeout(this.timeoutId);
        }

        this.timeoutId = setTimeout(function(){ 
            view.lastSearch = data;
            $.get(url, data, view.searchLoadSuccess); }, 
        500);
    },

    //##searchLoadSuccess
    //searchLoad success callback.
    searchLoadSuccess: function (response) {
        $('.index.view').removeClass('loading').html(response);

        this.setExpensesTooltip();

        this.setupImagePreview();
    },

    //##isMissingSelection
    //handler for selection of a missing criteria.
    isMissingSelection: function(e){
        e.preventDefault();
        

        var fieldName = typeof $(e.target).val() === 'string' ? [$(e.target).val()] : $(e.target).val(),
            view = this;

        //TODO: refactor to work based only on update, not selecting all fields and resetting.
        //perhaps model event binding? 
        //restore autocompletes
        this.$el.find('.disabled').filter('.ui-autocomplete-input')
            .removeAttr('disabled')
            .removeClass('disabled')
            .autocomplete('enable');
        //restore the rest of the fields
        this.$el.find('.disabled').removeAttr('disabled').trigger('chosen:updated').removeClass('disabled');

        //check for null, chosen plugin returns null when the field is empty.
        if (fieldName !== null){
           $.each(fieldName, function(idx, itm){
                var $field, $fields;

                //different situations for different pages, not enough reason to subclass yet
                //again, dependency management could easily resolve this mess
                switch ($$.page.category){
                    case 'expenses':
                        $field = itm !== 'date_transacted' ? view.$el.find('[name="' + itm + '"]') : view.$el.find('#id_expense_date_range_start, #id_expense_date_range_end');
                    break;

                    case 'trips':
                        $field = itm !== 'dates' ? view.$el.find('[name="' + itm + '"]') : view.$el.find('.hasDatepicker');    
                    break;

                    default:
                        $field = view.$el.find('[name="' + itm + '"]');
                    break;
                }
                    
                //special case for expense associations
                if (itm === 'tracked_object'){
                    $fields = view.$el.find('[name="aircraft"], [name="passenger"], [name="trip_date_range_start"], [name="trip_date_range_end"]');
                    $fields.each(function(idx, itm){
                        view.disableField($(itm));
                    });
                } else {
                    view.disableField($field);
                }
            });
        }
    },

    //##disableField
    //disable a passed in input field and any widget controls associated with it.
    disableField: function($field){
        $field.addClass('disabled').attr('disabled','disabled').val(''); 

        //handle widget updates
        //chosen
        if ($field.hasClass('chosen')){
           $field.trigger('chosen:updated'); 
        }
        
        //date pickers
        if ($field.hasClass('hasDatepicker')){
            $field.addClass('datepickerDisabled');
        }

        //autocompletes
        if ($field.hasClass('js-autocomplete')){
            $field.siblings('.ui-autocomplete-input').attr('disabled','disabled').addClass('disabled').autocomplete('disable');
        }
    },

    //##toggleEligibility
    //used to determine if two paired fields (most often occurring as date range fields) are eligible for toggling the is:missing menu choice based on related field values.
    toggleEligibility: function(val1, val2){
        var disable = false;

        //if field1 and field2 are empty, enable
        if (val1 === '' && val2 === ''){
            disable = false;
        }

        //if field1 or field2 have a value, disable
        if (val1 !== '' || val2 !== ''){
            disable = true;
        }

        return disable;
    },

    //##isMissingToggle
    //toggles an option on or off based on field input in other filter fields
    isMissingToggle: function(model){
        var fieldName,
            targetName,
            $target,
            $field;

        for (var field in model.changed){
            $field = $('[name="' + field + '"]');
            $target = $('#id_missing').find('option[value="' + field + '"]');

            if ($field.val() !== '' && $field.val() !== null){
                this.disableIsMissingOption($target);
            } else {
                this.enableIsMissingOption($target);
            }
        }
    },

    //##disableIsMissingOption
    //exactly what it says. UI.
    disableIsMissingOption: function($target){
        $target.attr('disabled','disabled');
        $('#id_missing').trigger('chosen:updated');
    },

    //##enableIsMissingOption
    //exactly what it says. UI.
    enableIsMissingOption: function($target){
        $target.attr('disabled',false);
        $('#id_missing').trigger('chosen:updated');
    },

    setExpensesTooltip: function() {
        // set tooltips on expenses
        var titleMap = {
            '1': 'a trip',
            '2': 'a trip',
            '3': 'an aircraft',
            '16': 'an overhead'
        }

        $('.association-img').each(function () {
            var titleVal = $(this).attr('value');
            $(this).prop('title', 'Expense associated with ' + titleMap[titleVal] + '.')
        })
    }
});
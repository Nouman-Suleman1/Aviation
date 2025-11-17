$$.ExpenseFilterView = $$.ListFilterAppView.extend({
	//##dateFieldHandler
    //special handler for toggling missing options on/off for 'expensed on' date inputs.
    dateFieldHandler: function(fieldName){
		var targetName = (fieldName.match('expense_date_range') === null) ? fieldName : 'date_transacted',
            m = this.model,
            $target = $('#id_missing').find('option[value="' + targetName + '"]');

        if (targetName === 'date_transacted'){
            if (this.toggleEligibility(m.get('expense_date_range_end'), m.get('expense_date_range_start'))){
                this.disableIsMissingOption($target);
            } else {
                this.enableIsMissingOption($target);
            }
        }
	},

    isMissingToggle: function(model){
        var fieldName,
            targetName,
            $target,
            $field;

        for (var field in model.changed){
            fieldName = field;
        }

        $field = $('[name="' + fieldName + '"]');

        //so does location, and other autocompletes.
        if (fieldName === 'location' || fieldName === 'payee'){
            targetName = $field.prev().name;
        } else {
            targetName  = fieldName;
        }

        if (fieldName.match('expense_date') !== null ){
            this.dateFieldHandler(fieldName);
        } else if (fieldName.match('aircraft') !== null || fieldName.match('passenger') !== null || fieldName.match('trip_date') !== null){
            this.trackedObjectHandler(fieldName);
        } else {
            $$.ListFilterAppView.prototype.isMissingToggle.call(this, model);
        }
    },

    //##trackedObjectHandler
    //special handler for toggling missing options on/off for association fields inputs.
    trackedObjectHandler: function(fieldName){
        //passenger, trip_date_range_start, aircraft
        var targetName = 'tracked_object',
            $target = $('#id_missing').find('option[value="' + targetName + '"]'),
            m = this.model;

        //if any one of these has a value, toggle option off.
        //if none of these has a value, toggle option on.
        if (m.get('trip_date_range_start') || m.get('trip_date_range_end') || m.get('passenger') || m.get('aircraft')){
            this.disableIsMissingOption($target);
        } else {
            this.enableIsMissingOption($target);
        }
    }
});
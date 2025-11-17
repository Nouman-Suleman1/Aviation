$$.TripFilterView = $$.ListFilterAppView.extend({
    //##dateFieldHandler
    //special handler for toggling missing options on/off for 'trip date range' date inputs.
	dateFieldHandler: function(targetName){
		var targetName = 'dates'; 
        if (this.toggleEligibility(this.model.get('trip_date_range_start'), this.model.get('trip_date_range_end'))){
            $target = $('#id_missing').find('option[value="' + targetName + '"]');
            this.disableIsMissingOption($target);
        } else {
            $target = $('#id_missing').find('option[value="' + targetName + '"]');
            this.enableIsMissingOption($target);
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

        if (fieldName.match('date') !== null ){
            this.dateFieldHandler(fieldName);
        } else {
            $$.ListFilterAppView.prototype.isMissingToggle.call(this, model);
        }
    }
});
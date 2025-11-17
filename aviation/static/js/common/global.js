/*
 * Currency input plugin
 */
$('input[name="currency[amount]"]').currencyInput().trigger('blur');

//TODO: make into more formal global 'init', hopefully with a BB.View
$(document).ready(function() {
    $('html.modernizr-touch header .collapsible-trigger').show();
    $('section.simple-collapsible').simpleCollapsible();
    $('.chosen').chosen();
    $('.chosen-no-search').chosen({ disable_search: true });
    $('.no-js').removeClass('no-js');

    /* this is hackalicious, but it's the only way to make this work... */
    var disobedientFields = [
    	'#id_date_sent_range_start',
    	'#id_date_sent_range_end',
    	'#id_amount',
    	'#id_number',
    	'#location-autocomplete'
    ];

    $.each(disobedientFields, function(idx, itm){
    	$(itm).addClass('persist-state');
    });

    $$.events.on('page:rendered', function(){
        $('.persist-state').persistState({ autoRestore: true });
        $('.persist-state').trigger('chosen:updated').trigger('change');
    });

    function closeAccountWindow(e){
        if (!$(e.target).hasClass('js-account-flyout') && !$(e.target).hasClass('js-user-name')){
            $('.js-account-flyout').hide();
            $(document).off('click', closeAccountWindow);
        }
    }

    $('.js-user-name').on('click', function(){
        $('.js-account-flyout').show();
        $(document).on('click', closeAccountWindow);
    });

    
});

$.fn.selectRange = function(start, end) {
    if(!end) end = start; 
    return this.each(function() {
        if (this.setSelectionRange) {
            this.focus();
            this.setSelectionRange(start, end);
        } else if (this.createTextRange) {
            var range = this.createTextRange();
            range.collapse(true);
            range.moveEnd('character', end);
            range.moveStart('character', start);
            range.select();
        }
    });
};

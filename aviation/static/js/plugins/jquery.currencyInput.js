(function($){

    $.fn.currencyInput = function(){

        var populateInput = function (event) {
            var fakeInput = $(event.target),
                input = $('#' + fakeInput.data('target'));

            input.val(fakeInput.val().replace(/,/g, '')).trigger('change');
        }

        var init = function(index, elem) {
            $(elem).bind('keyup', populateInput);
            //
            // make this element autoNumeric and trigger formatting
            //
            $(elem).autoNumeric().trigger('keyup');
        };

        this.each(init);

        return this;
    };

})(jQuery);

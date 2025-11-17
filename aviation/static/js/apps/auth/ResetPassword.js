$$.ResetPasswordAppView = Backbone.View.extend({
    /*
     * Sign In
     */
    
    el: $('#forgot-password'),
    
    events: {
        'submit form': 'submit'
    },
    
    initialize: function (options) {
        _.bindAll(this, 'getURLParameter', 'submit');
        
        // check if there's an initial email value field on the url
        if (!$('#id_email').val() && this.getURLParameter('email')) {
            $('#id_email').val(this.getURLParameter('email'));
        }
    },
    
    getURLParameter: function(name) {
        return decodeURIComponent((RegExp('[?|&]' + name + '=' + '(.+?)(&|#|;|$)').exec(location.search)||[,""])[1].replace(/\+/g, '%20'))||null;
    },
    
    submit: function () {
        log('Login:submit');
        var valid = true,
            emailInput = $('#id_email');
            
        // reset errors
        $('#error-messages').hide();
        $('#error-messages li').remove();
        $('.field.error').removeClass('error');
        
        if (!emailInput.val()) {
            valid = false;
            emailInput.parent('.field').addClass('error');
        }
        
        if (valid) {
            $('form').addClass('loading');
        }
        
        return valid;
    }
    
});
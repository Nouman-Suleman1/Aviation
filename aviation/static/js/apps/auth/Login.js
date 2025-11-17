$$.LoginAppView = Backbone.View.extend({
    /*
     * Sign In
     */
    
    el: $('#sign-in'),
    
    events: {
        'submit form': 'submit',
        'click #password-reset': 'passwordReset'
    },
    
    initialize: function (options) {
        $("#login-button").prop("disabled",false);
        _.bindAll(this, 'submit', 'passwordReset');

        $('#awarnys-learn-more').hover(function () {
            $('#awarnys-version small').fadeIn();
        }, function () {
            $('#awarnys-version small').fadeOut();
        });
    },
    
    submit: function (e) {
        $("#login-button").prop("disabled",true);
        log('Login:submit');
        var valid = true,
            emailInput = $('#id_email'),
            pwInput = $('#id_password');
            
        // reset errors
        $('#error-messages').hide();
        $('#error-messages li').remove();
        $('.field.error').removeClass('error');
        
        if (!emailInput.val()) {
            valid = false;
            emailInput.parent('.field').addClass('error');
            ("#login-button").prop("disabled",false);
        }
        
        if (!pwInput.val()) {
            valid = false;
            pwInput.parent('.field').addClass('error');
            ("#login-button").prop("disabled",false);
        }
        
        if (valid) {
            $('form').addClass('loading');
        }
        
        return valid;
    },
    
    passwordReset: function (event) {
        var email = $('#id_email').val(),
            url = $(event.target).attr('href');
        
        if (email) {
            url += '?email=' + encodeURIComponent(email);
        }
        
        window.location.href = url;
        
        event.preventDefault();
        
        return this;
    }
    
});

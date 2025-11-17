

(function () {

    /*

    Ajax modal forms
    ================

    Give an <a> a class of 'ajax-modal' and it will retrieve the
    url via an ajax GET and put it in a facebox.

    The form will POST via ajax, expecting a django-jsonit response.

    Errors reported in the json response will highlight the rows, and all
    errors are removed on any subsequent submit.

    Takes the required form context as the first argument.
    Takes a custom argument `invokeCustomFunc` which gets processed at the
    end of the POST success callback.

    Example:

        ajax_submit(this, function(data){
            if(data.success){
                $('#profile-list').prepend(data.extra_context.edit_form);
            }
        });
    */


    function ajaxSubmit(formContext, invokeCustomFunc) {

        var form = formContext,
            groupErrors = $(form).hasClass('group-errors');

        $('.error-message', form).html('').hide();
        $('.error', form).removeClass('error');

        $(document).trigger('modalDialog:submitted');

        var formData = $.post(form.action, $(form).serialize(), function(data) {
            if (data.success) {
                if (data.redirect) {
                    window.location = data.redirect;
                    return true;
                } 
            } else {
                if (data.details.form_errors) {
                    log('ajaxSubmit:errors');
                    var errorList;
                    if (groupErrors) {
                        errorList = $('.error-message', form);
                    }
                    _.each(data.details.form_errors, function(errors, fieldId) {
                        var prefix = '',
                            $label = $('label[for='+fieldId+']'),
                            $node = $('#'+ fieldId, form);


                        if ($label.length) {
                            prefix = $label.text() + ': ';
                        }

                        //highlight field with error classes

                        //to account for radios and such
                        if ($node.length == 0){
                            $node = $('input[id*="' + fieldId + '"]');
                        }
                        if (!$node.hasClass('field')) {
                            $node = $node.parents('.field');
                        }
                        $node.addClass('error');
                        $node.find('.error-text').html(errors[0]).css('display', 'inline-block');

                        if (prefix) {
                            return;
                        }

                        if (groupErrors) {
                            // show only non-field-errors
                            _.each(errors, function(error, key) {
                                $('.error-message', form).show();
                                $('.error-message', form).append($('<p>').text(prefix + error));
                            });
                        } else {
                            var errorList = $('<ul class="errorlist"></ul>');
                            if (fieldId === '__all__') {
                                var width = $('.form-row:first', form).width();
                                errorList.addClass('all').show().width(width - 20);
                                $('.body', form).append(errorList);
                                $('.innerErrorBody', form).append(errorList);
                                $('.error-message', form).show();
                            }
                            $.each(errors, function(index, error) {
                                errorList.append($('<li></li>').text(error));

                                $('.error-message', form).append($('<p>').text(error));
                            });
                        }
                    });
                }
            }

            if (data.messages) {
                _.each(data.messages, function (message) {
                    $$.messages.add(message);
                });
            }

            var response = invokeCustomFunc ? invokeCustomFunc(data) : null;
            return false;
        });
        return false;
    };

    $(document).on('submit', '#modal-container form.ajax-submit', function() {
        return ajaxSubmit(this);
    });

    $(document).on('click', 'a.ajax-modal', function() {
        $("#modal-container").load(this.href, $$.ajaxModalCallback);
        return false;
    });

    $(document).on('click', '#modal-container .footer .cancel', function () {
        $('#modal-container').dialog('close');
        return false;
    });

    $$.ajaxSubmit = ajaxSubmit;

})();

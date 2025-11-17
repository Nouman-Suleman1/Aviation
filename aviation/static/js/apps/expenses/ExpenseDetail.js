function getCookie(name) {
    var cookieValue = null;
    if (document.cookie && document.cookie != '') {
        var cookies = document.cookie.split(';');
        for (var i = 0; i < cookies.length; i++) {
            var cookie = cookies[i].trim();
            // Does this cookie string begin with the name we want?
            if (cookie.substring(0, name.length + 1) == (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

$$.ExpenseDetailAppView = $$.TrackedObjectAppView.extend({
    /*
     * Expense Detail Page
     */

    el: $('#awarnys'),

    events: {
        'click .js-post':       'post',
        'click .js-approve':    'approve',
        'click .js-unapprove':  'unapprove'
    },

    initialize: function (options) {
        _.bindAll(this, 'paidAccountChange', 'markAsPaidSubmit',
                  'markAsPaidSubmitCallback');

        this.bankAccountPkList = options.bankAccountPkList;
        this.userProfiles = options.userProfiles;
        this.isSubmitted = options.isSubmitted;
        this.isPosted = options.isPosted;
		this.isPaid = null;

        $(document).on('change', '#id_account', this.paidAccountChange);
        $(document).on('submit', '#expenses-mark-as-paid-form', this.markAsPaidSubmit);

        $(document).bind('modalDialog:loaded', function(){
            $dateField = $('#expenses-mark-as-paid-form #id_date_transacted');
            $dateField.val($.datepicker.formatDate('yy-mm-dd', new Date()));
        });

        $$.TrackedObjectAppView.prototype.initialize.call(this, options);

        //for scrolling comments into view; the masthead screws up the calculation by the browser so we have to give it a little boost.
        if (window.location.href.match('#') != null){

            setTimeout(function(){
                var hash = window.location.hash.slice(1),
                    newScroll = $('a[name=' + hash + ']').offset().top;;


                    if (!localStorage[window.location.pathname + "simpleCollapsed"] || !JSON.parse(localStorage[window.location.pathname + "simpleCollapsed"]).comments){
                       $('.comments header').click();
                       //set here to make sure item is viewable before obtaining distance, otherwise it's 0
                       newScroll = $('a[name=' + hash + ']').offset().top;
                    }


                $('body,html').animate({
                    scrollTop: newScroll - 95
                }, 500);
            }, 400);
        }

        // Disable submit ('complete') button after click
        $('.complete-button').on('submit', function(){
    	    $('.complete-button').attr("disabled", true);
	    });

		this.button_status_update();
    },

	button_status_update: function(){
		//enable approve button if this is an executive reviewer with a requested review
		this.$el.find('.js-approve').hide();
		this.$el.find('.js-unapprove').hide();
		console.log('Updating status button', $$.page, this);
		if ('review' in $$.page && $$.page.review !== '') {
			if ($$.page.review.status === 'approved') {
				this.changeStatus('Approved');
				if ($$.page.review.action_url) {
					$('.js-unapprove').show();
				}
			}
			else {
				this.changeStatus('- In Review');
				if ($$.page.review.action_url) {
					$('.js-approve').show();
				}
			}

            if (this.isPosted && !this.isPaid) {
                $('.mark-as-paid.button').show();
            }
		}
		else {
			if (this.isSubmitted) {
				this.changeStatus('- Submitted')
			}
			else {
				this.changeStatus('- Draft');
			}
		}
	},

    post: function(e){
        var url = $(e.target).parents('form').attr('action'),
            view = this;

        e.preventDefault();
        submit_data={
            'csrfmiddlewaretoken': $('[name="csrfmiddlewaretoken"]').val(),
        };

        //this should really be happening on the model, but there isn't one for this page yet.
        $.ajax(url, { method: 'POST', headers: {
            'X-CSRFToken': $('[name="csrfmiddlewaretoken"]').val(),
        }, data: submit_data, global: false })
            .done(function(data){
                view.$el.find('.js-post').hide();

                // Note this reference is different from approve/unapprove callbacks
                $$.page.review = data.data[0].execreview;
				view.isSubmitted = data.data[0].is_submitted;
                view.isPosted = data.data[0].is_posted;

				view.button_status_update();
            })
            .fail(function(){
                $$.events.trigger('error', { type: 'js', message: 'The expense failed to post. Please try again later or contact the help desk.' });
            });
    },

    approve: function(e){
        var url = $$.page.review.action_url,
            view = this;

        e.preventDefault();

        //this should really be happening on the model, but there isn't one for this page yet.
        $.ajax(url, { method: 'POST' })
            .done(function(data){
				$$.page.review = data.data[0];
				view.button_status_update();
            })
            .fail(function(){
                $$.events.trigger('error', 'The expense failed to approve. Please try again later or contact the help desk.');
            });
    },

    unapprove: function(e){
        var url = $$.page.review.action_url,
            view = this;

        e.preventDefault();

        //this should really be happening on the model, but there isn't one for this page yet.
        $.ajax(url, { method: 'POST' })
            .done(function(data){
				$$.page.review = data.data[0];
				view.button_status_update();
            })
            .fail(function(){
                $$.events.trigger('error', 'The expense failed to unapprove. Please try again later or contact the help desk.');
            });
    },

    changeStatus: function(text){
        if (text !== 'Approved'){
			this.$el.find('.js-approved').hide();
            $('.js-expense-status').html(text);
        } else {
			$('.js-expense-status').html('');
            this.$el.find('.js-approved').show();
        }
    },

    paidAccountChange: function (event) {
        log('ExpenseDetailAppView:paidAccountChange');
        var selectAccountId = parseInt($(event.target).val());

        // check if selected account id is in the bank account list
        // and display the check number input if that is correct
        if (this.bankAccountPkList.indexOf(selectAccountId) !== -1) {
            $('#check-number').removeClass('ui-helper-hidden');
        } else {
            $('#check-number').addClass('ui-helper-hidden');
        }

        // mark as paid vars
        var selectedLabel = $('<span class="field-account-payable-company" />'),
            selectedTarget = $('#id_account'),
            selectedTargetLabel = $("label[for='"+selectedTarget.attr('id')+"']")
            selectedOption = $('option:selected', selectedTarget),
            labelLocation = $('.company-paying-label');

        /*
         * Display the name of the company which will pay.
         */
        labelLocation.html('');
        if (selectAccountId) {
            selectedLabel.text(selectedOption.parent('optgroup').attr('label'));
            labelLocation.html(selectedLabel);

        }
    },

    markAsPaidSubmit: function (e) {
        $$.ajaxSubmit(e.target, this.markAsPaidSubmitCallback);
        e.preventDefault();
    },

    markAsPaidSubmitCallback: function (data) {
        log('ExpenseDetail:markAsPaidSubmitCallback');
        view = this;

        if (!data.success) {
            return this;
        }

        $('#modal-container').dialog('close');
        $('.mark-as-paid').hide();

        $('#payment-status-td').html(data.details.html);

        view.isPaid = true;

        return this;
    },
});

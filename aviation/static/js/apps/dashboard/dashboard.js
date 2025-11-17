//#Dashboard.js

//#Dashboard Base Class
//Handles all view operations pertaining to the dashboard, with the exception of comments which are abstracted out to their own objects.
//extended by dashboardAuthClass and dashboardNoAuthClass from their respective js files.
$$.dashboardClass = $$.genericView.extend({
	el: $('#main'),

    events: {
        'click .comment':       'goToDetailPageScrollToComment',
        'click .instance':      'goToDetailPage',
        'click .js-invoice':    'goToDetailPage',
        'click .nav-item':      'goToPanel',
        'change #id_profiles':  'changeUserDash'
    },

	initialize: function (options) {
		//inherit generic init ops from genericView
		$$.genericView.prototype.initialize.call(this);

        //backbone no longer attaches options after v0.9x
        this.options = options;

        $('.js-view-as').find('select').chosen({ disable_search: true });

        $('td.receipt a[data-receipt-preview]').imgPreview({
            containerID: 'receipt-previewer',
            preloadImages: true,
            distanceFromCursor: {top: 10, left: 'auto'},
            dataAttr: 'receipt-preview'
        });

        // js for custom tooltip functionality that renders quickly
         $('.attachment-preview').append('<span class="attachment-tooltip"></span>');
         $('.attachment-preview').hover(function() {
              $(this).children('span').animate({opacity: "show"}, "fast");
              var hoverText = $(this).children('a').attr('data-title');
              $(this).children('.attachment-tooltip').text(hoverText);
            }, function() {
              $(this).children('.attachment-tooltip').animate({opacity: 'hide'}, 'fast');
        });
	},

    //##changeUserDash
    //submit the change user form
    changeUserDash: function(e){
        $(e.target).parent().submit();
    },

    //##updateNavItemCount
    //update the count of items in the navigation menu
    updateNavItemCount: function(model){
        var numInstances = $('.instance').length;

        $('#dash-nav .nav-item.active .nav-item-count').html(numInstances);
    },

    //##goToDetailPageScrollToComment
    //navigate to the relevant detail page and scroll to the clicked comment
	goToDetailPageScrollToComment: function(e){
        var $comment = $(e.target).parents('.comment'),
            $instance = $comment.parents('.comments').prev('.instance'),
            view = this;

        //if it's not inactive and not the actions menu, and it's not the email link (or a mention or a link in the comment)
        if (!$(e.target).closest('tr').hasClass('inactive') && !$(e.target).is('a') && !$(e.target).hasClass('pictogram')){
        	//different operations on invoices page, url is printed instead of id.
        	if (view.options.panel == 'invoices'){
                $instance = $(e.target).parents('.comments').prev('.js-invoice');
            }
       		window.location.href = $instance.attr('data-href') + '#' + $comment.attr('data-id');
            return true;
        } else {
            return false;
        }
    },

    //##goToDetailPage
    //navigate to the relevant detail page.
    goToDetailPage: function(e){
        var $instance = $(e.target).parents('.instance'),
        	view = this;

        e.preventDefault();

        if (!$(e.target).hasClass('js-nofollow')){
            if (view.options.panel == 'invoices' && $(e.target).is('h4')){
                window.location.href = $(e.target).attr('data-href');
            }
            else {
                $instance = $(e.target).parents('.detail-link');
                window.location.href = $instance.attr('data-href');
            }
        }
    },

    //##goToPanel
    //helper function to make entire nav item area clickable without having to surround with crappy A tags
    goToPanel: function(e){
    	var url = $(e.target).is('span') ? $(e.target).parents('.nav-item').attr('data-url') : $(e.target).find('a').attr('href');

    	window.location.href = url;
   	}
});

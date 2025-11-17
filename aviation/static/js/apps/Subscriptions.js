
$$.ServiceLevelsView = Backbone.View.extend({
    initialize: function (options) {
        this.levels = options.levels;
    }
});


$$.SubscriptionView = $$.genericView.extend({

    el: $('#client-subscription'),

    templates: {
        main: '#client-subscription-template'
    },

    events: {},

    initialize: function (options) {
        _.bindAll(this, 'render');

        $$.genericView.prototype.initialize.call(this);

        this.subscription = options.subscription;

        this.render();
    },

    render: function () {
        var html = this.templates.main({
            'subscription': this.subscription
        });

        $('.content-wrapper', this.el).html(html);
    }
});

$(function () {
	'use strict';

	$$.ActivitiesView = Backbone.View.extend({
		initialize: function (options) {
			_.bindAll(this, 'reload');

			$$.events.on('activityRefresh', this.refresh, this);
		},

		refresh: function () {
			// Retrieve all newer activities for this object.
			$.get(
				this.$el.data('refresh_url'),
				{latest: this.$('.activity').data('latest')},
				this.reload
			);
		},

		reload: function (data) {
			if (data.latest) {
				this.$('header').html(data.title);
				this.$('.activity').data('latest', data.latest);
				this.$('.activity tbody').prepend(data.contents);
			}
		}
	});

	// Instanciate the activities view.
	$('.history').each(function (i, el) {
		new $$.ActivitiesView({el: el});
	});
});
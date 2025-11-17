//#Dashboard.js

//#Dashboard Class for authorized user
//Handles all view operations pertaining to the dashboard for when an admin is viewing it
$$.dashboardAuthClass = $$.dashboardClass.extend({
	el: $('#main'),

	initialize: function (options) {
		$$.dashboardClass.prototype.initialize.call(this, options);

        //when a comment is evaluated for removal, this event is generated, and the relevant section element is passed.
        //count the number of instances left and update the count.
        $$.events.on('comments:updated', this.updateNavItemCount);
	},
});
//#Dashboard.js

//#Dashboard No Auth Class for non-authorized user
//extends dashboardClass from dashboard.js
//Handles all view operations pertaining to the dashboard for when a non admin is viewing the dashboard
$$.dashboardNoAuthClass = $$.dashboardClass.extend({
	el: $('#main'),

	initialize: function (options) {
        $$.dashboardClass.prototype.initialize.call(this, options);

        //note: any no-auth specific js ops would go here.
	}
});
/*
App.Router = Backbone.Router.extend({
  	routes: {
      	'/sign-up': 'signUp'
  	},

  	execute: function(cb, args){
  		console.log(args);
  	},

  	signUp: function (actions) {
	  	new App.FormView();
  	}
});

var router = new App.Router();

$(function($) {

  Backbone.history.start({ pushState: true, hashChange: false, trigger: true });

});
*/

$(document).ready(function(){
	if (window.location.pathname.match(/sign-up/)){
		aviation.formView = new App.FormView();
	}
});
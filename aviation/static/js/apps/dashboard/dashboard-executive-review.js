$$.execReviewObjects = {};


/**************

VIEWS

***************/


//Panel View
//This takes care of all page-level operations for the review dashboard.
$$.execReviewObjects.panel = $$.dashboardClass.extend({

	el: $('#dashboard-review'),

	initialize: function(){
		var view = this;

		this.hideInactiveLists();

		if (this.collection.length !== 0){
			this.render();
		}

		this.collection.on('change', function(){
			view.hideInactiveLists();
			view.updateNavItemCount();
		});
	},

	//custom override since we don't recently approved
	updateNavItemCount: function(){
		var numInstances = $('.js-review-list-unapproved').find('.instance').length;

        $('#dash-nav .nav-item.active .nav-item-count').html(numInstances);
	},

	hideInactiveLists: function(){
		var reviews = this.collection.where({ status: 'review' }),
			approved = this.collection.where({ status: 'approved' }),
			$unapproved = this.$el.find('#unapproved-table'),
			$approved = this.$el.find('#approved-table');

		if (!reviews.length){
			$unapproved.find('thead').hide();
			$unapproved.find('.js-no-comments').show();
		} else {
			$unapproved.find('thead').show();
			$unapproved.find('.js-no-comments').hide();
		}

		if (!approved.length){
			$approved.find('thead').hide();
			$approved.find('.js-no-comments').show();
		} else {
			$approved.find('thead').show();
			$approved.find('.js-no-comments').hide();
		}

		if (reviews.length === 0 && approved.length === 0){
			this.$el.find('.js-nothing-to-see').show();
			this.$el.find('#unapproved, #approved').hide();
		} else {
			this.$el.find('.js-nothing-to-see').hide();
			this.$el.find('#unapproved, #approved').show();
		}
	},

	render: function(){
		var view = this;

		this.collection.each(function(model, idx){
			var item = new $$.execReviewObjects.item({ model: model }),
				$list;

			//render as approved
			if (model.get('status') == 'approved'){
				$list = $('.js-review-list-approved');

			} else {
			//render as unapproved
				$list = $('.js-review-list-unapproved');
			}

			item.$el = $(item.el);
			$list.append(item.$el);
			item.parentView = view;
			model.on('change', function(model){ view.switchList(model); });
			item.delegateEvents();
		});

		// $('.js-twipsy').twipsy({
  //           placement: 'right',
  //           delayOut: 200
  //       });
	},

	//switchList
	//UI helper
	//moves review items between approved/unapproved lists
	//notes:
		//reverse chronological order by date posted
		// 'T12:00' must be appended to each date string used by new Date() because the GMT value will be off enough to push it to a different day if not;
		// since the Date object functions in the local (or a specified) time zone
	switchList: function(model){
		var view = model.view.remove(),
			itemDate = new Date(view.$el.find('.js-date').html() + 'T12:00'),
			$list,
			panel = this;

		view.render(model);

		$list = (model.get('status') == 'review') ? this.$el.find('.js-review-list-unapproved') : this.$el.find('.js-review-list-approved');

		//if the list has no items, just append the new item.
		//if the list does have items, sift through and find the appropriate place to insert according to the post date.
		if ($list.find('.js-date').length === 0){
			$list.append(view.$el);
		} else {
			$list.find('.js-date').each(function(idx, itm){
				var dateOfItemInList = new Date($(itm).html() + 'T12:00');

				//oldest first style sort; find the item that is greater (in date) than the item to be inserted and voila, insertion index
				if (itemDate < dateOfItemInList){
					view.$el.insertBefore($list.find('tr').eq(idx));
					return false;
				} else {
					$list.append(view.$el);
				}
			});
		}

		model.view.delegateEvents();

		// model.view.$el.find('.js-twipsy').twipsy({
  //           placement: 'right',
  //           delayOut: 200
  //       });
	}
});


//Item View
//This view is paired with an Item Model from the Item Collection to visually represent an individual Review Item.
$$.execReviewObjects.item = $$.genericView.extend({

	templates: {
		item: '#template-executive-review-item'
	},

	events: {
		'click .js-approve': 	'approve',
		'click .js-unapprove':  'unapprove'
	},

	initialize: function(){
		//set view on model for easier accessibility later
		this.model.view = this;

		$$.genericView.prototype.precompileTemplates.call(this);

		this.render();
	},

	render: function(){
		this.setElement(this.templates.item(this.model.toJSON()));
	},

	approve: function(e){
		e.preventDefault();

		if (!$$.page.viewing_as){
			this.model.approve();
		}
	},

	unapprove: function(e){
		e.preventDefault();

		if (!$$.page.viewing_as){
			this.model.unapprove();
		}
	}
});


/**************

MODEL

***************/


//Item Model
//This model represents an individual review item.
$$.execReviewObjects.model = Backbone.Model.extend({
	defaults: {
		status: 		'', //['approved' || 'review'],
	    object_url: 	'',	//<href to object detail>
	    action_url: 	'', //<href to approve/unapprove endpoint>
	    review_pk: 		0, //<Discussion PK>,
	    //object below is info about the related expense.
	    object: {
	    	date_paid: 		'', //<timestamp>,
		    expensed_by: 	'', //<text string>,
		    payee: 			'', //<text string>,
		    location: 		'', //<text string>,
		    amount: 		'' //<text string>
	    }
	},

	approve: function(){
		var model = this;

		//******may want to just set status to whatever is returned, for parity

		return $.post(this.get('action_url'))
			.done(function(data){
				model.set({
					'status': 'approved',
					'action_url': data.data[0].action_url
				});
			})
			.fail(function(data){
				$$.events.trigger('error', { type: 'js', message: 'The item could not be approved, an error was received from the server.' });
			});
	},

	unapprove: function(){
		var model = this;

		return $.post(this.get('action_url'))
			.done(function(data){
				model.set({
					'status': 'review',
					'action_url': data.data[0].action_url
				});
			})
			.fail(function(data){
				$$.events.trigger('error', { type: 'js', message: 'The item could not be unapproved, an error was received from the server.' });
			});
	}
});


/**************

COLLECTION

***************/

//Item Collection
//This collection houses the pertinent Item Models for the executive review dashboard page.
$$.execReviewObjects.collection = Backbone.Collection.extend({
	model: $$.execReviewObjects.model,

	comparator: function(itm1, itm2){
		var date1 = new Date(itm1.get('date_paid') + 'T12:00'),
			date2 = new Date(itm2.get('date_paid') + 'T12:00');

		if (date1 > date2) return 1;
  		if (date1 < date2) return -1;
		return 0;
	}
});
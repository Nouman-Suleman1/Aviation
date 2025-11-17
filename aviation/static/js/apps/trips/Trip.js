/*
 * People Object Model
 */
$$.People = Backbone.Model.extend({
    initialize: function(){}
});

$$.PeopleCollection = Backbone.Collection.extend({
    model: $$.People
});


$$.PeopleView = Backbone.View.extend({
    tagName: 'div',
    className: 'people',

    events: {
        'click .delete': 'remove'
    },

    initialize: function (options) {
        _.bindAll(this, 'remove', 'render');
        this.model.view = this;
    },

    remove: function () {
        this.model.collection.remove(this.model);

        this.$el.remove();

        return false;
    },

    render: function (kwargs) {
        var data = this.model.toJSON();

        if (kwargs) {
            data = _.extend(data, kwargs);
        }

        if (kwargs && kwargs.klass) {
            this.$el.addClass(kwargs.klass);
        }

        // render the Leg template
        this.$el.html($("#peopleTemplate").tmpl(data));

        return this;
    }

});


/*
 * Leg Object Model
 */
$$.Leg = Backbone.Model.extend({

    initialize: function (options) {
        log('Leg:initialize');
        _.bindAll(this, 'isEmpty');

        this.passengers = new $$.PeopleCollection();
        _.each(options.passengers, function (passenger) {
            this.passengers.add({id: passenger[0], name: passenger[1]});
        }, this);

        this.pilots = new $$.PeopleCollection();
        _.each(options.pilots, function (pilot) {
            this.pilots.add({id: pilot[0], name: pilot[1]});
        }, this);

        // non-client-passengers are handled differently
        // they have no id, and are just a string in the DB
        // but we treat them as a non-id passengercon in the UI
        this.nonClientPassengers = new $$.PeopleCollection();
        _.each(options.non_client_passengers, function (passenger) {
            this.nonClientPassengers.add({name: passenger});
        }, this);

        if (options.distance) {
            this.attributes.distance = options.distance.replace(',', '.');
        }
        if (options.fuel_burned) {
            this.attributes.fuel_burned = options.fuel_burned.replace(',', '.');
        }
        if (options.engine_hours) {
            this.attributes.engine_hours = options.engine_hours.replace(',', '.');
        }
        if (options.rate) {
            this.attributes.rate = options.rate.replace(',', '.');
        }
    },

    isEmpty: function(){
        var aircraft = this.get('asset_used') == null,
            invoicee = this.get('invoicee') == null,
            rank = this.get('rank') == '0',
            fields = 0;

        for (var key in this.attributes){
            fields++;
        }

        return (aircraft && invoicee && rank && fields == 3);
    }
});

$$.LegCollection = Backbone.Collection.extend({
    model: $$.Leg,

    comparator: function(leg) {
      return parseInt(leg.get("rank"));
    }
});

$$.LegView = $$.genericView.extend({
    tagName: 'div',
    className: 'leg',

    events: {
        'click .delete-leg': 'remove'
    },

    initialize: function (options) {
        _.bindAll(this, 'remove', 'render', 'passengerAdd', 'pilotAdd', 'setStartLocation',
            'setEndLocation', 'passengerAutocompleteKeydown', 'setupUserAutocomplete');
        this.model.view = this;
        this.users = options.users;

        this.model.passengers.bind('add', this.setupUserAutocomplete);
        this.model.passengers.bind('remove', this.setupUserAutocomplete);
        this.model.pilots.bind('add', this.setupUserAutocomplete);
        this.model.pilots.bind('remove', this.setupUserAutocomplete);
        
        this.passengerChoices = new Backbone.Collection(this.users);
        this.pilotChoices = new Backbone.Collection(this.passengerChoices.where({ 'pilot': true }));
        this.modelBinder = new Backbone.ModelBinder();
    },

    remove: function () {
        this.model.deleted = true;
        this.render({});
    },

    //checks if the FORM is empty, not the model
    isEmpty: function(){
        var $legs = $('.leg');

        $.each($legs, function(idx, leg){
            var $inputs = $(leg).find('input').not('[type*="hidden"]'),
                isEmpty = true;

            $.each($inputs, function(index, input){
                if ($(input).val() != ''){
                    isEmpty = false;
                    return false;
                }
            });

            if (isEmpty){
                $(leg).find('.delete-leg').click();
            }
        });
    },

    render: function (kwargs) {
        log('LegView:render');
        var data = this.model.toJSON(),
            datepickerSettings = $$.datepickerSettings,
            bindings = {
                'asset_used': '.asset_used',
                'start_date': '.start_date',
                'end_date': '.end_date',
                'rank': '.rank'
            },
            html = '',
            view = this;

        if (kwargs) {
            data = _.extend(data, kwargs);
        }

        // formset order for save
        data.cOrder = this.model.cOrder;
        data.tIndex = parseInt(this.model.get('rank')) + 1;
        data.legCount = this.model.collection.length;
        data.userIsAdmin = $$.settings.userIsAdmin;
        data.has_invoicing = $$.settings.service_level.has_invoicing;

        /*
        setup location data for trip.js.html
         */

        // setup location names
        data.start_location_name = data.start_location ? data.start_location.name : '';
        data.end_location_name = data.end_location ? data.end_location.name : '';

        // setup location ids
        data.start_location_id = data.start_location ? data.start_location.id : '';
        data.end_location_id = data.end_location ? data.end_location.id : '';

        // setup location search_field
        data.start_location_tooltip = data.start_location ? data.start_location.tooltip : '';
        data.end_location_tooltip = data.end_location ? data.end_location.tooltip : '';

        data.asset_used = data.asset_used ? data.asset_used : '';
        data.invoicee = data.invoicee ? data.invoicee : '';
        data.rate = data.rate ? data.rate : '';

        if (this.model.deleted) {
            html = $('#deletedlegTemplate').tmpl(data);
            this.$el.html(html).hide();

            return this;
        }

        this.$('h1 .count').text(parseInt(this.model.get('rank')) + 1);

        data.is_locked = data.is_locked ? data.is_locked : false;

        // passengers and pilots
        data.pilots = this.model.pilots.map(function (val, key) { 
            return { id: val.id, name:val.get('name') }
        });
        data.passengers = this.model.passengers.map(function (val, key) { return {id: val.id, name:val.get('name')}});
        data.nonClientPassengers = this.model.nonClientPassengers.map(function (val, key) { return val.get('name')});
        data.nonClientPassengers = data.nonClientPassengers.join('\n');

        if (data.is_locked) {
            data.fuel_burned = data.fuel_burned ? data.fuel_burned : 0;
            data.engine_hours = data.engine_hours ? data.engine_hours : 0;
            data.distance = data.distance ? data.distance : 0;

            bindings = _.extend(bindings, {
                fuel_burned:    '.fuel_burned',
                distance:       '.distance'
            });
        } else {
            bindings = _.extend(bindings, {
                fuel_burned:    '.fuel_burned',
                distance:       '.distance',
                engine_hours:   '.engine_hours',
            });
        }

        // render the Leg template
        html = $('#legTemplate').tmpl(data);
        this.$el.html(html);

        // location autocomplete
        this.$('.start_location').autocomplete({
            source: $$.locationsUrl,
            select: this.setStartLocation,
            minLength: 2,
            focus: function(e, ui){
                e.preventDefault();
                $(this).val(ui.item.label);
            },
            open: this.highlightTerm
        });

        this.$('.end_location').autocomplete({
            source: $$.locationsUrl,
            select: this.setEndLocation,
            minLength: 2,
            focus: function(e, ui){
                e.preventDefault();
                $(this).val(ui.item.label);
            },
            open: this.highlightTerm
        });

        // setUp changehandlers for aircraft and invoicee inputs
        var legId;
        function legChangeHandler(e) {
            regex = new RegExp('invoicee')
            var matchString;
            if(regex.test($(this).attr('name'))){
                matchString = /children-(\d)-invoicee/;
            } else {
                matchString = /children-(\d)-asset_used/
            }
            legId = $(this).attr('name').match(matchString)[1]

            var assetId = $(`[name=children-${legId}-asset_used]`).val()

            var aircraft = data.aircrafts.find(function (ele) {
                return ele.id == assetId
            })
            if ($(`[name=children-${legId}-invoicee]`).val() !== '') {
                if (aircraft === undefined) {
                    aircraft = '';
                }
                $(`#id_children-${legId}-rate`).parent('.field-rate').show();
                $(`#id_children-${legId}-rate`).val(aircraft.rate);
                view.model.set('rate', aircraft.rate);
            } else {
                $(`#id_children-${legId}-rate`).parent('.field-rate').hide();
                $(`#id_children-${legId}-rate`).val('');
                view.model.set('rate', '');
            };
        };
        this.$('.invoicee').change(legChangeHandler);
        this.$('.asset_used').change(legChangeHandler);

        this.setupUserAutocomplete();

        //datepicker
        _.extend(datepickerSettings,{
            defaultDate: $.datepicker.parseDate($$.settings.getDateInputFormat(), this.model.get('date') ? this.model.get('date') : '')
        });

        this.$('.field.date input').datepicker(datepickerSettings);

        //make special adjustments to bindings and editing/viewing capabilities for admins only
        if ($$.settings.userIsAdmin) {
            bindings.invoicee = '.invoicee';
            bindings.rate = '.rate';
        }
        // render passengers
        this.model.passengers.each(function (passenger) {
            var view = new $$.PeopleView({model: passenger});
            view.render({klass: 'passenger'}).$el.appendTo(this.$('.passengers-list'));
        }, this);

        // render non-client-passengers
        this.model.nonClientPassengers.each(function (passenger) {
            log('LegView:nonClientPassengers');
            if (passenger.get('name')) {
                var view = new $$.PeopleView({model: passenger});
                view.render({klass: 'passenger'}).$el.appendTo(this.$('.passengers-list'));
            }
        }, this);

        $('section.fieldset-flight-details input').numeric();

        // render pilots
        this.model.pilots.each(function (pilot) {
            var view = new $$.PeopleView({model: pilot});
            view.render({klass: 'pilot'}).$el.appendTo(this.$('.pilots-list'));
        }, this);

        if (data.is_locked) {
            delete bindings.invoicee;
            delete bindings.asset_used;
            delete bindings.rate;
            delete bindings.engine_hours;

            //make these fields read-only
            this.$('.rate, .invoicee, .asset_used, .engine_hours').attr('disabled', true);
        }

        if (!data.has_invoicing){
            delete bindings.invoicee;
            delete bindings.rate;
        }

        this.modelBinder.bind(this.model, this.el, bindings);

        return this;
    },

    //todo: why the hell is this named this?
    setupUserAutocomplete: function () {
        log('LegView:setupUserAutocomplete');
        var passengersList = this.pluck_value_id(this.users),
            pilotList = this.pluck_value_id(_.groupBy(this.users, 'pilot')['true']);

        // only passengers who are not in the list already
        passengersList = _.filter(passengersList, function (user) {
            return this.model.passengers.get(user.value) === undefined && this.model.pilots.get(user.value) == undefined;
        }, this);

        this.$('.passenger-autocomplete').autocomplete({
            source: passengersList,
            select: this.passengerAdd
        });

        this.$('.passenger-autocomplete').keydown(this.passengerAutocompleteKeydown);

        // only pilots who are not in the list already
        pilotList = _.filter(pilotList, function (user) {
            return this.model.passengers.get(user.value) === undefined && this.model.pilots.get(user.value) == undefined;
        }, this);

        this.$('.pilot-autocomplete').autocomplete({
            source: pilotList,
            select: this.pilotAdd
        });
    },

    passengerAdd: function (event, ui) {
        // check if user hasn't been added yet
        if (this.model.passengers.get(ui.item.value)) {
            return false;
        }

        // create pilot instance and view
        var passenger = new $$.People({
            id: this.passengerChoices.where({ 'name': ui.item.value })[0].get('id'),
            name: ui.item.label
        }), view = new $$.PeopleView({model: passenger});

        // add this pilot to the leg list
        this.model.passengers.add(passenger);

        // reset the input value
        this.$('.passenger-autocomplete').val('');

        // show the pilot on the UI
        view.render({klass: 'passenger'}).$el.appendTo(this.$('.passengers-list'));

        return false;
    },

    pilotAdd: function (event, ui) {
        // check if user hasn't been added yet
        if (this.model.pilots.get(ui.item.value)) {
            return false;
        }

        // create pilot instance and view
        var pilot = new $$.People({
            id: this.pilotChoices.where({ 'name': ui.item.value })[0].get('id'),
            name: ui.item.label
        }), view = new $$.PeopleView({model: pilot});

        // add this pilot to the leg list
        this.model.pilots.add(pilot);

        // reset the input value
        this.$('.pilot-autocomplete').val('');

        // show the pilot on the UI
        view.render({klass: 'pilot'}).$el.appendTo(this.$('.pilots-list'));

        return false;
    },

    nonClientPassengerAdd: function (name) {
        log(name);
        // create passenger instance and view
        var passenger = new $$.People({
            name: name
        }), view = new $$.PeopleView({model: passenger});

        // add this pilot to the leg list
        this.model.nonClientPassengers.add(passenger);

        // show the pilot on the UI
        view.render({klass: 'passenger'}).$el.appendTo(this.$('.passengers-list'));

    },

    setStartLocation: function (event, ui) {
        log('TripView:setStartLocation');
        $(event.target).trigger('blur');
        this.model.set({'start_location': {
            id: ui.item.value,
            name: ui.item.label
        }});

        return false;
    },

    setEndLocation: function (event, ui) {
        log('TripView:setEndLocation');
        $(event.target).trigger('blur');
        this.model.set({'end_location': {
            id: ui.item.value,
            name: ui.item.label
        }});

        return false;
    },

    pluck_value_id: function (obj) {
        return _.map(obj, function(val){ return {label: val['name'], value: val['name']}; });
    },

    passengerAutocompleteKeydown: function (event) {
        var node = $(event.target),
            passengerList = [];
        if (event.keyCode == 13) {

            if (node.val().length !== 0) {
                passengerList = node.val().split(',');
                _.each(passengerList, function (passenger) {
                    this.nonClientPassengerAdd(passenger);
                }, this);
                node.val('');
            }

        event.preventDefault();
        event.stopPropagation();
        }
    }

});

/*
 * Trip Object Model
 */
$$.Trip = Backbone.Model.extend({

    initialize: function (options) {
        log('Trip:initialize');
        _.bindAll(this, 'addEmptyLeg');

        this.legs = new $$.LegCollection();

        // fill the collection of line items
        if (options.legs) {
            this.legs.add(options.legs);
        }

        return this;
    },

    addEmptyLeg: function () {
        log('Trip:addEmptyLeg');
        this.legs.sort();
        var lastLeg = _.last(this.legs.filter(function (leg) {
                return !leg.deleted })
            ),
            data = {
                invoicee: null,
                asset_used: null,
                rank: this.legs.length
            };
        if (lastLeg) {
            // passengers and pilots need to be sent to init in array
            // format due to the way we get the data from Django.
            data = _.extend(data, {
                invoicee: lastLeg.get('invoicee'),
                asset_used: lastLeg.get('asset_used'),
                start_location: lastLeg.get('end_location'),
                start_date: lastLeg.get('end_date'),
                rate: lastLeg.get('rate'),
                rank: this.legs.length,
                passengers: lastLeg.passengers.map(function (p) {
                    return [p.get('id'), p.get('name')];
                }),
                pilots: lastLeg.pilots.map(function (p) {
                    return [p.get('id'), p.get('name')];
                }),
                non_client_passengers: lastLeg.nonClientPassengers.map(function (p) {
                    return p.get('name');
                })
            });
        }

        this.legs.add(data);
    }
});

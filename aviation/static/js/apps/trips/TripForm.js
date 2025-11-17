$$.TripFormAppView = Backbone.View.extend({
    /*
     * Handles Trip creation JavaScripts
     */

    el: $('#awarnys'),
    titleEl: $('#id_title'),
    aircrafts: [],
    invoicees: [],
    isSame: true,

    events: {
        'click #save_trip_button': 'validate',
        'submit #trips-new-form': 'save',
        'click .move-leg-up': 'moveLegUp',
        'click .move-leg-down': 'moveLegDown',
    },

    initialize: function (options) {
        log('TripFormAppView:initialize');
        _.bindAll(this, 'moveLegUp', 'moveLegDown', 'render',
            'renderLeg', 'renderLegAdd', 'save');

        var view = this;

        //backbone no longer attaches options after v0.9x
        this.options = options;

        this.aircrafts = options.aircrafts;
        this.invoicees = options.invoicees;
        this.users = options.users;
        this.submitting = false;

        this.uploadView = options.uploadView;

        this.render();

        // bind events
        this.model.legs.bind('add', this.renderLegAdd);
        //this.model.legs.bind('change', this.renderLeg);
        this.model.legs.bind('remove', this.updateRank);

        // rate field must get set to hidden after it is placed on the dom
        function newLeg() {
            view.model.addEmptyLeg()
            $('.invoicee').each(function () {
                if($(this).val() == '') {
                    $(this).parent('.field').siblings('.field-rate').hide()
                }
            })
        }

        $(document).on('click', '#leg-new', newLeg);
        
        $('.js-submit').on('click', function(e){
            $('#save_trip_button').click();
        });

        $('#modal-message').dialog({
            autoOpen: false,
            width: 400,
            modal: true,
        });

        $('#yes-button').click( function() {
            $('#trips-new-form').submit();
        })

        $('#no-button').click( function() {
            $('#modal-message').dialog('close');
        })

        // add an item line item
        if (!this.model.legs.length) {
            this.model.addEmptyLeg();
            $('.field-rate').hide();
        };

        function updateCode() {
            // consider writing a helper function to turn legs into string
            var legs = view.model.legs.models;

            var parsedLegs = legs.map( function(i) {
                return i.attributes
            })

            axios.defaults.xsrfCookieName = 'csrftoken';
            axios.defaults.xsrfHeaderName = 'X-CSRFToken';

            axios.post('/trip-code/', {
                headers: { 'Content-Type': 'application/json' },
                responseType: 'json',
                data: {
                    'legs': parsedLegs
                },
                xsrfCookieName: 'csrftoken',
                xsrfHeaderName: 'X-CSRFToken'
            })
            .then(function(response) {
                if (response.data.code != 'no-code') {
                    $('.trip-code').html(response.data.code)
                }
            })
            .catch(function(error) {
                throw error
            })
        };

        if ($('.trip-code').html() !== undefined) {
            // change handler for dynamically updated trip code
            $('.start_date').change(updateCode);
            $('.asset_used').change(updateCode);
            $('.start_location').change(updateCode);
            $('.end_location').change(updateCode);
            $('.end_date').change(updateCode);
        }

        return view;
    },

    moveLegUp: function (e) {
        var legNode = $(e.target).parents('.leg:first'),
            previousLegNode = legNode.prev('.leg');

        if (previousLegNode.length) {
            legNode.insertBefore(previousLegNode);
        }

        this.updateRank();
        this.render();
    },

    moveLegDown: function (e) {
        var legNode = $(e.target).parents('.leg:first'),
            nextLegNode = legNode.next('.leg');

        if (nextLegNode.length) {
            legNode.insertAfter(nextLegNode);
        }

        this.updateRank();
        this.render();
    },

    updateRank: function () {
        log('TripForm:updateRank');

        $('#legs_container .leg .rank').each(function (key, node) {
            $(node).val(key).trigger('change');
        });
    },

    render: function () {
        log('TripFormAppView:render');
        $('#id_description').val(this.model.get('description'));

        $('#legs_container').empty();
        this.model.legs.sort();
        this.model.legs.each(this.renderLegAdd);

        this.updateRank();
    },

    renderLeg: function (leg) {
        log('TripFormAppView:renderLeg');

        leg.view.render({
            aircrafts: this.aircrafts,
            invoicees: $$.invoiceeChoicesToJson(this.invoicees),
            has_invoicing: this.options.has_invoicing
        });
    },

    renderLegAdd: function (leg) {
        log('TripForm:renderAddLeg');

        // store initial formset order for save
        leg.cOrder = leg.collection.indexOf(leg);

        if (!leg.get('rank')) {
            leg.set({rank: leg.collection.indexOf(leg)});
        }

        var view = new $$.LegView({
            model: leg,
            users: this.users,
            has_invoicing: this.options.has_invoicing
        }).$el.appendTo('#legs_container');

        this.renderLeg(leg);
    },

    // add error class to invalid fields
    isFieldValid: function (jQueryQ) {
        log('TripForm:isFieldValid');
        var formIsValid = true;

        // reset error messages
        $('.trip-error-message').html('');

        // check if title is valid
        for (field in jQueryQ) {
                if (jQueryQ[field] === "#id_title") {
                    if ($('#id_title').val() === "") {
                        $('#id_title').siblings('.trip-error-message')
                            .html('Please enter a title.')
                        
                        formIsValid = false;
                    };
                } else if (jQueryQ[field] === ".asset_used") {
                    $('.asset_used').each(function (index, object) { 
                        $(this).siblings('.trip-error-message')
                            .html($(this).val() ? '' : 'Please select an aircraft.');

                        if($(this).val() === '') {
                            formIsValid = false;
                        }
                    });
                } else if (jQueryQ[field] === ".end_location" || jQueryQ[field] === ".end_date") {
                    $(jQueryQ[field]).each(function (index, object) {
                        $(this).siblings('.trip-error-message')
                            .html(
                                $(this).val() ? '' : 'Please enter an ' + $(this).siblings('label').html().toLowerCase() + '.'
                            );

                        if ($(this).val() === '') {
                            formIsValid = false;
                        }
                    })
                } else if(jQueryQ[field] === ".rate") {
                    $(jQueryQ[field]).each(function (index, object) {
                        if ($(this).parents('.field-rate').siblings('.field-invoicee').children('.invoicee').val() !== '') {
                            $(this).siblings('.trip-error-message')
                                .html(
                                    $(this).val() ? '' : 'Please enter a ' + $(this).siblings('label').html().toLowerCase() + '.'
                                );

                            if ($(this).val() === '') {
                                formIsValid = false;
                            }
                        }
                    })
                } else {
                    $(jQueryQ[field]).each(function (index, object) { 
                        $(this).siblings('.trip-error-message')
                            .html(
                                $(this).val() ? '' : 'Please enter a ' + $(this).siblings('label').html().toLowerCase() + '.'
                            ); 

                        if ($(this).val() === '') {
                            formIsValid = false;
                        }
                    })
                }
            }
                     
        return formIsValid;
    },

    // test for rates sameness
    isRatesSame: function () {
        log('TripForm:isRatesSame');
        this.isSame = true;
        var ratesArray = [];

        $('.rate').each( function () {
            if($(this).val() !== "") {
                ratesArray.push($(this).val())
            }
        })
        
        if (ratesArray.length > 1) {
            this.isSame = !!ratesArray.reduce(function (a, b) { return (a === b) ? a : NaN; })
        }

        // make new modal with warning message
        if(!this.isSame) {
            $('#modal-message').dialog('open')
        }

        return this.isSame;
    },

    // test for required fields
    validate: function () {
        fields = [
            '#id_title',
            '.asset_used',
            '.start_location',
            '.end_location',
            '.start_date',
            '.end_date'
        ];

        if ($('.invoicee').val() !== "") {
            fields.push('.rate')
        }
        
        return this.isFieldValid(fields) && this.isRatesSame();
    },

    save: function (e) {
        var form = $(e.target),
            emptyLegs = false;

        this.updateRank();

        $.each(this.model.legs.models, function(idx, itm){
            emptyLegs = itm.isEmpty();
        });

        // total forms count
        $('#id_children-TOTAL_FORMS').val(this.model.legs.length);

        
        if (emptyLegs){
            $('.leg').remove();
        } else {
            this.model.legs.each(this.renderLeg);
        }

        //double check for empty views, too, since model attributes seem to come from all over the place
        this.model.legs.each(function(itm, idx){
            itm.view.isEmpty();
        });
    }
});

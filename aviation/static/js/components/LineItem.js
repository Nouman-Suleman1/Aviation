$$.LineItem = Backbone.Model.extend({
    name: 'lineItemModel',

    initialize: function (options) {
        log('LineItem:initialize');
        _.bindAll(this, 'isEmpty', 'destroy');
        this.attributes.lineAmount = this.attributes.amount ? this.attributes.amount : '';
        this.attributes.account = this.attributes.category.id ? this.attributes.category.id : '';

        return this;
    },

    defaults: {
        account:            '',
        amount:             '',
        association: {
            id:     0,
            title:  '',
            type:   ''
        },
        attachments:        [],
        category: {
            id:     0,
            title:  '',
            type:   ''
        },
        charge_units:       0,
        charge_type:        '',
        charge:             '',
        date:               '',
        description:        '',
        deleted:            false,
        existing:           false,
        invoicee:           {},
        lineAmount:         '',
        is_invoiced:        false
    },

    destroy: function () {
        log('LineItem:destroy');

        //view will trigger off this to remove itself.
        this.set({deleted: true});
        this.unbind();

        if (!this.isExisting()) {
            $$.lineItems.remove(this);
        }

        return this;
    },

    isExisting: function(){
        return this.get('existing');
    },

    isEmpty: function () {
        var attributes = ['amount', 'description', 'charge_units'],
            isEmpty = true,
            model = this;

        $.each(attributes, function(idx, attr){
            if (model.get(attr)){
                isEmpty = false;
            }
        });

        log('LineItem:isEmpty', isEmpty);

        return isEmpty;
    }
});

$$.LineItemCollection = Backbone.Collection.extend({
    name: 'lineItemCollection',
    model: $$.LineItem,
    saving: false,

    initialize: function (options) {
        $$.events.bind('lineitem:destroy', this.destroy);
    },

    // this is overwriting the server side ordering...
    comparator: function(first, second){
        var date = (first.get('date') > second.get('date')) ? 1 : 0,
            firstTitle = first.get('category').title,
            secondTitle = second.get('category').title,
            title;

        if (this.saving){
            //check existing attrb
            //cross reference with existing hash
            var firstInitialOrderSpot, secondInitialOrderSpot,
                firstFromExisting, secondFromExisting;

            if (first.get('existing') && second.get('existing')){
                //both existing, sort based on initial index
                firstFromExisting = $$.existingLineItems.where({ id: first.get('id') });
                secondFromExisting = $$.existingLineItems.where({ id: second.get('id') });
                firstInitialOrderSpot = $$.existingLineItems.indexOf(firstFromExisting[0]);
                secondInitialOrderSpot = $$.existingLineItems.indexOf(secondFromExisting[0]);

                return 0
            } else if (first.get('existing') && !second.get('existing')){
                //first goes before second because second was not existing
                return 0;
            } else {
                //second goes first because first was not existing
                return 0;
            }
        } else {
            if (typeof firstTitle !== 'undefined' && typeof secondTitle !== 'undefined'){
                title = firstTitle.toLowerCase().localeCompare(secondTitle.toLowerCase());
            } else {
                title = 0;
            }

            //if date is the same, test title
            if (first.get('date') == second.get('date')){
                //if first letters are the same
                if (title == 0){
                    return 0;
                } else {
                    return 0
                }
            } else {
                return 0;
            }
        }
    },

    destroy: function(model){
        model.destroy();
    },

    //override to give inheritance of lineitem values
    add: function(model, options){
        var previousModel;

        if (this.length > 0){
            previousModel = this.at(this.length - 1);

            if ($('#id_paid').val() == 'False'){
                model.set({
                    location:       previousModel.get('location'),
                    invoicee:       previousModel.get('invoicee'),
                    association:    previousModel.get('association')
                });
            } else {
                model.set({
                    location:       previousModel.get('location'),
                    invoicee:       previousModel.get('invoicee'),
                    date:           $('#id_date_paid').val(),
                    association:    previousModel.get('association')
                });
            }
        }

        Backbone.Collection.prototype.add.call(this, model, options || {});
    },

    //total up all line items in the collection (that aren't marked for deletion)
    getLineItemsTotal: function () {
        var total = 0;

        this.each(function (item) {
            if (!item.get('deleted')) {
                if (item.get('amount')) {
                    total += parseFloat(item.get('amount'));
                }
            }
        }, this);

        return total.toFixed(2);
    }
});

$$.LineItemView = $$.genericView.extend({
    tagName:        'tbody',
    className:      'lineitems',
    name:           'line-item-view-generic',
    subviewEls:       { lineitem: '', association: '', extraMeta: '' },
    hiddenParent:   $('.js-hidden-inputs'),

    //templates specified on extended objects.

    selectMenuSettings: {
        change: function(e, object){
            /* selectMenuID = $(e.target).parents('.ui-selectmenu-menu-dropdown').attr('id');
            selectMenuTrigger = $('a[aria-owns=' + selectMenuID + ']');
            if (object.index != 0) {
                selectMenuTrigger.removeClass('ui-state-value-default');
            } else {
                selectMenuTrigger.addClass('ui-state-value-default');
            }; */
        },
        width: 200,
        disable_search: true
    },

    events: {
        'click .line-item-delete':              'destroy',
        'click .js-add-association button':     'associationsOpen',
        'keydown .line-amount':                 'keyLineAmount',
        'click .tracked-item-heading':          'associationsOpen',
        'click .delete-association':            'deleteAssociation'
    },

    //##BACKBONE OVERRIDES
    initialize: function (options) {
        log('LineItemView:initialize');

        var view = this;

        _.bindAll(this, 'destroy', 'render', 'associationsOpen', 'deleted',
            'updateAssociation', 'updateLineItemValues', 'keyLineAmount');

        this.model.view = this;

        //$$.genericView.prototype.initialize.call(this);

        this.model.on('change:deleted', this.deleted);
        this.model.on('change:association', this.updateAssociation);

        //this.modelBinder = new Backbone.ModelBinder();

        return this;
    },

    //##PARENT CLASS OVERRIDES
    getData: function(){
        var data = $$.genericView.prototype.getData.call(this);

        //lineitem specific data harvesting ops
        data.account = this.$('.line-item-category select').val();
        data.amount = this.$('[name="currency[lineAmount]"]').autoNumericGet();
        data.association = {
            id: this.$('.js-association').val()
        };
        data.location = {
            id:     data['location[id]'],
            title:  data['location[title]']
        };

        delete data['location[id]'];
        delete data['location[title]'];
        delete data['currency[lineAmount]'];

        return data;
    },

    //##OTHER METHODS
    renderForSaving: function(){
        // Call updateLineItemValues just in case the user did not edit/key
        // any lineitem fields.
        this.updateLineItemValues();
        
        var harvestedData = this.getData(),
            data;

        this.model.set(harvestedData, { silent: true });
        data = this.model.toJSON();

        data.cOrder = $$.lineItems.indexOf(this.model);
        $('.js-hidden-inputs').append($(this.templates.save).tmpl(data));
    },

    renderForDeletion: function(){
        var data = this.model.toJSON();

        data.cOrder = $$.lineItems.indexOf(this.model);

        $('.js-hidden-inputs').append($(this.templates.deleted).tmpl(data));
    },

    destroy: function () {
        log('LineItemView:destroy');

        var data = this.model.toJSON();

        //kill any tooltips prior to removal or twipsy gets confused and leaves it hanging there
        // this.$el.find('[data-toggle="tooltip"]').each(function(idx, itm) {
        //     $(itm).twipsy('hide');
        // });

        $$.events.trigger('lineitem:destroy', this.model);

        return this;
    },

    deleted: function(){
        $.each(this.subviewEls, function(idx, itm){
            if (itm !== ''){
                itm.remove();
            }
        });

        this.close();
    },

    deleteAssociation: function(){
        this.model.set({
            association: $$.LineItem.prototype.defaults.association
        });

        this.subviewEls.association.find('.js-existing-association').hide();
        this.subviewEls.association.find('.js-add-association').show();

        this.subviewEls.association.find('input').remove();
    },

    associationsOpen: function (e) {
        log('LineItem:associationsOpen');

        //don't open another one if the first one hasn't loaded yet.
        if ($('#new-association').hasClass('loading')){
            return false;
        }

        new $$.AssociationModalView({
            model: this.model
        });

        e.preventDefault();

        return this;
    },

    updateLineItemValues: function (e) {
        log('LineItemView:updateLineItemValues');
        var account = this.$('.line-item-category select').val(),
            amount = this.$('.line-item-amount input').autoNumericGet(),
            description = this.$('.line-item-description input.description').val(),
            charge_units = this.$('.line-item-quantity input').val(),
            date = '',
            invoicee = '',
            $meta = this.subviewEls.extraMeta;

        if ($meta != '') {
            date = $meta.find('.line-item-date input').val();
            invoicee = $meta.find('.line-item-invoicee select').val();
        }

        this.model.set({
            account: account,
            description: description,
            amount: parseFloat(amount),
            charge_units: charge_units && charge_units.replace ? charge_units.replace(',', '.') : charge_units,
            date: date,
            invoicee: invoicee
        });
    },

    render: function () {
        log('LineItemView:render');
        var data = this.model.toJSON();
        this.subviewEls = {};

        data.categories = $$.allowedCategories;
        data.cid = this.model.cid;
        data.cOrder = $$.lineItems.indexOf(this.model);
        data.service_level = $$.settings.service_level;
        if (data.charge_units && data.charge_units.replace) {
            data.charge_units = data.charge_units.replace(',', '.');
        }
        // Marco's note/TODO: I don't think this should ever be needed.
        // Anything expense specific should be in the Expense Line Item View.
        data.is_expense = $('#expenses-new').length ? true : false; //todo: should just be two different templates specified on the object

        // TODO: On save, we were showing duplicate lineItems/association
        // rows, because the old ones were not removed from the DOM.
        // This needs a proper fix
        this.$el.html('');

        //render the association template
        this.subviewEls.association = $(this.templates.association).tmpl(data).appendTo(this.$el);
        //decide whether we are showing the add association button or an existing association
        if (!('id' in data.association) || data.association.id === 0){
            this.subviewEls.association.find('.js-add-association').show();
        } else {
            this.subviewEls.association.find('.js-existing-association').show();
        }

        // set the lineItem main row
        this.subviewEls.lineitem = this.$el.append($(this.templates.main).tmpl(data));

        this.renderOps(this.$el);

        this.$el.addClass('lineitems');

        this.$el.attr('id', 'association-' + (this.model.get('id') || this.model.collection.indexOf(this.model)));

        // restrict quantity to numbers only
        $('.line-item-quantity input', this.el).numeric();

        // allow numbers only
        $('input[name="currency[lineAmount]"]', this.el).currencyInput().trigger('blur');

        // force a refresh of the line amount check
        $('#id_amount').trigger('change'); //todo: or just call calcSum? investigate

        this.$('input, select').on('change', this.updateLineItemValues);

        //this is not working...
        /*this.modelBinder.bind(this.model, this.el, {
            account:            '.line-item-category select',
            amount:             {
                selector: '.line-item-amount input',
                converter: function(direction, value){
                    if (direction === 'ViewToModel'){
                        return view.$('.line-item-amount input').autoNumericGet();
                    }
                }
            },
            charge_units:       '.line-item-quantity input',
            //date:               '.line-item-date input',
            description:        '.line-item-description input.description',
            //invoicee:           '.line-item-invoicee select',
            //location:           '.line-item-location input'
        });*/

        return this;

    },

    updateAssociation: function(model){
        var data = model.toJSON();
        data.cOrder = $$.lineItems.indexOf(this.model);

        this.subviewEls.association.remove();
        this.subviewEls.association = $(this.templates.association).tmpl(data).insertBefore(this.subviewEls.lineitem.find('.line-item').eq(0));
        if (model.get('association').id === 0){
            this.subviewEls.association.find('.js-add-association').show();
        } else {
            this.subviewEls.association.find('.js-existing-association').show();
        }
    },

    keyLineAmount: function (event) {
        log('LineItemView:keyLineAmount');
        var row, lineItemsTotal, expenseTotal;


        if (event.keyCode !== 9) {
            // check if key pressed was not tab
            return this;
        }

        row = $(event.target).parents('tr:first');
        lineItemsTotal = $$.lineItems.getLineItemsTotal();
        expenseTotal = parseFloat($('#id_amount').autoNumericGet()).toFixed(2);

        if (lineItemsTotal != expenseTotal){
            $$.events.trigger('lineItem:addEmpty');
        }
    }
});

$$.LineItemFormAppView = $$.genericView.extend({
    /*
     * Handles LineItemFormAppView creation JavaScripts
     */

    name: 'lineItemFormAppView',
    el: $('#awarnys'),
    lineItemsAppendTarget: $('.line-items tfoot'),
    lineItemViewClass: $$.LineItemView,
    modal: undefined,
    name: 'line-item-form-app-view',

    events: {
        'submit .line-item-form':       'save',
        'click #new-lineitem-button':   'addEmptyLineItem'
    },

    initialize: function (options) {
        _.bindAll(this, 'initializeLineItems', 'save', 'addedLineItem',
                'addEmptyLineItem', 'removedLineItem', 'calcSum');

        $$.lineItems.on('add', this.addedLineItem);
        $$.lineItems.on('change:deleted', this.removedLineItem);
        $$.lineItems.on('change:amount', this.calcSum);
        $$.lineItems.on('remove', this.calcSum);

        this.initializeLineItems();

        $$.events.bind('lineItem:addEmpty', this.addEmptyLineItem);
    },

    initializeLineItems: function () {
        log('LineItemForm:initializeLineItems');

        var lineItem = new $$.LineItem({ charge_type: 'S' });

        //if there are no initial line items, add an empty one.
        if (!$$.lineItems.length) {
            log('=== LINEITEMS:EMPTY ===');
            $$.lineItems.add(lineItem);
            return this;
        }

        //order of ops

        //iterate through existing line items, if any
            //render each, 
            //add to DOM, 
            //add any bindings, 
            //flip any hide/show stuff that needs to happen

        //1. transpose invoicee id onto main model (not sure why)
        //2. decide whether to add a lineitem with an association, or one without.
        $$.lineItems.each(function(item, key) {
            item.set({'invoicee': item.get('invoicee').id });
            this.addedLineItem(item);
        }, this);

        this.calcSum();
    },

    //Notes
    //there should be different view attributes to determine what type to render: associated, unassociated, expense type, invoice type
    //this decision should be made on each individual view, simply by providing the proper render method on each to do what it needs
    //each view should have everything it needs in order to modulate, as well

    //render a lineitem and insert it into the DOM
    addedLineItem: function(lineItem){
        log('LineItemForm:addedLineItem');
        //create view instance
        var view = new this.lineItemViewClass({
                model: lineItem
            }),
            firstRowEl = $(view.el).find('td:first select');

        lineItem.view = view;

        //render and append the view to the page.
        this.lineItemsAppendTarget.before(view.render().el);

        //probably switch to event binding?
        if ('setupLocationAutocomplete' in this) {
            view.setupLocationAutocomplete(view.$el.find('.line-item-location input'));
        }
    },

    //literally add an empty line item
    addEmptyLineItem: function(e){
        log('LineItemForm:addEmptyLineItem');
        var lineItem = new $$.LineItem({ charge_type: 'S' }),
            lastLineItems,
            lastLineItem,
            $firstLineItem = $('.line-item-amount .line-amount').eq(0),
            expenseAmount = parseFloat($('#id_amount').val()),
            expenseAmountDiff = (expenseAmount - $$.lineItems.getLineItemsTotal()).toFixed(2);

        //if this came from a click on the new line item button, just add the lineitem
        if (e !== undefined) {
            e.preventDefault();
            $$.lineItems.add(lineItem);
        }

        //
        // When a line item is added to an expense with existing line items,
        // we need to pre-fill the new line-item "amount" field with the
        // expense total minus the sum of line-item amounts.
        // This new amount may be negative.
        //
        //this first line is insane, todo: make those total methods never return NaN
        if (expenseAmountDiff != 'NaN') {
            if ($firstLineItem.val() == ''){
                $firstLineItem.val(expenseAmountDiff);
                $$.lineItems.models[0].set({ amount: expenseAmountDiff });
            } else {
                if ($$.lineItems.length && expenseAmountDiff !== '0.00') {
                    lineItem.set({ amount: expenseAmountDiff });
                    $$.lineItems.add(lineItem);
                }
            }
        }
    },

    //
    // Check if there is any visible association
    // and if not, show the blank state
    //
    removedLineItem: function (lineItem) {
        log('LineItemForm:removedLineItem');
        var visibleLineItems = $$.lineItems.filter(function(lineItem){
            return !lineItem.get('deleted');
        });

        if (!visibleLineItems.length) {
            this.addEmptyLineItem();
        }

        this.calcSum();
    },

    save: function () {
        log('lineitem:save');

        //remove any existing hidden inputs, though there shouldn't be any there, in theory
        this.$el.find('.js-hidden-inputs').empty();

        //iterate through to render deleted lineitems as deleted inputs
        $$.lineItems.each(function(lineItem, idx){
            if (lineItem && (lineItem.isEmpty() || lineItem.get('deleted'))){
                //only render hidden inputs for existing lineitems, we don't care if they deleted other ones, so we remove them
                if (!lineItem.get('existing')){
                    $$.lineItems.remove(lineItem);
                }
            } 
        });

        //sort the collection by existing lineitems
        $$.lineItems.saving = true;
        $$.lineItems.sort();
        
        //update lineitem models from form data (unless we get modelBinder working)
        //then render all the hidden inputs
        $$.lineItems.each(function(lineItem, idx){
            if (lineItem.get('deleted')){
                lineItem.view.renderForDeletion();
            } else {
                lineItem.view.renderForSaving();
            }
        });

        $('#id_lineitems-TOTAL_FORMS').val($$.lineItems.length);
    },

    //todo this should be moved to the lineitem view
    addedAssociation: function (association) {
        log('LineItemFormAppView:addAssociation');

        // create Tracked Object View
        var view = new this.associationViewClass({
            model: association
        });

        this.calcSum(); //not sure we really need to do this, does it change pricing?

        return this;
    },

    //calculate the sum of all line items
    calcSum: function () {
        log('LineItemForm:calcSum');
        var html = '',
            lineItemsTotal = $$.lineItems.getLineItemsTotal();

        $('.total-amount')
            .html($.autoNumeric.Format(null, lineItemsTotal))
            .data('total-sum', lineItemsTotal);
    },

    destroy: function () {
        return this;
    }
});

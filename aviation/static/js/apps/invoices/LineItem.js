$$.InvoiceLineItemView = $$.LineItemView.extend({

    templates: {
        invoiceLineItem:            '#template-line-item-invoice',
        association:                '#template-line-item-association',
        deleted:                    '#template-line-item-delete',
        main:                       '#template-line-item-main',
        save:                       '#template-line-item-invoice-save'
    },

    customEvents: {
        'change input,select':   'updateLineItemValues'
    },

    //##INHERITED METHOD OVERRIDES
    isEmpty: function(){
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
    },

    deleted: function(){
        this.close();
    },

    keyLineAmount: function (event) {
        log('LineItemView:keyLineAmount');
        /*var row, lineItemsTotal, expenseTotal;
            

        if (event.keyCode !== 9) {
            // check if key pressed was not tab
            return this;
        }

        row = $(event.target).parents('tr:first');
        lineItemsTotal = $$.lineItems.getLineItemsTotal();
        expenseTotal = parseFloat($('#id_amount').autoNumericGet()).toFixed(2);

        if (lineItemsTotal != expenseTotal){
            $$.events.trigger('lineItem:addEmpty');
        } */
    },

    updateLineItemValues: function (event) {
        log('InvoiceLineItemView:updateLineItemValues');
        var data = this.model.toJSON();

        data.account = this.$('.line-item-category select').val();

        if (this.model.get('charge_type') == 'S') {
            data = _.extend(data, {
                amount: this.$('.line-item-amount input').autoNumericGet(),
                description: this.$('.line-item-description input').val(),
                charge_units: parseFloat(this.$('.line-item-quantity input').val())
            });
        } else if (this.model.get('charge_type') == 'U') {
            data.amount = parseFloat(this.$('.line-item-amount input').autoNumericGet());
        }

        // TODO: Remove the next 2 lines when the line item edit security
        // issues are fixed
        data.amount = parseFloat(this.$('.line-item-amount input').autoNumericGet());
        data.charge_units = this.$('.line-item-quantity input').val();

        this.model.set(data);
    },

    renderForSaving: function(){
        var harvestedData = this.getData(),
            data;

        //little data massaging needed
        for (var key in harvestedData){
            if (!!key.match(/tracked_object/)){
                harvestedData.association.id = harvestedData[key];
                delete harvestedData[key];
            }
        }

        this.model.set(harvestedData, { silent: true });
        data = this.model.toJSON();

        data.cOrder = $$.lineItems.indexOf(this.model);

        $('.js-hidden-inputs').append($(this.templates.save).tmpl(data));
    },

    render: function () {
        log('InvoiceLineItemView:render');

        if (this.model.get('charge_type') == 'S') {
            // if it's a standalone charge
            // all fields should be editable
            this.model.set({ is_expense: false });
            $$.LineItemView.prototype.render.call(this);
            return this;
        }

        var data = this.model.toJSON();
        data.is_expense = false;
        data.categories = $$.allowedCategories;
        data.cid = this.model.cid;
        data.cOrder = $$.lineItems.indexOf(this.model);

        // set the lineItem main row
        this.subviewEls.lineitem = $(this.templates.invoiceLineItem).tmpl(data).appendTo(this.$el);

        // select menu plugin
        this.$('.line-item-category select').chosen(this.selectMenuSettings);

        if (this.model.get('charge_type') != 'E') {
            // allow numbers only
            $('input[name="currency[lineAmount]"]', this.el).currencyInput().trigger('blur');
        }

        this.renderOps(this.$el);

        return this;
    }
});

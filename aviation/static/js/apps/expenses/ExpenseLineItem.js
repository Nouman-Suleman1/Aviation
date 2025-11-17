$$.ExpenseLineItemView = $$.LineItemView.extend({

    templates: {
        main:           '#template-line-item-main',
        extraMeta:      '#template-line-item-extra-meta',
        association:    '#template-line-item-association',
        deleted:        '#template-line-item-delete',
        save:           '#template-line-item-expense-save'
    },

    //events inherited from LineItemView by way of renderOps generic view method (base.js)

    initialize: function (options) {
        log('ExpenseLineItemView:initialize');
        _.bindAll(this, 'destroy', 'render', 'associationsOpen',
            'updateLineItemValues', 'keyLineAmount');

        this.model.view = this;

        $$.LineItemView.prototype.initialize.call(this);

        return this;
    },

    render: function () {
        log('ExpenseLineItemView:render');

        //call generic line item render
        $$.LineItemView.prototype.render.call(this);

        return this;
    },

    customRender: function(){
        //perform any additional ops based on line item type
        var data = this.model.toJSON(),
            $meta;

        data.cOrder = $$.lineItems.indexOf(this.model);
        log('LineItemView:renderExtra', data.cOrder);
        data.invoicees = $$.invoicees ? $$.invoiceeChoicesToJson($$.invoicees) : null;
        data.service_level = $$.settings.service_level;

        //render extra meta info
        $meta = $(this.templates.extraMeta).tmpl(data).appendTo(this.$el);
        // date picker
        $meta.find('.line-item-date input').datepicker($$.datepickerSettings);
        // update line item values on change
        $meta.find('input, select').on('change', this.updateLineItemValues);

        if (data.service_level.has_invoicing){
            $meta.find('.line-item-invoicee select').chosen(this.selectMenuSettings);
        }

        //store the rendered view on the views subobject
        this.subviewEls.extraMeta = $meta;

        this.setupLocationAutocomplete();
    },

    setupLocationAutocomplete: function($lineItemLocationInput){
        var view = this,
            currentLocation = this.model.get('location'),
            $lineItemLocationInput = this.subviewEls.extraMeta.find('.line-item-location input'),
            $lineItemHiddenInput = $lineItemLocationInput.parents('td').find('.line-item-location-hidden');

        $lineItemLocationInput.autocomplete({
            source: $$.locationsUrl,
            minLength: 2,
            open: this.highlightTerm,
            select: function(event, ui) {
                var val = ui.item.value;

                $lineItemLocationInput.val(val);
                $lineItemHiddenInput.val(val);
                $(this).val(ui.item.label);
                view.model.set({
                    location: {
                        id: val,
                        name: ui.item.label
                    }
                });

                return false;
            },
            //to catch empty field case
            change: function(e){
                var val = $(e.target).val();

                if (val === ''){
                    $lineItemLocationInput.val(val);
                    $lineItemHiddenInput.val(val);
                    view.model.set({
                        location: {
                            id: val,
                            name: ''
                        }
                    });
                }
            },
            focus: function(event, ui) {
                $lineItemLocationInput.val(ui.item.label);

                return false;
            }
        });

        if (currentLocation && currentLocation.id) {
            $lineItemLocationInput.val(currentLocation.name);
            $lineItemLocationInput.parents('td').find('.line-item-location-hidden').val(currentLocation.id);
        }
    }
});

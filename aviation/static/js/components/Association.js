$$.AssociationModalView = Backbone.View.extend({

    initialize: function (options) {
        _.bindAll(this, 'associationsOpen', 'associationsChangeYear',
            'associationSelect', 'dialogOpen', 'dialogResize');

        this.associationsOpen();
    },

    associationsOpen: function (event) {
        var url = event ? event.currentTarget.href : $$.associationsModalUrl;

        $('#new-association').addClass('loading');
        $.get(url, this.dialogOpen);

        return false;
    },

    associationsChangeYear: function (event) {
        log('ExpenseForm:associationsChangeYear');
        $('#new-association').addClass('loading');
        $.get($(event.target).val(), this.dialogOpen);
        event.preventDefault();

        return this;
    },

    associationSelect: function (e) {
        log('ExpenseForm:associationSelect');
        var data = $(e.currentTarget).data(),
            noAssociationSelected = !('id' in data);

        e.preventDefault();
        
        if (data.id === this.model.get('association').id) {
            // if new association is the same as old association
            this.modal.dialog('close');
            return this;
        } else if (this.model.get('association').id === 0 && noAssociationSelected) {
            // if there was NO association and no association was selected
            this.modal.dialog('close');
            return false;
        } else {
            // if no association was selected
            if (noAssociationSelected) {
                this.model.set({ association: this.model.defaults.association });
            } else {
                //assocation selected, set it (triggers re-render)
                this.model.set({ 
                    association: { 
                        id:     data.id,
                        title:  data.title
                    } 
                });
            }

            // close modal
            this.modal.dialog('close');
        }

        return this;
    },

    tripExpand: function (event) {
        log('AssociationModalView:tripExpand');
        var tripNode = $(event.target).parents('li:first'),
            legsNode = tripNode.find('.legs');

        if (legsNode.is(':hidden')) {
            legsNode.show();
            tripNode.addClass('active');
        } else {
            legsNode.hide();
            tripNode.removeClass('active');
        }
        event.preventDefault();
    },

    dialogOpen: function (html, test) {
        log('dialogOpen');
        if (this.modal) {
            this.modal.remove();
        }
        this.modal = $(html).dialog({
            autoResize: true,
            autoOpen: true,
            dialogClass: 'associations',
            modal: true,
            resizable: false,
            close: function () {
                $(window).unbind('dialog:resize');
            },
            width: 900
        });

        //highlight selected one, if there is one
        var currentAssociationId = this.model.get('association').id;

        //todo: insufficient; can also be a leg, which means trip needs to pop open and highlight leg.
        if (currentAssociationId !== 0){
            $('.associations a[data-id=' + currentAssociationId + ']').parent('li').addClass('selected');
        }

        $('#new-association:not(.loading) #trip-years').bind('change', this.associationsChangeYear);
        $('#new-association:not(.loading) .tabs a:not(.tracked-select)').bind('click', this.associationsOpen);
        $('#new-association:not(.loading) a.show-legs').bind('click', this.tripExpand);
        $('#new-association:not(.loading) a.tracked-select').bind('click', this.associationSelect);
        $('#new-association').removeClass('loading');

        return this;
    },

    dialogResize: function (options) {
        log('ExpenseFormAppView:dialogResize');
        this.modal.dialog('close').dialog('option', options).dialog('open');
    }

});

$$.LesseeAppView = Backbone.View.extend({
	/*
    * Handles lessee Edit Modal
    */

    el: $('#lessee-list'),

    events: {
        'click #lessee-add-lessee': 'lesseeEditModal'
    },

    templates: {
        lesseeName: $('#template-lessee-row').html()
    },

    initialize: function (options) {
		_.bindAll(this,
            'lesseeCancelForm',
            'lesseeEditSubmit',
            'lesseeEditCallback',
            'lesseeEditModal',
            'lesseeFormSubmit',
            'lesseeAddSubmit',
            'lesseeAddCallback');

        this.modalSettings = {
            modal: true,
            autoOpen: true,
            resizable: false,
            width: 500,
            minHeight: 100
        };

        $(document).on('click', '#lessee-list tr', this.lesseeEditModal);
        $(document).on('click', '.js-new-lessee', this.lesseeNewModal);
        $(document).on('submit', 'form#lessee-edit-form', this.lesseeEditSubmit);
        $(document).on('submit', '#lessee-new-form', this.lesseeAddSubmit);
        $(document).on('submit', 'form.lessee-form', this.lesseeFormSubmit);
        $(document).on('click', '#cancel-lessee-form', this.lesseeCancelForm);
    },

    lesseeCancelForm: function (e) {
        // close modal dialog
        $('#modal-container').dialog('close');
    },

    lesseeEditSubmit: function (e) {
        e.preventDefault();

        log('lesseeAppView:lesseeEditSubmit');
        $$.ajaxSubmit(e.target, this.lesseeEditCallback);
    },

    lesseeFormSubmit: function (e) {
        e.preventDefault();

        log('lesseeAppView:lesseeFormSubmit');
        $$.ajaxSubmit(e.target, this.lesseeEditCallback);
    },

    lesseeAddSubmit: function(e){
        e.preventDefault();

        $$.ajaxSubmit(e.target, this.lesseeAddCallback);
    },

    lesseeAddCallback: function(data){
        var lesseeNode;

        // don't do anything if there was an error
        // jsonit handles that
        if (!data.success) {
            return this;
        }

        data.details.url = '/' + $$.settings.client + '/lessee/' + data.details.pk + '/edit/'; 

        lesseeNode = $.tmpl(this.templates.lesseeName, data.details);

        this.insertNode(lesseeNode);
        this.applyStateToLesseeRow(lesseeNode, data);

        // close modal dialog
        $('#modal-container').dialog('close');

        return this;
    },

    lesseeEditCallback: function (data) {
        log('lesseeAppView:lesseeEditCallback');
        var lesseeNode;

        // don't do anything if there was an error
        // jsonit handles that
        if (!data.success) {
            return this;
        }

    
        if (data.redirect_url) {
            window.location.href = data.redirect_url;
            return this;
        }
    

        $('.lessee-row.js-pk-' + data.details.pk).remove();
        data.details.url = '/' + $$.settings.client + '/lessee/' + data.details.pk + '/edit/';
        lesseeNode = $.tmpl(this.templates.lesseeName, data.details);

        this.insertNode(lesseeNode);
        this.applyStateToLesseeRow(lesseeNode, data);

        // close modal dialog
        $('#modal-container').dialog('close');

        return this;
    },

    applyStateToLesseeRow: function(lesseeNode, data){
        // update navigation
        if (data.details.active) {
            lesseeNode.removeClass('lessee-inactive');
        } else {
            lesseeNode.addClass('lessee-inactive');
        }
    },

    insertNode: function ($node) {
        var $nameElements;

        $nameElements = $('.lessee-row a');

        //grab value of name and compare to determine the insertion index
        $nameElements.each(function(idx, itm){
            if ($(itm).html().toLowerCase() > $node.find('a').html().toLowerCase()) {
                $node.insertBefore($('.lessee-row').eq(idx));
                return false;
            } else {
                $('.lessee-row').parents('tbody').append($node);
            }
        });

        // new users are always active, so show them with an animation
        $node.fadeIn('slow');
    },

    lesseeEditModal: function (e) {
        log('lesseeEditModal');

        var url = (e.target.nodeName !== 'tr') ? $(e.target).parents('tr').attr('data-href') : $(e.target).attr('data-href');

        $('#modal-container').load(url, $$.ajaxModalCallback);

        return false;
    },

    lesseeNewModal: function(e){
        var url = $(e.target).attr('href');

        $('#modal-container').load(url, $$.ajaxModalCallback);

        return false;
    }
});

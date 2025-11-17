$$.CategoryAppView = Backbone.View.extend({
    //#CategoryAppView (inherits from Backbone.View)
    //Handles category add/edit modal

    el: $('#categories-show'),
    opMode: '',

    //this should be refactored to use row templates asap.
    templates: {
        select:     '#template-select-box'
    },

    //the events hash should actually be used here, but that would require changing this page to fire up modal views only when asked
    //otherwise the events won't be bound since the elements are ajaxed in. (which should also change.)
    //ultimately we should have a global modal backbone view object.

    //##initialize
    //standard initialize function.
    //replaces render function since this view is being used improperly.
    initialize: function (options) {
        var view = this;

        _.bindAll(this, 'categoryEditCallback', 'categoryController',
                  'categoryModal', 'categoryAddCallback',
                  'categoryDelete', 'categoryDeleteCallback');

        $$.genericView.prototype.precompileTemplates.call(this);

        this.modalSettings = {
            modal: true,
            autoOpen: true,
            resizable: false,
            width: 500,
            minHeight: 100
        };

        $(document).on('click', '.js-add', function(e){
            e.preventDefault();
            view.opMode = 'add';
            view.categoryModal(e);
        });

        $(document).on('click', '.js-edit', function(e){
            e.preventDefault();
            view.opMode = 'edit';
            view.categoryModal(e);
        });

        $(document).on('click', '#category-delete-trigger', function(e){ 
            e.preventDefault();

            var url = $('#category-delete-trigger').attr('href'),
            catID = $('#category-delete-trigger').attr('data-id');

            view.categoryDelete(url, catID, e);
        });

        $(document).on('change', '#category-filter', function(e){ 
            view.filter($(e.target).val()); 
        });

        $(document).on('submit', '#categories-form', this.categoryController);
        $(document).on('click', '.js-account-type input', this.parentCategoryInputToggle);

        $('#category-filter').change();
    },

    //##filter
    //filters the categories by active or inactive type.
    filter: function(type){
        $('.category').hide();

        if (type === 'show_active'){
            $('.category.js-active').show();
            $('.category.js-inactive').hide();
        } else if (type === 'show_inactive'){
            $('.category.js-inactive').show();
            $('.category.js-active').hide();
        } else {
            $('.category').show();
        }
    },

    //##categoryController
    //decides which mode to execute a categories form submit through: add or edit.
    //refactor, terrible to test
    categoryController: function(e){
        e.preventDefault();

        var $form = $('#categories-form'),
            $hiddenParentCategoryInput = $form.find('#id_parent'),
            selectedParentCategory;

        if (this.opMode === 'add') {
            //need to alter form to remove the parent category selects and inject a hidden input with the selected parent value (if any)
            //because django forms is tedious
            if ($form.find('input:radio:checked').val() === 'I'){
                selectedParentCategory = $form.find('.js-parent-income select').val();
            } else {
                selectedParentCategory = $form.find('.js-parent-expense select').val();
            }

            $hiddenParentCategoryInput.val(selectedParentCategory);

            $$.ajaxSubmit($form[0], this.categoryAddCallback);
        } else {
            $$.ajaxSubmit($form[0], this.categoryEditCallback);
        }
        return false;
    },

    //##categoryEditCallback
    //executes upon receipt of a request to edit a category.
    categoryEditCallback: function (data) {
        var categoryNavNode = $('#category-' + data.details.pk);

        // don't do anything if there was an error
        // jsonit handles that
        if (!data.success) {
            return this;
        }

        // update navigation
        if (data.details.active) {
            categoryNavNode.removeClass('js-inactive');
            categoryNavNode.addClass('js-active');
        } else {
            categoryNavNode.addClass('js-inactive');
            categoryNavNode.removeClass('js-active');
        }

        categoryNavNode.children('a').text(data.details.title);

        // close modal dialog
        $('#modal-container').dialog('close');
        $('#category-filter').change();

        return this;
    },

    //##categoryAddCallback
    //executes upon receipt of a request to add a category.
    categoryAddCallback: function (data) {
        if (data.success === false) {
            // do nothing, so errors can be shown in the modal
            return this;
        }

        // refresh category list
        $('.content-wrapper').empty();
        $('.content-wrapper').append(data.details.html);

        // close modal dialog
        $('#modal-container').dialog('close');
        $('#category-filter').change();

        return this;
    },

    //##categoryModal
    //loads a modal window for adding or editing a category.
    categoryModal: function (e) {
        var view = this;

        $('#modal-container').load(e.target.href, function (responseText, textStatus, XMLHttpRequest)  {
            var $modal = $('#modal-container');

            // bind checkbox tooltips and default events
            $$.ajaxModalCallback(responseText, textStatus, XMLHttpRequest);

            //set up fancy select widgets
            $modal.find('.chosen-no-search').chosen({ disable_search: true });
            $modal.find('.chosen').chosen();

            //on edit, disable account type (income vs expense)
            if (view.opMode == 'edit'){
                $modal.find('.js-account-type input').attr('disabled', 'disabled');
            } else {
                $modal.find('.js-account-type input').eq(1).click();
            }

            view.parentCategoryInputToggle();

            return this;
        });

        return false;

    },

    //##parentCategoryInputToggle
    //make sure relevant category select is only one showing (based off income vs expense value)
    parentCategoryInputToggle: function(){
        var $modal = $('#modal-container'),
            selectedValue = $('#categories-form').find('input:radio:checked').val();

        if (selectedValue === 'I'){
            $modal.find('.js-parent-income').show();
            $modal.find('.js-parent-expense').hide();
        } else {
            $modal.find('.js-parent-expense').show();
            $modal.find('.js-parent-income').hide();
        }
    },

    //##categoryDelete
    //initiates a request to delete a category.
    categoryDelete: function (url, catID, e) {
        var view = this;

        $.ajax({
            type: 'post',
            url: url,
            success: function(data) {
                view.categoryDeleteCallback(data, catID, e);
            }
        });
    },

    //##categoryDeleteCallback
    //executes upon receipt of a request to delete a category.
    categoryDeleteCallback: function (data, cat) {
        if (data.success === false) {
            return this;
        }

        // remove the category from list and close modal
        $('#category-' + cat).remove();
        $('#modal-container').dialog('close');

        return this;
    }
});

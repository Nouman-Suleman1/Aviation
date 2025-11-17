$$.UserAppView = Backbone.View.extend({

    //set prop defaults to avoid fallover
    currentUserEdit: false,

    el: $('#people-index'),

    templates: {
        userRow: '#template-user-row'
    },

    events: {
        //'click #toggle-inactive-users': 'toggleInactiveUsers',
        'click .js-edit':               'modal',
        'click .js-read-only':          'readOnlyModal',
        'click #person-add':            'modal'
    },

    initialize: function (options) {
        _.bindAll(this, 'readOnlyModal', 'modal', 'openDialog',
                'resendInvitation', 'resendInvitationCallback',
                'userEditSubmit', 'userEditCallback',
                'userAddSubmit', 'userAddCallback',
                'renderUserNode');

        this.modalSettings = {
            modal: true,
            autoOpen: true,
            resizable: false,
            width: 600,
            minHeight: 100
        };

        //make sure objects from html file are actually available.
        //this is exactly why we shouldn't specify that stuff there, but not sure best way to work around.
        if (!('user' in $$)){
            $$.user = {
                modal: {
                    configs: {
                        defaultAvatarUrl: '',
                        avatarEditUrl: ''
                    }
                }
            };
        }

        $$.genericView.prototype.precompileTemplates.call(this);

        $(document).on('click', '#resend-invitation', this.resendInvitation);
        $(document).on('submit', '#people-edit-form', this.userEditSubmit);
        $(document).on('submit', '#people-new-form', this.userAddSubmit);
        $(document).on('change', '#people-filter', this.filter);

        $$.events.trigger('page:rendered');
    },

    filter: function(e){
        var category = $(e.target).val();

        $('.user-account').hide();

        if (category === 'show_active'){
            $('#people-index').removeClass('inactive-users').addClass('active-users');
            $('.user-account.active').show();
        } else if (category === 'show_inactive'){
            $('#people-index').removeClass('active-users').addClass('inactive-users');
            $('.user-account.inactive').show();
        } else {
            $('.user-account').show();
        }
    },

    readOnlyModal: function (e) {
        e.preventDefault();

        /*
            loads prerendered html snippet from profile_row.html
            and renders it into the modal
        */
        var userId = $(e.target).attr('data-id');
            userContent = $('#readonly-' + userId).html();

        $('#modal-container').html(userContent);
        $('#modal-container').dialog(this.modalSettings);
    },

    modal: function (e) {
        e.preventDefault();

        $('.avatar-management .photo img').off();

        this.userNode = $(e.target).parents('.user-account:first');
        if (this.userNode.parents('#current-user').length > 0){
            this.currentUserEdit = true;
        }

        return $('#modal-container').load(e.target.href, this.openDialog);
    },

    openDialog: function () {
        $('#modal-container').dialog(this.modalSettings);

        if ('instance' in $$.user.modal){
            delete $$.user.modal.instance;
        }

        $$.user.modal.instance = new $$.UserModalAppView($$.user.modal.configs);

        //tooltips
        // $('#modal-container label[title]').twipsy({
        //     placement: 'right',
        //     delayOut: 200
        // });
    },

    resendInvitation: function (e) {
        var resendButton = $('#resend-invitation'),
            sendingLabel = 'Sending..';
        if (resendButton.text() !== sendingLabel) {
            resendButton.text(sendingLabel);
            jQuery.get(event.target.href, this.resendInvitationCallback);
        }
        e.preventDefault();
    },

    resendInvitationCallback: function (html) {
        $('#people-edit-form .profile-claim').html(html);
        $('#resend-invitation').remove()
    },

    userEditSubmit: function (e) {
        e.preventDefault();

        $$.ajaxSubmit(e.target, this.userEditCallback);
    },

    userEditCallback: function (data) {
        var $userNode,
            wasAdmin,
            userShowHide;

        // don't do anything if there was an error
        // jsonit handles that
        if (!data.success) {
            return this;
        }

        // close modal dialog
        $('#modal-container').dialog('close');

        // if user was deleted, remove the node
        if (data.details.deleted && this.userNode.length) {

            // check if current user is the only one in group
            // and hide group if apropriate
            if (this.userNode.parents('.user-accounts').children('.user-account').length == 1) {
                this.userNode.parents('section:first').fadeOut('slow');
            }
            this.userNode.fadeOut('slow', function () {
                $(this).remove();
            });

            return this;
        }

        // if user was edited
        $userNode = $('#user-' + data.details.id);
        wasAdmin = $userNode.parents('section:first').data('section') === 'administrators';
        userShowHide = function (node, active) {
            if (active) {
                node.removeClass('inactive');
                node.addClass('active');
                node.fadeIn('slow');
            } else {
                node.addClass('inactive');
                node.removeClass('active');
            }
        };

        data.details.unconfirmed = data.details.unconfirmed || false;
        data.details.current = $userNode.parents('#current-user').length > 0;

        // refresh the template
        if (this.currentUserEdit){
            $userNode.find('h3').html(data.details.name);
            $userNode.find('img').attr('src', data.details.avatar);
        } else {
            $userNode.hide().html(this.templates.userRow(data.details));
        }

        if (data.details.is_admin === wasAdmin || this.currentUserEdit) {
            // if is_admin is unchanged, refresh the user data
            userShowHide($userNode, data.details.active);
            this.currentUserEdit = false;
        } else {
            // check if current user is the only one in group
            // and hide group if apropriate
            if ($userNode.parents('.user-accounts').children('.user-account').length == 1) {
                $userNode.parents('section:first').hide();
            }

            // if is_admin changed, move the user to the appropriate area
            // and refresh the data
            $userNode.detach();
            this.renderUserNode($userNode, data.details.is_admin);
            userShowHide($userNode, data.details.active);
        }

        return this;
    },

    userAddSubmit: function (e) {
        e.preventDefault();

        $$.ajaxSubmit(e.target, this.userAddCallback);
    },

    userAddCallback: function (data) {
        // don't do anything if there was an error
        // jsonit handles that
        if (!data.success) {
            return this;
        }

        // create the new user's node
        var userNode = $('<li id="user-' + data.details.pk + '" class="user-account" style="display: none;">');

        // close modal dialog
        $('#modal-container').dialog('close');

        // render the user's template
        userNode.html(this.templates.userRow(data.details));

        this.renderUserNode(userNode, data.details.is_admin);
    },

    renderUserNode: function ($node, is_admin) {
        var $nameElements;

        // append the user to the appropriate area
         if (is_admin) {
            $nameElements = $('#administrators .user-account h3');

            //grab value of name and compare to determine the insertion index
            $nameElements.each(function(idx, itm){
                console.log($(itm).html().toLowerCase());
                console.log($node.find('h3').html().toLowerCase());
                if ($(itm).html().toLowerCase() > $node.find('h3').html().toLowerCase()) {
                    $node.insertBefore($('#administrators .user-account').eq(idx));
                    return false;
                }
            });

            $('#administrators').show();
        } else {
            $nameElements = $('#pilots .user-account h3');

            //grab value of name and compare to determine the insertion index
            $nameElements.each(function(idx, itm){
                if ($(itm).html().toLowerCase() > $node.find('h3').html().toLowerCase()) {
                    $node.insertBefore($('#pilots .user-account').eq(idx));
                    return false;
                }
            });

            $('#pilots').show();
        }

        // new users are always active, so show them with an animation
        $node.fadeIn('slow');
    }
});

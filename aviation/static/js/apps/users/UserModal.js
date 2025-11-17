$$.UserModalAppView = $$.UserFormAppView.extend({
    //todo: this is not instantiated properly and as a result this.$el comes up 
    //undefined at run time for any functions on this object. this is lame.
    el: $('#edit-person-dialog'),

    events: {},

    initialize: function (options) {
        _.bindAll(this, 'editAvatar', 'editAvatarSuccess', 
                        'openDialog');

        if ('defaultAvatarUrl' in options){
            this.defaultAvatarUrl = options.defaultAvatarUrl;
            this.avatarEditUrl = options.avatarEditUrl;
        }
        
        $(document).on('click', '.button-add', this.openDialog);
        $('#id_identity-avatar').on('change', this.editAvatar);
        $('.avatar-management .photo img, .avatar-management .js-photo-overlay')
            .on('click', function(e){ $('#id_identity-avatar').click(); });

        $('#change-password').on('change', this.togglePasswordForm);
        $('#change-password').collapsible();

        $('#edit-person-dialog').find('.footer .button').on('click', this.submitCheck);
    },

    submitCheck: function(e){
        if($(e.target).hasClass('disabled')){ 
            e.preventDefault();
        }
    },

    openDialog: function (e) {
        $('#id_identity-avatar').click();
    },

    avatarChanged: function(){
        $('#edit-person-dialog').find('.footer .button').removeClass('disabled');
        $('#edit-person-dialog').find('.photo').removeClass('loading');
    },

    editAvatar: function (e) {
        $('#edit-person-dialog').find('.footer .button').addClass('disabled');
        $('#edit-person-dialog').find('.photo').addClass('loading');

        $$.UserFormAppView.prototype.editAvatar.call(this, e);
    },

    togglePasswordForm: function (e) {
        var $node = $(e.target);

        //reset all the password fields if the user hides the form
        if (!$node.is('checked')) {
            $('#new_password').show();
            $('#id_password-old_password, #id_password-new_password1, #id_password-new_password2').val('');
        }
    }
});

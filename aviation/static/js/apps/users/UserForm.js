$$.UserFormAppView = Backbone.View.extend({

    el: $('#current-user'),

    initialize: function (options) {
        _.bindAll(this, 'editAvatar', 'editAvatarSuccess', 'removePhoto');

        this.avatarEditUrl = options.avatarEditUrl ? options.avatarEditUrl : '';
        this.defaultAvatarUrl = options.defaultAvatarUrl;

        this.$('#id_identity-avatar').change(this.editAvatar);
    },

    removePhoto: function (e) {
        log('UserFormAppView:removePhoto');

        var xhr = new XMLHttpRequest();
        xhr.addEventListener('load', this.editAvatarSuccess, false);
        xhr.open('POST', this.avatarEditUrl, true);
        xhr.setRequestHeader('X-CSRFToken', $.cookie('csrftoken'));
        xhr.send(new FormData());

        $(e.target).hide();

        e.preventDefault();
    },

    editAvatar: function (e) {
        log('UserFormAppView:editAvatar');

        if (!e.target.files.length) {
            return this;
        }

        /*
         * overrides this.save to use html5 FormData and AJAX uploads instead
         */
        var uploadIframe = window.frames['uploadFileIframe'],
            data = new FormData();

        uploadIframe.xhr = new XMLHttpRequest();
        this.xhr = uploadIframe.xhr;
        data.append('avatar', e.target.files[0]);
        this.xhr.addEventListener('load', this.editAvatarSuccess, false);
        this.xhr.open('POST', $('.js-photo-overlay').attr('data-url'), true);
        this.xhr.setRequestHeader('X-CSRFToken', $.cookie('csrftoken'));
        this.xhr.send(data);

        return this;
    },

    editAvatarSuccess: function (e) {
        log('UserFormAppView:editAvatarSuccess');
        var data = JSON.parse(e.target.responseText),
            avatar = this.defaultAvatarUrl;

        $('#id_identity-avatar').val('');

        if (data.details && data.details.url) {
            avatar = data.details.url;
        }

        $('.avatar-management img').attr('src', avatar);
        $('#user-' + data.details.id + ' img').attr('src', avatar);

        this.avatarChanged();
    },

    //noop here, overridden by objects that inherit from this.
    avatarChanged: function(){}
});

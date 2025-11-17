/*
 * Handle multiple upload of files
 */
$$.UploadAppView = Backbone.View.extend({

    initialize: function (options) {
        var view = this;

        _.bindAll(this, 'openDialog', 'attachFiles', 'addOne', 'removedOne');

        this.el = options.el ? options.el : $('#uploads');
        this.fileInputContainerEl = options.fileInputContainerEl ? options.fileInputContainerEl : $('.attachment-upload-container', this.el);
        this.fileInputEl = options.fileInputEl ? options.fileInputEl : $('.attachments-upload', this.el);
        this.listEl = options.listEl ? options.listEl : $('#attachments-list', this.el);
        this.buttonEl = options.buttonEl ? options.buttonEl : $('a.add', this.el);

        $(this.fileInputEl).on('change', this.attachFiles);

        this.attachments = new $$.AttachmentCollection();

        if (options.attachments) {
            _.each(options.attachments, this.addOne);
        }

        this.attachments.bind('destroy', this.removedOne);

        if (this.buttonEl) {
            this.buttonEl.bind('click', this.openDialog);
        }

        this.noReceiptsLink = this.$el.find('#id_no_receipt');
        this.noReceiptReason = this.$el.find('#id_no_receipt_reason');

        if (this.noReceiptsLink.length > 0){
            this.noReceiptsLink.on('click', function(e){
                if ($(e.target).attr('checked')) {
                    view.noReceiptReason.show();
                } else {
                    view.noReceiptReason.hide();
                }
            });
        }
    },

    openDialog: function (e) {
        this.fileInputEl.trigger('click');
        e.preventDefault();
    },

    destroy: function () {
        return this;
    },

    addOne: function (f) {
        if (f.file.path) {
            f.file.name = f.file.path.split('/').pop();
        }

        var file = new $$.Attachment({
                'file': f.file
            }),
            view = new $$.AttachmentView({
                model: file,
                widget: f.widget
            });
        /*
         * render the file before upload
         */
        this.listEl.show().append(view.render().el);
        /*
         * add the file to attachment list for the reply
         */
        this.attachments.add(file);
    },

    attachFiles: function (event) {
        /*
         * Handles file uploads one by one
         */
        var files = event.currentTarget.files,
            widget = this.fileInputEl;

        // clone the original widget
        this.fileInputEl = widget.clone(true).val('').appendTo(this.fileInputContainerEl);

        _.each(files, function (f) {
            this.addOne({
                file: f,
                widget: widget
            });
        }, this);

        // reset widget
        this.fileInputEl.val('');
    },

    removedOne: function (file) {
        /*
         * make sure the previously uploaded file is marked for removal
         */

        $('#attachments-delete-' + file.get('file').pk).attr("checked", "checked");
    }

});

/*
 * Attachment Model
 */
$$.Attachment = Backbone.Model.extend({

    initialize: function (options) {
        this.file = options.file ? options.file : null;

        return this;
    }

});

$$.AttachmentCollection = Backbone.Collection.extend({
    model: $$.Attachment
});


$$.AttachmentView = Backbone.View.extend({
    tagName: 'li',

    events: {
        'click a.preview': 'preview'
    },

    initialize: function (options) {
        _.bindAll(this, 'render', 'remove', 'preview');
        this.model.view = this;

        this.className = options.className ? options.className : 'attachment';
        this.widget = options.widget;
    },

    preview: function (event) {
        var file = this.model.get('file');
        log('previewAttachment', file);

        if (!file.thumb) {
            return this;
        }

        var previewView = new $$.ImagePreviewView({
            id: 'receipt-viewer',
            fileSrc: $$.settings.MEDIA_URL + file.path,
            thumbSrc: $$.settings.MEDIA_URL + file.thumb
        }).open();

        event.preventDefault();
    },

    render: function () {
        var path = this.model.file.path,
            id = this.model.view.id;

        var data = {
                filename: this.model.file.name,
                path: path ? path : '',
                id: id ? id : ''
            };
        $(this.el).html($('#attachmentTemplate').tmpl(data));

        /*
         * if we're uploading files, we need the input[file] widget
         * if not, we don't need it
         */
        if (this.widget) {
            this.widget.removeAttr('id').hide();
            $(this.el).append(this.widget);
        }

        $('.delete', this.el).bind('click', this.remove);

        return this;
    },

    remove: function () {
        $(this.el).remove();
        this.model.destroy();
    }
});

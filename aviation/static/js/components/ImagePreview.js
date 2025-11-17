$$.ImagePreviewView = Backbone.View.extend({
    tagName: 'div',
    className: 'receipt-viewer',

    events: {
        'click .download.button': 'close'
    },

    initialize: function (options) {
        _.bindAll(this, 'open', 'close', 'load', 'error');

        this.thumbSrc = options.thumbSrc ? options.thumbSrc : false;
        this.fileSrc = options.previewSrc ? options.previewSrc : false;
        this.previewSrc = options.previewSrc ? options.previewSrc : false;
      
        $(this.el).dialog({
            autoOpen: false,
            modal: true,
            resizable: false
        });

        this.thumb = new Image();

        $(this.thumb).bind('load', this.load);
        $(this.thumb).bind('error', this.error);
    },

    open: function () {
        log('ImagePreview:open');

        if (!this.thumbSrc) {
            return this;
        }

        this.thumb.src = this.thumbSrc;

        return this;
    },

    close: function () {
        var node = $(this.el);
        setTimeout(function () { node.dialog('close') }, 500);
    },

    load: function () {
        log('ImagePreview:load');
        var maxWidth = this.thumb.width > ($(window).width() - 200) ? ($(window).width() - 200) : this.thumb.width,
            maxHeight = this.thumb.height > ($(window).height() - 200) ? ($(window).height() - 200) : this.thumb.height,
            html = $('#imagePreviewTemplate').tmpl({
                thumbSrc: this.thumbSrc,
                fileSrc: this.fileSrc,
                previewSrc: this.previewSrc
            });

        $(this.el).append(html).dialog({
                width: 'auto'
            }).find('.content').css({
                width: maxWidth,
                height: maxHeight
            }).zoom({url: this.previewSrc});

        $(this.el).dialog('open');
    },

    error: function () {
        // we don't want infinite loops if both urls give an error
        $(this.thumb).unbind('error', this.error);

        // change the thumbSrc with the original fileSrc
        this.thumbSrc = this.fileSrc;
        this.open();
    }


});

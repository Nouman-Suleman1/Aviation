$$.TrackedObjectAppView = Backbone.View.extend({
    /*
     * Tracked Object Detail page
     */

    el: $('#awarnys'),

    initialize: function (options) {
        /*
         * Base Class of Object Detail Views.
         */
        _.bindAll(this, 'previewReceipt');

        $(document).on('click', '.receipt.preview a', this.previewReceipt);

        //new $$.CommentListView();
    },

    previewReceipt: function (e) {
        log('previewReceipt');
        new $$.ImagePreviewView({
            id: 'receipt-viewer',
            thumbSrc: $(e.target).data('attachment-thumb'),
            previewSrc: $(e.target).data('attachment-preview'),
            fileSrc: e.target.href
        }).open();

        e.preventDefault();
    }

});

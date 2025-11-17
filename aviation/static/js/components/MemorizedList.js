$$.MemorizedListViw = $$.AssociationModalView.extend({
    /*
    handles memorized expense list modal
     */

    associationsOpen: function (event) {
        var url = event ? event.currentTarget.href : $$.associationsModalUrl;

        $('#memorized-list').addClass('loading');
        $.get(url, this.dialogOpen);

        return false;
    },
});
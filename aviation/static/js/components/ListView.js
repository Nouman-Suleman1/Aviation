$$.ListView = Backbone.View.extend({
	el: $('.list-app'),
    memorizedId: '',

	events: {
		'click .use-memorized':            'openMemorizedList',
	},

	initialize: function(){
		$('.list-app').on('click', '.list-item', this.goToPanel);

		_.bindAll(this, 'openRenameMemorized', 'openMemorizedList', 'dialogOpen', 'dialogResize');

		const view = this;

		//## INIT MODALS
        // set up rename memorized modal
		$('#rename-memorized-modal').dialog({
            autoOpen: false,
            width: 600,
            modal: true,
        });

        $('#cancel-rename-button').click( function() {
            $('#rename-memorized-modal').dialog('close');
        });

        $('#rename-button').click( function() {
            var memorizedName = $('#memorized_rename_input').val();
            var memorizedId = parseInt($('#rename-button').attr('data-id'));
            if (memorizedName !== '') {
                view.renameMemorized(memorizedId, memorizedName);
            } else {
                $('.memorized-rename-error').html('Please enter a valid memorized expense name.')
            }
        });

        // set up delete memorized modal
        $('#memorized-delete-modal').dialog({
            autoOpen: false,
            width: 600,
            modal: true,
        });

        $('#cancel-delete-button').click( function() {
            $('#memorized-delete-modal').dialog('close');
        });

        $('#delete-button').click( function() {
            var memorizedId = parseInt($('#delete-button').attr('data-id'));
            view.deleteMemorized(memorizedId)
        })
	},

    openRenameMemorized: function(memorizedId, memorizedName) {
	    $('.memorized-rename-error').html('');
	    $('#rename-button').attr('data-id' , memorizedId);
	    $('#memorized_rename_input').val(memorizedName);
        $('#rename-memorized-modal').dialog('open');
    },

    renameMemorized: function(memorizedId, memorizedName) {
        axios.defaults.xsrfCookieName = 'csrftoken';
        axios.defaults.xsrfHeaderName = 'X-CSRFToken';

        axios.post($$.renameMemorizedUrl, {
            headers: {'Content-Type': 'application/json'},
            responseType: 'json',
            data: {
                client_slug: $$.settings.client,
                memorized_id: memorizedId,
                memorized_name: memorizedName
            },
            xsrfCookieName: 'csrftoken',
            xsrfHeaderName: 'X-CSRFToken'
        }).then((response) => {
            if(response.data.name_exists) {
                $('.memorized-rename-error').html('This name already exists, please try again.')
            } else {
                $('#rename-memorized-modal').dialog('close');
                this.openMemorizedList();
            }
        }).catch((err) => {
            console.error(err);
        })
    },

    openDeleteMemorized: function(memorizedId, memorizedName) {
	    $('#delete-button').attr('data-id' , memorizedId);
	    $('#memorized-to-delete').html(memorizedName);
	    $('#memorized-delete-modal').dialog('open');
    },

    deleteMemorized: function(memorizedId) {
        axios.defaults.xsrfCookieName = 'csrftoken';
        axios.defaults.xsrfHeaderName = 'X-CSRFToken';

        axios.post($$.deleteMemorizedUrl, {
            headers: {'Content-Type': 'application/json'},
            responseType: 'json',
            data: {
                client_slug: $$.settings.client,
                memorized_id: memorizedId
            },
            xsrfCookieName: 'csrftoken',
            xsrfHeaderName: 'X-CSRFToken'
        }).then((response) => {
            $('#memorized-delete-modal').dialog('close');
            if(response.data.expenses_remaining) {
                this.openMemorizedList();
            }
             else {
                $('#memorized-list').dialog('close');
                $('.use-memorized').addClass('disabled');
            }

        }).catch((err) => {
            console.error(err);
        })
    },

	openMemorizedList: function(event) {
		var url = event ? event.currentTarget.href : $$.memorizedModalUrl;

        $('#memorized-list').addClass('loading');
        $.get(url, this.dialogOpen);

        return false;
	},

	dialogOpen: function (html) {
        log('dialogOpen');
        if (this.modal) {
            this.modal.remove();
        }
        this.modal = $(html).dialog({
            autoResize: true,
            autoOpen: true,
            dialogClass: 'memorized-modal',
            modal: true,
            resizable: false,

            close: function () {
                $(window).unbind('dialog:resize');
            },
			maxHeight: 500,
            width: 900
        });

        $('.rename-memorized').click((event) => {
            var target = $(event.target);
            var memorizedId = target[0].attributes['data-id'].value;
            var memorizedName = $(target[0].parentElement).siblings('td.memorized-name').html();
            this.openRenameMemorized(memorizedId, memorizedName);
        });

        $('.delete-memorized').click((event) => {
            var target = $(event.target);
            var memorizedId = target[0].attributes['data-id'].value;
            var memorizedName = $(target[0].parentElement).siblings('td.memorized-name').html();
            this.openDeleteMemorized(memorizedId, memorizedName);
        });

        $('#memorized-list').removeClass('loading');

        return this;
    },

	dialogResize: function (options) {
        log('ListView:dialogResize');
        this.modal.dialog('close').dialog('option', options).dialog('open');
    },

	//##goToPanel
    //helper function to make an entire item area clickable without having to surround with crappy A tags
    goToPanel: function(e){
    	var url = $(e.target).hasClass('list-item') ? $(e.target).find('a').attr('href') : $(e.target).parents('.list-item').attr('data-url');

    	window.location.href = url;
   	}
});
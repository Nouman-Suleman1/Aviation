//NOTES:

// The behavior of comments between dashboard and detail contexts varies greatly; 
// dashboard, a reply to a comment causes it to fade, same with completing a to-do;
// this leads me to believe that the dashboard should have items called "Notifications", not Comments.
// Notifications could inherit from Comment and could override the render() method or some piece of it
// to provide the correct functionality while still retaining the benefits of the all the other shared 
// behaviors. (are there any?)

// shared behaviors (comments, notifications):

// - tooltips 
// - ability to reply 
//     - the action triggered differs (comments: reply is inserted; dashboard: item fades)
// - ability to clear/complete 
//     - the action triggered differs (comments: completed badge shows; dashboard: item fades)

//#CommentModalView
//object that controls modal behavior for adding comments and replies.
$$.CommentModalView = Backbone.View.extend({

    el: $('body'),
    $modalEl: this.$('#modal-container'),
    $todoEl: null,
    $mentionsEl: null,
    parentId: '',
    prefillMention: '',

    initialize: function (options) {
        _.bindAll(this, 'commentSubmitSuccess', 'onDataRequest',
            'updateCommentSource', 'render', 'mentionsInputChange');

        this.$modalEl.load(options.url, this.render);

        this.parentId = options.parentId ? options.parentId : '';

        if (options.parentId) {
            this.prefillMention = _.find($$.userProfiles, function (profile) {
                return profile.id == $('.comment[data-id='+this.parentId+']').data('user');
            }, this);
        }
    },

    //moves cursor to the end of the textarea content after a mention has been inserted.
    moveCursorToEnd: function(el) {
        if (typeof el.selectionStart == 'number') {
            el.selectionStart = el.selectionEnd = el.value.length;
        } else if (typeof el.createTextRange != 'undefined') {
            el.focus();
            var range = el.createTextRange();
            range.collapse(false);
            range.select();
        }
    },

    render: function (responseText, textStatus, XMLHttpRequest) {
        log('CommentModalView:render');

        //set context
        var context = 'dashboard' in $$ ? 'dashboard' : 'details';

        this.$todoEl = this.$('#comments-todo-field');
        this.$mentionsEl = this.$('#discussion-comment');

        if (this.parentId){
            log('parentId' + this.parentId);
            this.$modalEl.find("[name='parent_id']").val(this.parentId);
        }

        // bind default events, load the modal
        //TODO: This should be changed to utilize events to avoid direct dependency.
        $$.ajaxModalCallback(responseText, textStatus, XMLHttpRequest);

        // events
        this.$('#comments-new-dialog').ajaxForm({
            success: this.commentSubmitSuccess,
            dataType: 'html'
        });

        // mentions input plugin init
        this.$mentionsEl.mentionsInput({
            defaultTriggerChar: '@',
            onDataRequest: this.onDataRequest,
            prefillMention: this.prefillMention,
            templates: {
                mentionItemSyntax: _.template('@{id:<%= id %>}')
            }
        });

        this.$modalEl.find('.comment-context').val(context);

        // update the real textarea with the real comment
        $(document).on('mentionsInput:change', this.mentionsInputChange);

        this.$modalEl.on('change', '#discussion-comment', this.updateCommentSource);

        // how changes in the todo affect date due and vice-versa
        this.$modalEl.on('change', '#todo-checkbox', function (event) {
            var $todo = $(event.target),
                $dateDue = $('#id_date_due');

            if ($todo.is(':checked') && !$dateDue.val()) {
                $dateDue.focus();
            } else if (!$todo.is(':checked')) {
                $dateDue.val('');
            }
        }).on('change', '#id_date_due', function (event) {
            var $dateDue = $(event.target),
                $todo = $('#todo-checkbox');

            if ($dateDue.val()) {
                $todo.prop('checked', true);
            } else {
                $todo.prop('checked', false);
            }
        });

        // focus textarea
        this.$mentionsEl.focus();

        this.moveCursorToEnd(this.$('#discussion-comment')[0]);
    },

    //used with the mentions widget.
    onDataRequest: function (mode, query, callback) {
        var data = _.filter($$.userProfiles, function (item) {
            return item.name.toLowerCase().indexOf(query.toLowerCase()) > -1
        });
        callback.call(this, data);
    },

    //the actual textarea is not what is sent to the user. 
    //this copies the changes from the widget to the actual form field.
    updateCommentSource: function () {
        // updates the real comment field that gets sent to the user
        var value = this.$mentionsEl.data('messageText');

        this.$('#id_comment').val(value);
    },

    //callback for completion of POST of the comment field(s), whether add or reply.
    commentSubmitSuccess: function (data) {
        var data = JSON.parse(data),
            parentId = 'dashboard' in $$ ? data.details.parent_id : data.details.ancestor_id;

        if (data.success) {
            //different ops for dashboard vs. details
            //dashboard fades, details displays new comment
            if ('dashboard' in $$){
                data.details.id = parentId;
                $$.events.trigger('comment:removed', data);
            } else {
                //set this so we know to render since we don't typically render incoming items due to initial server side page creation.
                data.details.render = true;
                $$.events.trigger('comment:add', data);
            }

            // clean up comment modal errors
            this.$mentionsEl.val('').removeClass('error');

            // close modal
            $('#modal-container').dialog('close');
        } else {
            // highlight error in comment textarea
            this.$mentionsEl.addClass('error');
            $('#modal-container').dialog('close');
        }
    },

    //event handler for when the mentions input changes - kicks off mention behavior.
    mentionsInputChange: function () {
        var that = this;
        // handles changes in the number of mentions

        this.$mentionsEl.mentionsInput('getMentions', function (mentions) {
            if (mentions.length > 0) {
                that.$todoEl.show();
            }
        });
        this.updateCommentSource();
    },

    destroy: function () {
        this.$modalEl.unbind('change');
        $(document).unbind('mentionsInput:change');
    }
});


//##CommentModel 
//data model for comments and their related info.
$$.CommentModel = Backbone.Model.extend({
    defaults: {
        id: 0,
        ancestor_id: 0,
        comment_snippet: '',
        is_reply: false,
        render: false,

        //BELOW TO BE ADDED WHEN BACK END IS ABLE TO MAKE CHANGES TO MEET THE STRUCTURE
        // is_system_comment: false,
        // is_actionable: true,
        // is_completed: false,
        // is_todo: false,

        // vcard_thumb_url: '',
        // created_by: '',

        // actions: {
        //     complete_url: '',
        //     reply_url: ''
        // },

        // content: {
        //     date_due: '',
        //     date_submitted: '',
        //     mentions: [],
        //     comment_text: ''
        // }
    }
});

//##Comments
//backbone collection that holds the commentModels for the page. allows sorting/etc behaviors.
$$.Comments = Backbone.Collection.extend({
    model: $$.CommentModel,

    initialize: function(){
        var collection = this;

        //subscribe to events on the global event register, for easy decoupling.
        $$.events.on('comment:add', function(data){ 
            collection.add(data.details); 
        });

        $$.events.on('comment:removed', function(model){ 
            //make it easier to just pass data instead of doing model lookup in modal view controller
            if ('attributes' in model){
                //this is a backbone model, so it's safe to pass to remove method.
                collection.remove(model); 
            } else {
                //not a backbone model, let's look up the model and pass it to the remove method.
                //array syntax is fine since these should be unique.
                collection.remove(collection.where({ id: model.details.id })[0]);
            }
        });
    }
});

//##CommentView
//View object to represent a commentModel and its visual behaviors.
$$.CommentView = Backbone.View.extend({
    // ideally... templates:{
    //     main: '#template-comment'
    // },

    events: {
        'click .js-clear-comment':  'clear',
        'click .js-add-reply':      'reply'
    },

    replies: [], //todo: store references to reply views here (if useful)

    render: function(){
        //if (check for existence of element first)
        //ideally... $(_.template(this.templates.main)).appendTo($$.page.comments.listView.$el);

        return this.$el = $(this.model.get('comment_snippet'));
    },

    clear: function(e){
        var url,
            view = this;

        e.preventDefault();

        //event target varies
        if (!!!e.target.href){
            url = $(e.target).parent().attr('href');
        } else {
            url = e.target.href;
        }

        $.post(url, { context: 'details' }, function(data){ 
            view.recipientFade(data);
            $$.events.trigger('comment:removed', data);
        });
    },

    reply: function(e){
        e.preventDefault();

        $$.page.comments.view.openCommentModal(e);
    },

    remove: function(){
        // this.$el.find('.action-icon').twipsy('hide');

        this.undelegateEvents();
        Backbone.View.prototype.remove.call(this);
    },

    //detail
    //changes action icon to 'completed on' language for detail pages
    recipientFade: function (data) {
        var $node = $('article[data-id="' + data.details.id + '"]'),
            $replaceNode = $(data.details.comment_snippet);

        // $node.find('.action-icon').twipsy('hide');

        $node.replaceWith($replaceNode).hide();
        $replaceNode.fadeIn('slow');
        this.undelegateEvents();
        this.delegateEvents();
    }
});

//##NotificationView
//extends CommentView to provide subtly different behavior.
//dashboard 'comments' are really more notification than comment, so we've created a new object for that.
//however, due to recent upgrades, the functionality between notifications and comments are now in complete parity.
//howeverever, a UX revision is needed because some of this functionality makes no sense in a detail page context.
$$.NotificationView = $$.CommentView.extend({
    initialize: function(){
        //event bindings
    },

    render: function(){
        //fade etc rather than add 
    },

    clear: function(e){
        var url,
            view = this;

        e.preventDefault();

        //event target varies
        if (!!!e.target.href){
            url = $(e.target).parent().attr('href');
        } else {
            url = e.target.href;
        }

        $.post(url, { context: 'dashboard' }, function(data){
            var model = $$.page.comments.where({ id: data.details.id })[0];

            model.set({ completed_by: data.details.completed_by });

            $$.page.comments.remove(model);
            $$.events.trigger('comment:removed', data);
        });
    },

    //if it's a comment
    fadeComment: function(data){
        var view = this;

        this.$el.siblings('a[name="' + data.id + '"]').remove();

        $.when(
            this.$el.fadeOut(498),
            this.$el.animate({ height:1 }, { queue: false, duration: 500 })
        ).then(function(){
            view.$el.remove();
            $$.events.trigger('comments:updated');
        });
    },

    //if it's a to-do
    removeToDo: function(data){
        var $commentsList = this.$el.parents('.comments'),
            view = this;

        this.$el.find('.todo').html('Completed by ' + data.completed_by);
        this.$el.siblings('a[name="' + data.id + '"]').remove();

        return $.when(
            this.$el.fadeOut(498), 
            this.$el.animate({ height:1 }, { queue: false, duration: 500 })
        )
        .then(function(){
            view.$el.remove(); 
            $$.events.trigger('comments:updated');
        });
    }
});

//##CommentListView
//essentially a view for a Comments collection. Manages child views and other meta-operations.
$$.CommentsListView = Backbone.View.extend({
    
    //holds child comment views
    comments: [],

    initialize: function(){
        var view = this;

        //##event bindings

        //these bind the list view to the list collection
        //upon adding, a new comment will be rendered.
        $$.page.comments.on('add', function(model, collection){ view.createCommentView(model, collection); });
        //upon removal, a comment will be deleted appropriately
        //this only needs to happen on the dashboard page, details page does not visually remove comments/notifications.
        if ('dashboard' in $$){
            $$.page.comments.on('remove', function(model, collection){ 
                view.commentRemove({ details: model.toJSON(), model: model });
            });
        }

        $$.events.on('reply:add', this.openCommentModal);

        this.$el.find('.js-add-comment-button').on('click', this.openCommentModal);

        //if no JSON data provided, bind each comment view to it's appropriate markup
        //this will go away once bootstrap is provided
        if ($$.page.comments.length > 0){
            //$$.Comments.each(function(idx, itm){ itm.render(); });
        } else {
            //create models for each comment by combing markup
            $('.js-comment').each(function(idx, itm){
                $$.page.comments.add({
                    id: parseInt($(itm).attr('data-id')),
                    comment_snippet: '<article class="js-comment comment" data-id="" data-user="">' + $(itm).html() + '</article>',
                    is_reply: $(itm).hasClass('js-reply')
                });
            });
        }

        this.render();
    },

    render: function(data){
        if ($('.pane .instance').length == 0){
            $('.js-no-comments').show();
        }

        // $('.js-twipsy').twipsy({
        //     placement: 'right',
        //     delayOut: 200
        // });
    },

    //if it's the last one, if the instance is deletable, and it's not a to do
    deleteCommentParents: function($instance, $commentParent){
        console.log('CommentsListView :: deleteCommentAndParent'); //REMOVE
        $.when(
            $commentParent.fadeOut(498), 
            $commentParent.animate({ height:1 }, { queue: false, duration: 500 }),
            $instance.fadeOut(498),
            $instance.animate({ height:1 }, { queue: false, duration: 500 })
        )
        .then(function(){
            $commentParent.remove();
            $instance.remove();
            $$.events.trigger('comments:updated');
        });
    },

    //clears comment from dashboard upon click to remove/complete, or responding to a mention (we kill the convo on the dashboard once user replies)
    commentRemove: function(data){
        console.log('CommentsListView :: commentRemove'); //REMOVE
        var parentId = 'parent_id' in data.details ? data.details.parent_id : data.details.id,

            isLast = $('.comment[data-id='+parentId+']').parents('.comments').find('article.comment').length < 2 ? true : false,
            isNotToDo = $('.comment[data-id='+parentId+']').find('.todo').length == 0 ? true : false,

            $instance = $('.comment[data-id='+parentId+']').parents('.comments').prev(),
            $comment = $('.comment[data-id='+parentId+']'),
            $section = $instance.parents('.pane'),
            $invoicee = $instance.prev(),
            $commentsList = this.$el.parents('.comments'),
            $commentParent = $comment.parents('.comments');
            commentListView = this;

            data.remove = false;

        // $comment.find('.action-icon').twipsy('hide');
        this.noCommentsCheck();

        //back end will label an item with js-nodelete if it is supposed to remain on the dash even without comments, like bills

        //if it's the last one, if the instance is deletable, and it's not a to do
        if (isLast && !$instance.hasClass('js-nodelete') && isNotToDo){
            this.deleteCommentParents($instance, $commentParent);
            data.remove = true;
        //if it's a comment
        } else if (isNotToDo){
            data.model.view.fadeComment(data.details);
            data.remove = true;
        //if it's a to-do
        } else {
            //if it was completed
            if ('completed_by' in data.details){
                data.model.view.removeToDo({ id: data.details.id, completed_by: data.details.completed_by });

                if (isLast && !$instance.hasClass('js-nodelete')){
                    commentListView.deleteCommentParents($instance, $commentParent);
                } else {
                    $commentsList.remove();
                    $$.events.trigger('comments:updated');
                }

                data.remove = true;
            }
        }

        if ($section.hasClass('js-invoices')){
            if (isLast){
                $invoicee.fadeOut(500).delay(500).remove();
            }
        }

        //need to do this in timeout, to avoid counting elements before they are removed.
        //an iterable collection/model would prevent this complication.
        if (data.remove){
            setTimeout(function(){
                data.model.view.remove();
            }, 1000);
        }
    },

    //check to see if it's the last in the section
    noCommentsCheck: function($section){
        if (this.collection.length == 0 && $('.js-nodelete').length == 0){
            $.when(
                $('table').fadeOut(600)
            ).then(function(){  
                $('table thead').hide(); 
                $('.instance').hide(); 
                $('.comments').hide(); 
                $('.js-no-comments').show(); 
                $('table').fadeIn(50); 
            });
        }
    },

    openCommentModal: function(e){
        var $node = $(e.target).hasClass('pictogram') ? $(e.target).parent() : $(e.target),
            url = $node.attr('href'),
            parentId = $node.data('comment-id');

        e.preventDefault();

        if (this.commentModal) {
            this.commentModal.destroy();
            this.commentModal = undefined;
        }

        this.commentModal = new $$.CommentModalView({
            url: url,
            parentId: parentId
        });
    },

    createCommentView: function(commentModel){
        var $parentEl,
            parentId = 'dashboard' in $$ ? commentModel.get('parent_id') : commentModel.get('ancestor_id');

        //different views for different pages

        if ($$.page.type == 'dashboard'){
            commentModel.view = new $$.NotificationView({
                model: commentModel,
                id: commentModel.get('id'),
                el: '.js-comment[data-id="' + commentModel.get('id') + '"]'
            });
        } else {
            commentModel.view = new $$.CommentView({
                model: commentModel,
                id: commentModel.get('id'),
                el: '.js-comment[data-id="' + commentModel.get('id') + '"]'
            });
        }

        //eventually this would involve calling 'render' to inject the template, once we move to the JSON bootstrap.
        if (commentModel.get('render')){
            $parentEl = $('.comment[data-id='+parentId+']');
            if ($parentEl.length) {
                //terrible, i know, refactor will ease this silly .next() pain
                while ($parentEl.next().next().hasClass('comment-reply')) {
                    $parentEl = $parentEl.next().next();
                }
                $parentEl.after(commentModel.view.render());
                if (commentModel.get('is_reply') && $$.page.type == 'detail' && $parentEl.find('.todo').length == 0){
                    $parentEl.find('.js-clear-comment').remove();
                }
            } else {
                // insert as a comment
                // at the top of the comment list
                $('.comments-list').prepend(commentModel.view.render());
            }

            // $('.js-twipsy').twipsy({
            //     placement: 'right',
            //     delayOut: 200
            // });

            // remove no comments (if exists)
            $('.comments-list > .no-comments').remove();
            //update count
            $('.js-discussion-count').html($('.comment').length);

            commentModel.view.delegateEvents();
        }
    }
});

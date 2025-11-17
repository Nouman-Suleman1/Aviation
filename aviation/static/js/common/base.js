// usage: log('inside coolFunc',this,arguments);
// http://paulirish.com/2009/log-a-lightweight-wrapper-for-consolelog/
window.log = function () {
    log.history = log.history || [];   // store logs to an array for reference
    log.history.push(arguments);
    if (this.console) {
        // console.log(Array.prototype.slice.call(arguments));
    }
};

window.$$ = window.$$ ? $$ : {};

/*
 * Automatically add the csrf token to AJAX request
 */
$(document).ajaxSend(function(event, xhr, settings) {
    function getCookie(name) {
        var cookieValue = null;
        if (document.cookie && document.cookie != '') {
            var cookies = document.cookie.split(';');
            for (var i = 0; i < cookies.length; i++) {
                var cookie = jQuery.trim(cookies[i]);
                // Does this cookie string begin with the name we want?
                if (cookie.substring(0, name.length + 1) == (name + '=')) {
                    cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                    break;
                }
            }
        }
        return cookieValue;
    }
    function sameOrigin(url) {
        // url could be relative or scheme relative or absolute
        var host = document.location.host; // host + port
        var protocol = document.location.protocol;
        var sr_origin = '//' + host;
        var origin = protocol + sr_origin;
        // Allow absolute or scheme relative URLs to same origin
        return (url == origin || url.slice(0, origin.length + 1) == origin + '/') ||
            (url == sr_origin || url.slice(0, sr_origin.length + 1) == sr_origin + '/') ||
            // or any other URL that isn't scheme relative or absolute i.e relative.
            !(/^(\/\/|http:|https:).*/.test(url));
    }
    function safeMethod(method) {
        return (/^(GET|HEAD|OPTIONS|TRACE)$/.test(method));
    }

    if (!safeMethod(settings.type) && sameOrigin(settings.url)) {
        xhr.setRequestHeader('X-CSRFToken', getCookie('csrftoken'));
    }
});

//*******
//# GLOBAL APP OBJECT SETUP
//*******

$$.settings.getDateInputFormat = function () {
    var inputFormat = this.dateInputFormat;
    inputFormat = inputFormat.replace('%Y', 'yy');
    inputFormat = inputFormat.replace('%m', 'mm');
    inputFormat = inputFormat.replace('%d', 'dd');

    return inputFormat;
};

_.extend($$, {
    events: _.clone(Backbone.Events),


    //##MODULE LOADING CODE

    //let's organize this a bit; it will be iterative
    views: {},
    collections: {},
    models: {},
    apps: {},

    //##registerModule
    //register a module, leaves a handle for pre-execution as we roll into more organized modular development.
    registerModule: function(module, type){
      var type = (typeof type !== 'undefined') ? type : module.type;

      if ('initialize' in module){
        module.initialize();
      }
      
      switch (type) {
        case 'view':
          this.views[module.name] = module;
          break;
          //init?
        case 'collection':
          this.collections[module.name] = module;
          break;
          //init?
        case 'model':
          this.models[module.name] = module;
          break;
          //init?
        case 'app':
          this.apps[module.name] = module;

          if (type == 'app' && module.name == 'errors'){
            this.events.on('error', function(args){
              if (typeof(args) == 'object' && 'type' in args){
                $$.apps.errors.issueError(args);
              }
            });
          }

          break;
          //init?
        default:
          $$.events.trigger('error', { type: 'js', message: 'Module ' + module.name + 'was passed without a type. See console for readout of object.' });
      }
    },


    initialize: function(){
      
    },

    zebrafyTable: function (elem) {
        $(elem + ' tbody tr:not(.hide):even').addClass('even');
    },

    messages: {
        add: function (message) {
            log(message);
        }
    },

    preg_quote: function( str ) {
        // http://kevin.vanzonneveld.net
        // +   original by: booeyOH
        // +   improved by: Ates Goral (http://magnetiq.com)
        // +   improved by: Kevin van Zonneveld (http://kevin.vanzonneveld.net)
        // +   bugfixed by: Onno Marsman
        // *     example 1: preg_quote("$40");
        // *     returns 1: '\$40'
        // *     example 2: preg_quote("*RRRING* Hello?");
        // *     returns 2: '\*RRRING\* Hello\?'
        // *     example 3: preg_quote("\\.+*?[^]$(){}=!<>|:");
        // *     returns 3: '\\\.\+\*\?\[\^\]\$\(\)\{\}\=\!\<\>\|\:'

        return (str+'').replace(/([\\\.\+\*\?\[\^\]\$\(\)\{\}\=\!\<\>\|\:])/g, "\\$1");
    },

    datepickerSettings: {
        changeMonth: true,
        changeYear: true,
        dateFormat: $$.settings.getDateInputFormat()
    },

    invoiceeChoicesToJson: function (invoicees) {
        /*
         * Converts Django optgroup choices into a
         * JSON format that can be parsed by JS templates
         */
        var invoiceeOptions = [{'name': 'Companies', 'items': []},
                          {'name': 'Users', 'items': []}];

        if (invoicees[1]) {
            invoiceeOptions[0].items = _.map(invoicees[1][1], function (value, key) {
                return {'id': value[0], 'name': value[1]};
            });
        }
        if (invoicees[2]) {
            invoiceeOptions[1].items = _.map(invoicees[2][1], function (value, key) {
                return {'id': value[0], 'name': value[1]};
            });
        }

        return invoiceeOptions;
    },

    ajaxModalCallback: function (responseText, textStatus, XMLHttpRequest) {
        log('$$.ajaxModalCallback');
        var modalWidth = $('#modal-container .content').width(),
            dialogOptions = {
                modal: true,
                autoOpen: true,
                resizable: false,
                minWidth: 400,
                minHeight: 100
            },
            formWidth = $("#modal-container form");
        if (textStatus === 'error') {
            var errorHtml = $('#modal-error-container').html();
            $('#modal-container').html(errorHtml);
        }
        formWidth = formWidth.length ? formWidth.css('width').replace('px', '') : '';
        if (formWidth) {
            dialogOptions.width = parseInt(formWidth);
        }
        $("#modal-container").dialog(dialogOptions);
        $(document).trigger('modalDialog:loaded');
        //
        // Tooltips
        //
        // $('#modal-container label[title]').each(function (key, value) {
        //     var node = $(this),
        //         align;
        //     align = node.data('twipsy-align') ? node.data('twipsy-align') : 'right';

        //     node.twipsy({
        //         placement: align,
        //         delayOut: 200
        //     });
        // });

        // modal date widget
        $('.date.field input').datepicker($$.datepickerSettings);
    }
});

window.$$.genericView = Backbone.View.extend({

  initialize: function(args){
    var events = {};

    if (!!args && 'templates' in args){
      if ('templates' in this){
        _.extend(this.templates, args.templates);
      } else {
        this.templates = args.templates || {};
      }
    }

    //precompiles UNDERSCORE templates ONLY
    //mustachios, yer on yer own
    if ('templates' in this){
      this.precompileTemplates();
    }
  },

  //##renderOps
  //operations performed by all renders. does not replace render; must be passed a new rendered element.
  renderOps: function(newEl){
    var events = {};

    this.setElement(newEl);

    if ('customRender' in this){
      this.customRender();
    }

    if ('customEvents' in this){
      _.extend(events, this.events);
      _.extend(events, this.customEvents);
      this.delegateEvents(events);
      this.events = events;
      delete this.customEvents;
    }
  },

  //##precompileTemplates
  //precompile underscore templates for faster rendering.
  precompileTemplates: function(){
    for (var templateName in this.templates){
      //check to see if they have already been compiled, i dont understand why this is an issue
      if (typeof this.templates[templateName] != 'function'){
        if ($(this.templates[templateName]).length > 0){
          this.templates[templateName] = _.template($(this.templates[templateName]).html());
        } else {
          console.log('WARNING: Template \'' + templateName + '\' with selector \'' + this.templates[templateName] + '\' not found!');
        }
      }
    }
  },

  close: function(){
    this.beforeClose();
    this.remove();
    this.unbind();
    this.trigger('close');
  },

  //this must be defined, override for functionality
  beforeClose: function(){

  },

  //used with jquery UI autocomplete to highlight search terms in autocomplete drop downs.
  highlightTerm: function(e,ui) {
    var acData = $(this).data('ui-autocomplete'),
        searchTermNoHash = acData.term.match('#') !== null ? acData.term.substring(1) : acData.term,
        searchTermRegExp = new RegExp( "(" + $$.preg_quote( searchTermNoHash ) + ")" , 'gi' ),
        searchTermTemplate = "<span class='ui-autocomplete-term'>$1</span>";

    acData
      .menu
      .element
      .find('a')
      .each(function() {
          var me = $(this);
          me.html( me.text().replace(searchTermRegExp, searchTermTemplate));
      }); 
  },

  //##getData
  //a universal form combing function that harvests data from inputs, selects, and textareas within either the contextual view element
  //via a passed in scope parameter (jquery object) to narrow the field.
  getData: function(scope){
    var formData = {},
        $fields = (arguments.length > 0) ? scope.find('input, select, textarea') : this.$('input, select, textarea');

    $.each($fields,function(idx,itm){
      formData[$(itm).attr('name')] = $(itm).val();

      //catch numbers and parseInt
      if ($(itm).attr('type') == 'number'){
        formData[$(itm).attr('name')] = parseInt(formData[$(itm).attr('name')]);
      }

      if ($(itm).is('textarea')){
        formData[$(itm).attr('name')] = $(itm).val();
      }
      if ($(itm).is('input[type="checkbox"]')){
        formData[$(itm).attr('name')] = $(itm)[0].checked;
      }

      //catch nulls
      if (formData[$(itm).attr('name')] == null) { formData[$(itm).attr('name')] = ""; }
    });

    return formData;
  }
});

$(document).ready(function(){
  $$.initialize();
});

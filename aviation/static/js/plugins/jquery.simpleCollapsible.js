/**
 * --------------------------------------------------------------------
 * jQuery collapsible plugin
 * Author: Scott Jehl, scott@filamentgroup.com
 * Extended by: Andrew Maier, andrew@ngenworks.com; Marco Louro, marco@lincolnloop.com
 * Copyright (c) 2009 Filament Group 
 * licensed under MIT (filamentgroup.com/examples/mit-license.txt)
 * --------------------------------------------------------------------
 */
$.fn.simpleCollapsible = function(options){
    var defaults = {
            triggerSelector: 'header',
            containerSelector: '.collapsible-container',
            expandText: '[Expand]',
            collapseText: '[Collapse]',
            expandedClass: "expanded",
            collapsedClass: "collapsed",
            storeState: true
        },
        settings = $.extend({collapsibleKey: window.location.pathname + "simpleCollapsed"}, defaults, options),
        collapsedState,
        elems = this,
        saveState = function () {
            log('simpleCollapsible:saveState');
            // save collapsed state for all tabs
            collapsedState = {};
            elems.each(function (index, elem) {
                var el = $(elem);
                collapsedState[el.data('type')] = el.find(settings.containerSelector).is(':visible');
            });
            localStorage[settings.collapsibleKey] = JSON.stringify(collapsedState);
            return this;
        },
        initialize = function () {
                var $collapsibleEl = $(this),
                $collapsibleTrigger = $collapsibleEl.find(settings.triggerSelector),
                $collapsibleTarget = $collapsibleEl.find(settings.containerSelector),
                hasTarget;
            //modify markup & attributes
            $collapsibleTarget.addClass('collapsible-target');

            //events
            $collapsibleTrigger.bind('collapse', function(){
                log('simpleCollapsible:collapse');
                $(this).addClass(settings.collapsedClass);

                $collapsibleTrigger.find('.collapsible-trigger').text(settings.expandText);

                $collapsibleTarget.addClass(settings.collapsedClass)
                    .attr('aria-hidden', true).hide();
            }).bind('expand', function(){
                log('simpleCollapsible:expand');
                $(this).removeClass(settings.collapsedClass);

                $collapsibleTrigger.find('.collapsible-trigger').text(settings.collapseText);
                $collapsibleTarget.removeClass(settings.collapsedClass)
                    .attr('aria-hidden', false).show();
            }).click(function(evt){
                if($collapsibleTarget.is(':hidden')) {
                    $(this).trigger('expand');
                } else {
                    // we don't do collapse if data-collapsible = off
                    if ($(evt.target).data('collapsible') == 'off') {
                        return;
                    }
                    $(this).trigger('collapse');
                }
                saveState();
                evt.preventDefault();
            });

        };

    this.each(initialize);

    // initial state set up
    // TODO: This should probably be in the init of each object
    (function () {
        var collapsibleStates,
            elem;
        if (window.localStorage && window.JSON) {
            collapsibleStates = localStorage[settings.collapsibleKey];
            if (collapsibleStates) {
                collapsibleStates = JSON.parse(collapsibleStates);
                _.each(collapsibleStates, function (isExpanded, type) {
                    elem = elems.filter('[data-type="'+type+'"]');
                    if (elem && isExpanded) {
                        $(elem).find(settings.triggerSelector).trigger('expand');
                    }
                });
            }
        }
    })();


    return this;
};

/**
 * --------------------------------------------------------------------
 * jQuery collapsible plugin
 * Author: Scott Jehl, scott@filamentgroup.com
 * Extended by: Andrew Maier, andrew@ngenworks.com
 * Copyright (c) 2009 Filament Group 
 * licensed under MIT (filamentgroup.com/examples/mit-license.txt)
 * --------------------------------------------------------------------
 */
$.fn.collapsible = function(options){
  
	return $(this).each(function() {

        var defaults = {
            expandText: "Show",
            collapseText: "Hide"
        };
        var settings = $.extend({}, defaults, options),
            $collapsibleTrigger,
            $collapsibleTarget,
            hasTarget;
    
        // If this is an input or textarea element, then it's its own trigger
        $collapsibleTrigger = $(this).addClass('collapsible-trigger');
    
        if (!($(this).is('a') || $(this).is('input') || $(this).is('textarea'))) {
            $(this).html($('<a><span class="icon"></span><span class="label">' + settings.expandText + '</span><span class="link-icon">&#xf004;</span></a>'));
        }
        
        hasTarget = $collapsibleTrigger.attr('data-target');
        hasTarget = (typeof hasTarget !== 'undefined') && (hasTarget !== false);
    
        if (hasTarget) {
            $collapsibleTarget = $("#" + $collapsibleTrigger.attr('data-target'));		  
        } else {
            $collapsibleTarget = $(this).next();
        }
        
        //modify markup & attributes			
        $collapsibleTarget.addClass('collapsible-target');
        
        //events
        $collapsibleTrigger.bind('collapse', function(){
            $(this).addClass('collapsible-trigger-collapsed');
            
            if (!($(this).is('input') || $(this).is('textarea'))) {
                $(this).find('span.label').text(settings.expandText);
                $(this).find('span.link-icon').html('&#xf004;')
            }
            
            $collapsibleTarget.addClass('collapsible-target-collapsed')
                .attr('aria-hidden', true).hide();
                
            $.cookie($collapsibleTrigger.attr('id'), "collapsed");
        }).bind('expand', function(){
                $(this).removeClass('collapsible-trigger-collapsed');
                if (!($(this).is('input') || $(this).is('textarea'))) {
                    $(this).find('span.label').text(settings.collapseText);
                    $(this).find('span.link-icon').html('&#xf025;')
                }
                $collapsibleTarget.removeClass('collapsible-target-collapsed')
                  .attr('aria-hidden', false).show();
                  
                $.cookie($collapsibleTrigger.attr('id'), "expanded");
        }).click(function(){ 
            if (($(this).is('input[type=text]') || $(this).is('textarea')) && ($(this).val() != "")) { return false; }

            if( $(this).is('.collapsible-trigger-collapsed') ){
                $(this).trigger('expand'); 
            }	
            else {
                $(this).trigger('collapse'); 
            }
                
            if (!($(this).is('input') || $(this).is('textarea'))) {
                return false;
            }
		});
			
        
        /*
        if (!(($collapsibleTrigger.is(':checked')) || ($collapsibleTarget.val() != "")) || ($collapsibleTarget.is('textarea') && ($collapsibleTarget.text() != ""))) {
            $collapsibleTrigger.trigger('collapse');
        }*/
        /*
         * Check if the target should be initially expanded
         */
        if (jQuery.cookie) {
            if ($.cookie($collapsibleTrigger.attr('id')) === "expanded") {
                $collapsibleTrigger.trigger('expand');
            } else {
                $collapsibleTrigger.trigger('collapse');
            }
        }
        
        if ($collapsibleTrigger.is('input') || $collapsibleTrigger.is('textarea')) {
            $collapsibleTrigger.blur(function(){
                if ($collapsibleTrigger.val() == "") {
                    $(this).trigger('collapse'); 
                };
            });
            if ($collapsibleTrigger.is(':checked')) {
                $(this).trigger('expand'); 
            } else {
                $(this).trigger('collapse'); 
            }
        }			
	});	
};

/*
 * imgPreview jQuery plugin
 * Copyright (c) 2009 James Padolsey
 * j@qd9.co.uk | http://james.padolsey.com
 * Dual licensed under MIT and GPL.
 * Updated: 09/02/09
 * @author James Padolsey
 * @Modified by Marco Louro, marco@lincolnloop.com
 * @version 0.22
 */
(function($){
    
    $.expr[':'].linkingToImage = function(elem, index, match){
        // This will return true if the specified attribute contains a valid link to an image:
        return !! ($(elem).attr(match[3]) && $(elem).attr(match[3]).match(/\.(gif|jpe?g|png|bmp)$/i));
    };
    
    $.fn.imgPreview = function(userDefinedSettings){
        
        var options = $.extend({
            
                /* DEFAULTS */
                
                // CSS to be applied to image:
                imgCSS: {},
                // Distance between cursor and preview:
                distanceFromCursor: {top:10, left:10},
                // Boolean, whether or not to preload images:
                preloadImages: true,
                // Callback: run when link is hovered: container is shown:
                onShow: function(){},
                // Callback: container is hidden:
                onHide: function(){},
                // Callback: Run when image within container has loaded:
                onLoad: function(){},
                // ID to give to container (for CSS styling):
                containerID: 'imgPreviewContainer',
                // Class to be given to container while image is loading:
                containerLoadingClass: 'loading',
                // Prefix (if using thumbnails), e.g. 'thumb_'
                thumbPrefix: '',
                // Where to retrieve the image from:
                dataAttr: 'href'
                
            }, userDefinedSettings);
        
        var $container = $('<div style="position:absolute;display:none;"/>')
                            .attr('id', options.containerID).appendTo('body');
        
        // initialize
        function init(index, elem) {
            var $img,
                offsetTop = options.distanceFromCursor.top;
                
            $(elem).hover(function () {
                var self = $(this);
                $img = $(new Image());
                $img.bind('load', function () {
                    self.trigger('mousemove');
                });
                $img.attr('src', $(this).data(options.dataAttr));
            }, function () {
                if ($img) {
                    $img.remove();
                }
                $container.hide();
            }).mousemove(function (e) {
                log('$img:mousemove');
                $container.append($img).show();
                $container.css({
                    top: e.pageY + offsetTop + 'px',
                    right: window.innerWidth - e.pageX + 10 + 'px'
                });
            });
        }
        
        this.each(init);
        
        
    };
    
})(jQuery);
from django.template import Library
from django.utils.encoding import force_str as force_text
from django.utils.safestring import mark_safe

register = Library()

@register.filter
def unordered_obj_id_list(value, autoescape=None):
    """
    Recursively takes a self-nested list and returns an HTML unordered list --
    WITHOUT opening and closing <ul> tags. If an object in the list
    has a PK, the object title is surrounded by <a data-obj_id="<id>"> and </a>.

    The list is assumed to be in the proper format. For example, if ``var``
    contains: ``[obj1, [obj11, [obj111, obj112], obj12]]``,
    then ``{{ var|unordered_obj_id_list }}`` might return::

        <li><a data-obj_id="1">{{ obj1 }}</a>
        <ul>
                <li><a data-obj_id="2">{{ obj11 }}</a>
                <ul>
                        <li><a data-obj_id="3">{{ obj111 }}</a></li>
                        <li><a data-obj_id="4">{{ obj112 }}</a></li>
                </ul>
                </li>
                <li><a data-obj_id="5">{{ obj12 }}</a></li>
        </ul>
        </li>

    (Of course the "{{ obj12 }}" portion is replaced by the __unicode__()
    output for the specified object.)
    """
    if autoescape:
        from django.utils.html import conditional_escape
        escaper = conditional_escape
    else:
        escaper = lambda x: x

    def convert_old_style_list(list_):
        """
        Converts old style lists to the new easier to understand format.

        The old list format looked like:
            ['Item 1', [['Item 1.1', []], ['Item 1.2', []]]

        And it is converted to:
            ['Item 1', ['Item 1.1', 'Item 1.2]]
        """
        if not isinstance(list_, (tuple, list)) or len(list_) != 2:
            return list_, False
        first_item, second_item = list_
        if second_item == []:
            return [first_item], True
        try:
            iter(second_item)  # see if second item is iterable
        except TypeError:
            return list_, False

        old_style_list = True
        new_second_item = []
        for sublist in second_item:
            item, old_style_list = convert_old_style_list(sublist)
            if not old_style_list:
                break
            new_second_item.extend(item)
        if old_style_list:
            second_item = new_second_item
        return [first_item, second_item], old_style_list

    def _helper(list_, tabs=1):
        indent = '\t' * tabs
        output = []

        list_length = len(list_)
        i = 0
        while i < list_length:
            title = list_[i]
            sublist = ''
            sublist_item = None
            if isinstance(title, (list, tuple)):
                sublist_item = title
                title = ''
            elif i < list_length - 1:
                next_item = list_[i+1]
                if next_item and isinstance(next_item, (list, tuple)):
                    # The next item is a sub-list.
                    sublist_item = next_item
                    # We've processed the next item now too.
                    i += 1
            if sublist_item:
                sublist = _helper(sublist_item, tabs+1)
                sublist = '\n%s<ul>\n%s\n%s</ul>\n%s' % (indent, sublist,
                                                         indent, indent)

            try:
                pk = title.pk
            except AttributeError:
                li_contents = '<span class="tree-title">%s</span>%s' % (escaper(force_text(title)), sublist)
            else:
                li_contents = '<a data-obj_id="%d">%s</a>%s' % (pk, escaper(force_text(title)), sublist)

            output.append('%s<li>%s</li>' % (indent, li_contents))
            i += 1
        return '\n'.join(output)
    value, converted = convert_old_style_list(value)
    return mark_safe(_helper(value))
unordered_obj_id_list.is_safe = True
unordered_obj_id_list.needs_autoescape = True

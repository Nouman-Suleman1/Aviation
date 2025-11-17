from django import template


register = template.Library()


@register.filter
def check_perm(obj, profile_perm):
    """
    Checks whether a user has permissions to a specific object.

    It must be passed a profile permission::

        {% if obj|check_perm:profile.permissions.edit %}
            The user has the *edit* permission for this object.
        {% endif %}

    """
    if not hasattr(profile_perm, 'check_perm'):
        return False
    return profile_perm.check_perm(obj)


@register.filter
def check_perm_nogrant(obj, profile_perm):
    """
    Checks whether a user has permissions to a specific object without letting
    the object itself grant any additional permissions.

    The object can still revoke a permission.

    Similar to the ``check_perm`` filter, it must be passed a profile
    permission::

        {% if obj|check_perm_nogrant:profile.permissions.edit %}
            The user has client or group-wide edit permissions for this object.
        {% endif %}

    """
    if not hasattr(profile_perm, 'check_perm'):
        return False
    return profile_perm.check_perm(obj, no_grant=True)

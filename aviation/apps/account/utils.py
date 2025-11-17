import logging
import os

from django import http
from django.conf import settings
from django.contrib.auth.models import User
from django.contrib.sites.models import Site
from django.core.mail import send_mail
from django.urls import (get_script_prefix, resolve, Resolver404, set_script_prefix, reverse)
from django.db.models import ForeignKey
from django.db.models.base import Model
from django.template.loader import render_to_string

from aviation.apps.account import models

logger = logging.getLogger(__name__)


def redirect_to_non_client(request, url=None):
    prefix = getattr(request, 'non_client_prefix', None)
    if url is None:
        url = request.get_full_path()
        if prefix:
            # Remove the current client url prefix from the full url, then
            # prepend the original one.
            url = prefix + url[len(get_script_prefix()):]
    if not prefix:
        if '.' in request.get_host():
#             url = '//%s%s' % (Site.objects.get_current().domain, url)
            url = '//%s%s' % (os.environ.get('DOMAIN'), url)
#             url = 'https://165.22.230.194/identity/client/'
        else:
            if 'awarnys_client' in request.session:
                del request.session['awarnys_client']
    return http.HttpResponseRedirect(url)


def get_profile_permissions(profile, perm):
    """
    Return a boolean indicating if the profile has that direct permission.
    """
    # When asked if a profile has 'delete' permission this function checks
    # for the 'edit' permission instead. 'edit' permission implies 'delete'.
    # In the current iteration of awarnys 'delete' permission is not assigned.
    # A profile with 'edit' permission at any level automatically has
    # 'delete' permission at the same level.
    #
    # You may ask, "Why not just use 'edit' permission for delete operations?"
    # The reason lies in the ability of model methods to revoke permissions.
    # A model instance may need to revoke 'delete' permission but not 'edit'.
    # For example, an Account referenced by a Transaction cannot be deleted,
    # but it still may be edited. In this case Transaction.revoke_permissions()
    # revokes 'delete' permission but not 'edit' for the instance.
    if perm == 'delete':
        perm = 'edit'

    return perm in profile.client_permissions


def client_url(path_info):
    """
    Ensure that a url doesn't resolve, in which case, consider it a
    'client-safe' url.

    """
    try:
        resolve(path_info)
    except Resolver404:
        return True
    return False


def get_client_slug_from_request(request):
    """
    Return the current client slug from the request.

    The slug is not validated against the Client model, so there is no
    guarantee that the slug corresponds to a client.

    If no slug is found, ``None`` is returned.

    """
    if getattr(request, 'awarnys_client_slug', None):
        return request.awarnys_client_slug
    if hasattr(request, 'session') and 'awarnys_client' in request.session:
        return request.session.get('awarnys_client')


def get_client_id_from_request(request):
    """
    Return the current client id from the request.

    The id is not validated against the Client model, so there is no
    guarantee that the id corresponds to a client.

    If no id is found, ``None`` is returned.

    """
    if getattr(request, 'awarnys_client_id', None):
        return request.awarnys_client_id
    if hasattr(request, 'session') and 'awarnys_client_id' in request.session:
        return request.session.get('awarnys_client_id')


def username_from_email(email_address):
    """
    Return a numeric `username` by manipulating email address.
    """
    return str(hash(email_address) & 0xFFFFFFFF)


def get_profiles(user):
    """
    Retrieve the client profiles for a user (only active ones), caching the
    results on the instance to avoid future database lookups this request.

    The return value is a dictionary where each key is a client and each value
    is the corresponding profile for this user.

    """
    key = '_awarnys_clients'
    if not hasattr(user, key):
        if not isinstance(user, User):
            return {}
        clients = {}
        profiles = models.ClientProfile.objects.filter(user=user, active=True) \
            .select_related()
        for profile in profiles:
            clients[profile.client] = profile
            # Attach the existing user object to the profile to save on a
            # couple of queries.
            profile.user = user
        setattr(user, key, clients)

    return getattr(user, key)


def create_client_path(client_slug, path):
    """
    Creates a Client-based path for web app using client slug.
    """
    return '/{}{}'.format(client_slug, path)


def redirect_client_url(request, slug, url_name):
    from aviation.apps.account.middleware import PathBasedClientMiddleware

    if PathBasedClientMiddleware.installed:
        original_script_prefix = get_script_prefix()
        prefix = getattr(request, 'non_client_prefix', original_script_prefix)
        # Set the new script prefix to include the client slug, reverse
        # the url, then put the script prefix back like we found it.
        set_script_prefix(prefix + slug)
        # Must obtain the URL _after_ setting script prefix.
        client_url = reverse(url_name)
        request.non_client_prefix = original_script_prefix
    else:
        client_url = reverse(url_name)
        if '.' in request.get_host():
            client_url = '//%s.%s%s' % (slug,
                                        Site.objects.get_current().domain,
                                        client_url)
        else:
            request.session['awarnys_client'] = slug
    return client_url


def redirect_to_client(request, slug):
    url = redirect_client_url(request, slug, 'dashboard-dashboard')
    return http.HttpResponseRedirect(url)


def get_obj_client(obj, user=None):
    """
    Find a client from a Client-related object.

    The object must either:

    * provide a ``get_permission_client`` method that accepts a user argument
      (not guaranteed to be a django.contrib.auth User instance), or

    * be a model instance with a ForeignKey to Client.

    """
    if hasattr(obj, 'get_permission_client'):
        return obj.get_permission_client(user)
    if isinstance(obj, Model):
        for field in obj._meta.get_fields(include_hidden=True):
            if isinstance(field, ForeignKey) and field.remote_field.model._meta.object_name == "Client":
                return getattr(obj, field.name)


def has_permission(user, obj, perm, no_grant=False):
    """
    Check whether a user has permissions to a specific Client-related
    object.

    The object must be a Model or provide method ``get_permission_client``
    (which accepts a Profile instance).

    If the ``no_grant`` attribute is true, the specific object will not check
    to see if additional grant permissions should be granted (however it can
    still revoke permissions).

    """
    client = get_obj_client(obj, user)
    if not client:
        return False
    profile = get_profiles(user).get(client)
    if not profile:
        return False

    # If the object has the revoke_permissions method and the permission is
    # found in the returned list, fail now since this takes priority.
    if hasattr(obj, 'revoke_permissions') and \
            perm in obj.revoke_permissions(profile):
        return False

    has_perm = get_profile_permissions(profile, perm)

    # Check if the profile has the permission at the client-wide level.
    if has_perm:
        return True

    # We have finished testing for revocation of 'delete' perm.
    # Now change the perm to 'edit' for the grant_permissions check.
    # See note in get_profile_permissions() below for more details
    # on why this change is necessary.
    if perm == 'delete':
        perm = 'edit'

    # If the object has the grant_permissions method, check for the permission
    # in the returned list.
    # This test uses the specified perm, not a virtual permission.
    if not no_grant and hasattr(obj, 'grant_permissions'):
        if perm in obj.grant_permissions(profile):
            return True

    return False


def get_client_from_request(request):
    """
    Return the current client instance, or ``None``.

    """
    slug = get_client_slug_from_request(request)
    if slug:
        try:
            return models.Client.objects.get(slug=slug)
        except models.Client.DoesNotExist:
            pass
    else:
        id = get_client_id_from_request(request)
        if id:
            try:
                return models.Client.objects.get(pk=id)
            except models.Client.DoesNotExist:
                pass


def remove_client_slug(url, profile):
    """
    Returns a string without the profile's client slug
    if found in the beginning of string.
    """
    slug_str = '/' + profile.client.slug
    if url.find(slug_str) == 0:
        url = url.replace(slug_str, '', 1)
    return url


def create_billinginfo_record(obj, is_company=False):
    """
    A utility method to create a :class:`BillingInfo` record.

    Note: This was originally done with a signal, however the UI will
          include fields, so a signal is no longer a good way to handle
          that. Use this function to create a company or profile and
          have the associated BillingInfo record created.
    """
    if is_company:
        name = obj.name
    else:
        name = obj.public['name']

    from aviation.apps.enterprise import models as enterprise_models
    enterprise_models.BillingInfo.objects.create(
        billing_object=obj,
        client=obj.client,
        name=name,
        is_company=is_company
    )


def get_company_model():
    """
    Utility method that returns the Company model registered for this site
    """
    pathparts = settings.AWARNYS_COMPANY_MODEL.split('.')
    modelname = pathparts[-1]
    module = __import__('.'.join(pathparts[:-1]),
                        globals(),
                        locals(),
                        [modelname],
                        0)
    return getattr(module, modelname)


def get_company_model_applabel():
    """
    Utility method that returns the Company model's get_company_applabel
    """
    instance = get_company_model()()
    return "{}.{}".format(instance._meta.app_label, instance._meta.object_name)


def send_welcome_emails(profile, client, service_level):
    # email the user a thank you note.
    subject = render_to_string('client/emails/new-signup-subject.txt') \
        .strip()

    message_context = {
        'client': client,
        'profile': profile,
        'service_level': service_level,
    }
    message = render_to_string(
        'client/emails/new-signup-message.txt', message_context)

    send_mail(
        subject=subject, message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[profile.public['email']])

    if hasattr(settings, 'NEW_SIGNUP_NOTIFICATION_LIST'):
        if client.category_group.name.lower() == 'primary':
            vertical_name = 'Aviation'
        else:
            vertical_name = client.category_group.name

        message = """
Awarnys says: Congratulations, you have a new {5} client in the {2} vertical!

The new client name is "{3}" (URL slug = /{4}/).

The new client owner/administrator is {0} ({1}).
            """.format(profile.public['name'],
                       profile.public['email'],
                       vertical_name,
                       client.name,
                       client.slug,
                       service_level.name,
                       )

        send_mail(
            subject='New Awarnys Registration', message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=settings.NEW_SIGNUP_NOTIFICATION_LIST
        )


def clear_clients_list_cache(request):
    # clears the clients list cache located in account
    # middleware `_cached_clients_list`
    if hasattr(request, '_cached_clients_list'):
        delattr(request, '_cached_clients_list')

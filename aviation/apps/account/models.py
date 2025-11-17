import base64
import uuid

from hashlib import sha1  # pylint: disable=E0611

from django.conf import settings
from django.contrib.auth.models import User
from django.contrib.contenttypes.fields import GenericRelation
from django.core.exceptions import ObjectDoesNotExist
from django.db import models, transaction
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
from django.urls import reverse

from aviation.apps.account import managers
from aviation.apps.core.models import ProfileBase


class Permission(object):
    """
    A representation of a specific profile permission.

    This object is primarily used by the ``check_perms`` filter for object-
    level permission testing, but can also be boolean tested against to see
    whether the profile has the permission at a client/group level.
    """

    def __init__(self, permissions, perm):
        self.permissions = permissions
        self.perm = perm

    def __bool__(self):
        return self.perm in self.permissions

    def check_perm(self, obj, no_grant=False):
        from aviation.apps.account.utils import has_permission
        user = self.permissions._profile.user
        return user and has_permission(user, obj, self.perm, no_grant=no_grant)


class Permissions(object):
    """
    A helper object which is used to check permissions for a profile in an
    efficient manner.
    """

    def __init__(self, profile, permissions_attrs=('permissions_set',)):
        self._profile = profile
        self._permissions_attrs = permissions_attrs

    def __iter__(self):
        """
        Iterate the permissions explicitly given to this profile.

        This will *not* include permissions implicitly granted by a superperm.
        """
        perms = set()
        for attr in self._permissions_attrs:
            perms = perms | set(getattr(self._profile, attr))
        return iter(sorted(perms))

    def __bool__(self):
        """
        This is nonzero if any of the profile's permissions_attrs are nonzero.
        """
        for attr in self._permissions_attrs:
            if getattr(self._profile, attr):
                return True
        return False

    def __contains__(self, perm):
        """
        Iterate all permissions attributes on the profile, looking for a
        permission match.
        """
        for attr in self._permissions_attrs:
            if perm in getattr(self._profile, attr):
                return True
        return False

    def __getitem__(self, perm):
        """
        If the first attribute in permissions_attrs is a dictionary, then just
        return that item (used in profile.group_permissions) otherwise return a
        Permission object which can be used by the ``check_perms`` template
        filter.
        """
        if not self._permissions_attrs:
            raise KeyError
        first_perms_block = getattr(self._profile,
                                    self._permissions_attrs[0])
        if isinstance(first_perms_block, dict):
            # If the attribute is a dictionary, it is used by
            # profile.group_permissions where each key is a permission and the
            # value is a list of groups for which the profile has that
            # permission.
            return first_perms_block.get(perm, [])
        return Permission(self, perm)


class PermissionModel(models.Model):
    """
    An abstract model which provides a simple way of getting and setting a list
    of basic string permissions in a comma separated text field.
    """
    _permissions = models.TextField(blank=True)

    def _get_permissions(self):
        """
        Return a set of string-based permissions.

        Modifying the set will cause the permissions to be altered when the
        instance is saved.
        """
        if not hasattr(self, '_cached_perms'):
            self._cached_perms = set([p for p in
                                      self._permissions.split(',') if p])
        return self._cached_perms

    def _set_permissions(self, perms):
        """
        Override the permissions for this instance (must be passed an
        iterable).
        """
        if not isinstance(perms, set):
            perms = set(perms)
        self._cached_perms = perms

    permissions_set = property(_get_permissions, _set_permissions)

    def save(self, *args, **kwargs):
        if hasattr(self, '_cached_perms'):
            self._permissions = ','.join(self._cached_perms)
        super(PermissionModel, self).save(*args, **kwargs)

    class Meta:
        app_label = 'account'
        abstract = True


def logo_upload_path(instance, filename):
    return 'client-logo/%s/%s' % (instance.slug, filename)


class Client(models.Model):
    """
    A client of the awarnys service.
    """
    TRIAL = 'T'
    ACTIVE = 'A'
    LOCKDOWN = 'L'
    RETIRED = 'R'
    STATUSES = (
        (TRIAL, _('Trial')),
        (ACTIVE, _('Active')),
        (LOCKDOWN, _('Lockdown')),
        (RETIRED, _('Inactive')),
    )

    PUBLIC = 0
    SEMI_PUBLIC = 1
    PRIVATE = 2

    VISIBILITY = (
        (PUBLIC, _('Public')),
        (SEMI_PUBLIC, _('Semi-Public')),
        (PRIVATE, _('Private'))
    )

    name = models.CharField(_('Name'), max_length=100)
    slug = models.SlugField(
        _('Slug'), max_length=30, unique=True, db_index=True)
    date_created = models.DateTimeField(_('Date Joined'), default=timezone.now)
    status = models.CharField(
        _('Status'), max_length=1, choices=STATUSES, default=TRIAL)
    owner = models.ForeignKey(User, on_delete=models.PROTECT)
    logo = models.FileField(
        _('Logo'), upload_to=logo_upload_path, blank=True, null=True)
    category_group = models.ForeignKey('track.CategoryGroup', on_delete=models.PROTECT)
    sandbox_template = models.BooleanField(_('Sandbox Template'), default=False)
    description = models.TextField(_('description'), blank=True, null=True)
    visibility = models.IntegerField(
        _('visibility'), choices=VISIBILITY, default=PRIVATE)

    class Meta:
        db_table = 'client_client'
        app_label = 'account'
        ordering = ('name',)

    def __unicode__(self):
        return self.name

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('switch-client', kwargs={'slug': self.slug})

    def save(self, *args, **kwargs):
        """
        Override in order to hook company, categories creation for new clients.
        """
        if not self.pk:
            create_company = True
            create_categories = True
            create_aircrafts = True
        client = super().save(*args, **kwargs)

        from aviation.apps.enterprise.models import Company, BillingInfo
        from aviation.apps.category import initial_data
        from aviation.apps.track.models import Category
        from aviation.apps.companies.models import INITIAL_ACCOUNTS
        from aviation.apps.financial.models import Account
    
        if create_company:
            company = Company.objects.create(client=self, name=self.name, active=True)

            # create company accounts
            for account in INITIAL_ACCOUNTS:
                account['company'] = company
                account['client'] = self
                Account.objects.create(**account)
                
            # Create billing info
            BillingInfo.objects.create(
                billing_object=company,
                client=self,
                name=company.name,
                remittance_email=self.owner.email,
                billing_email=self.owner.email,
                is_company=True
            )
            
        if create_categories:
            initial_data.load_categories(new_client=None, client_slug=self.slug)

        if create_aircrafts:
            from aviation.apps.track.models import TrackedObject
            company = Company.objects.get(client=self)
            category = Category.objects.get(slug='aircraft')
            data = {
                'tail_number': 'N12345',
                'make': 'Vought',
                'model': 'F-8A Crusader',
                'rate': 0,
                'serial_number': '',
                'owner': company,
                'category': category,
                'client': self
            }
            TrackedObject.objects.create(**data)


def avatar_upload_path(instance, filename):
    username = instance.user and instance.user.username or '_nouser'
    return 'avatars/%s/%s/%s' % (username, instance.client.slug, filename)


class ClientProfile(PermissionModel, ProfileBase):
    """
    A user's profile for an awarnys client.

    If not linked with a user yet, it is yet to be claimed.
    """
    user = models.ForeignKey(User, blank=True, null=True, on_delete=models.PROTECT)
    client = models.ForeignKey(Client, related_name='profiles', on_delete=models.PROTECT)
    active = models.BooleanField(_('Active'), default=True,
                                 help_text=_('Inactive users cannot sign in or collaborate.'))
    receive_system_comments = models.BooleanField(
        _('Receive System Comments'), default=False)
    executive_reviewer = models.BooleanField(
        _('Executive reviewer'), default=False)

    # Profile fields (override Identity fields)
    use_identity_fields = models.BooleanField(
        _('Use Identity Fields'), default=False)

    first_name = models.CharField(
        _('first name'), max_length=30, blank=True, null=True)
    last_name = models.CharField(
        _('last name'), max_length=30, blank=True, null=True)
    email = models.EmailField(
        _('Email address'), max_length=100, blank=True, null=True)
    avatar = models.ImageField(
        _('Photo'), upload_to=avatar_upload_path, blank=True, null=True)

    billing = GenericRelation('enterprise.BillingInfo')

    objects = managers.ClientProfileManager()

    class Meta:
        app_label = 'account'
        db_table = 'client_clientprofile'

    def __unicode__(self):
        return self.public['name']

    def __str__(self):
        return self.public['name']

    def get_name(self):
        """
        Return profile name.
        Keep in mind first_name and last_name fields
        are not required on this model.
        """
        first = self.first_name or ''
        last = self.last_name or ''
        if first and last:
            name = ' '.join([first, last])
        elif first or last:
            name = first or last
        elif not self.user:
            name = 'Unnamed person'
        else:
            name = self.user.get_full_name() or self.user.email
        return name

    def get_short_name(self):
        """
        Returns a shortened version of the profile's public name.
        Returns part of the name before a ' ' or an @ symbol AND
        never returns more than 15 characters.
        """
        return self.public['name'].strip().split(' ')[0].split('@')[0][:15]

    @property
    def public(self):
        """
        Return the information which should be publicly available, either
        from this profile or from the user's identity if they choose that
        option.
        """
        use_identity = self.use_identity_fields
        if use_identity:
            try:
                self.user
                use_identity = bool(self.user.identity)
            except (ObjectDoesNotExist, AttributeError):
                use_identity = False
        if use_identity:
            info = {
                'name': self.user.get_full_name() or self.user.username,
                'email': self.user.email,
            }
            object = self.user.identity
        else:
            info = {
                'name': self.get_name(),
                'email': self.email,
            }
            object = self
        info.update({
            'avatar': object.avatar,
            'phone': object.phone,
            # TODO: ClientProfile doesn't have a timezone field.
            'timezone': object.timezone,
        })
        return info

    @property
    def permissions(self):
        """
        Return the permissions for a profile.
        """
        return Permissions(self)

    @property
    def client_permissions(self):
        """
        Retrieve the client-wide permissions for a profile.
        """
        return Permissions(self, ('permissions_set',))

    def grant_permissions(self, profile):
        """
        Return a list of extra permissions granted to the ``profile``.
        """
        super_obj = super(ClientProfile, self)
        if hasattr(super_obj, 'grant_permissions'):
            perms = super_obj.grant_permissions(profile)
        else:
            perms = []

        if profile == self:
            perms.extend(['view', 'edit'])

        return perms

    def edit_url(self):
        return reverse('client-profile-edit', args=[self.pk])

    def is_admin(self):
        return 'edit' in self.client_permissions

    def _can_delete(self):
        if not self.id:
            return False

        related_to_ignore = (
            'account:authtoken',
            'account:profileclaim',
            'account:clientprofilerate',)

        for related in self._meta.get_fields():
            if (related.one_to_many or related.one_to_one) and related.auto_created and not related.concrete:
                if related.name not in related_to_ignore:
                    kwargs = {}
                    kwargs[related.field.name] = self
                    if related.related_model.objects.filter(**kwargs).exists():
                        return False

        m2m_accessor_name_to_use = (
            'piloted_objects',
            'vehicles',  # this really is the related object name :)
        )

        for m2m in self._meta.get_fields():
            if m2m.many_to_many and m2m.auto_created:
                if m2m.get_accessor_name() in m2m_accessor_name_to_use:
                    kwargs = {}
                    kwargs[m2m.field.name] = self

                    if m2m.related_model.objects.filter(**kwargs).exists():
                        return False

        return True

    def revoke_permissions(self, profile):
        if not self._can_delete():
            return ['delete']
        return []

    def serialize(self):
        avatar = self.public.get('avatar', None)
        return {
            'id': self.pk,
            'name': self.public.get('name'),
            'email': self.public.get('email', ''),
            'avatar': avatar.url if avatar else None,
            'active': self.active,
            'edit_url': self.edit_url(),
            'receive_system_comments': self.receive_system_comments
        }


class ProfileClaim(models.Model):
    """
    A hash which can be used to claim a profile.
    """
    profile = models.OneToOneField(ClientProfile, on_delete=models.PROTECT)
    sent = models.DateTimeField(_('Sent'), default=timezone.now)
    hash = models.CharField(_('Hash'), max_length=20)
    invited_by = models.ForeignKey(ClientProfile, related_name='invited_by', blank=True, null=True,
                                   on_delete=models.PROTECT)

    class Meta:
        app_label = 'account'
        db_table = 'client_profileclaim'

    def save(self, *args, **kwargs):
        encoded = ('%s-%s' % (settings.SECRET_KEY, self.profile.pk)).encode('utf-8')
        self.hash = sha1(encoded).hexdigest()[:20]
        return super(ProfileClaim, self).save(*args, **kwargs)

    def __unicode__(self):
        return 'Claim for %s' % self.profile

    def __str__(self):
        return 'Claim for %s' % self.profile

    def get_absolute_url(self):
        return reverse('claim-profile', args=[self.hash])


class AuthToken(models.Model):
    """
    Unique token used for authenticating API calls.
    """
    profile = models.OneToOneField(ClientProfile, related_name='auth_token', on_delete=models.PROTECT)
    token = models.CharField(
        _('Token'), max_length=22, unique=True, db_index=True)

    class Meta:
        app_label = 'account'
        db_table = 'client_authtoken'

    def __unicode__(self):
        return 'Authentication token for %s' % self.profile

    def __str__(self):
        return 'Authentication token for %s' % self.profile

    def cycle_token(self, commit=True):
        """
        Generate a new token hash for this token.
        """
        self.token = base64.urlsafe_b64encode(uuid.uuid4().bytes).rstrip('=')
        if commit:
            self.save()

    def save(self, *args, **kwargs):
        if not self.token:
            self.cycle_token(commit=False)
        super(AuthToken, self).save(*args, **kwargs)


# If this model is moved to another location, be sure to update
# the related models list in ClientProfile._can_delete()
class ClientProfileRate(models.Model):
    """
    A rate for a specific ClientProfile

    At this point in time, it is only used for a `ClientProfile`
    that is a pilot.

    It has been put in a separate model since we may have a situation
    in the future where we need to support multiple rates per profile,
    like one rate on a specific tracked object, etc. This will hopefully
    at least give us a sane jumping off point.
    """
    client_profile = models.OneToOneField(ClientProfile, on_delete=models.PROTECT)
    rate = models.DecimalField(
        _('Rate'), max_digits=6, decimal_places=2, blank=True, null=True,
        help_text='Rate per hour')

    class Meta:
        app_label = 'account'
        db_table = 'client_clientprofilerate'

    def __unicode__(self):
        return "{0} - {1}".format(self.client_profile, self.rate)

    def __str__(self):
        return "{0} - {1}".format(self.client_profile, self.rate)

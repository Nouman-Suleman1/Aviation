import cProfile
import datetime
import os
from django.conf import settings
from django.urls import reverse
from django.utils.formats import date_format as django_date_format
from aviation.settings.base_dirs import PROFILE_DIR


class Info(object):
    """
    An abstraction wrapper around an object (usually an Awarnys specific one).

    It provides some standard methods to get the default url (via
    :meth:`get_absolute_url`) and the unicode representation (via the standard
    :meth:`__unicode__`).
    """
    url_key = None

    def __init__(self, obj, *args, **kwargs):
        """
        Set the underlying object to the :attr:`obj` attribute for access
        within other methods.
        """
        self.obj = obj

    def __unicode__(self):
        """
        The unicode representation of the underlying object.
        """
        return str(self.obj)

    def __str__(self):
        """
        The unicode representation of the underlying object.
        """
        return str(self.obj)

    @staticmethod
    def match(obj):
        """
        A hook for subclasses to match against specific object instances.

        Return ``True`` if the instance should use this class (the base always
        just returns ``False``).
        """
        return False

    @property
    def get_absolute_url(self):
        """
        Get the absolute url of the underlying object.
        """
        return self.obj.get_absolute_url

    def construct_url(self, name):
        """
        Helper method that can handle the generic construction of common
        formatted urls.
        """
        return reverse(self.construct_url_key(name), args=[self.obj.pk])

    def construct_url_key(self, name):
        """
        Helper method that calculates the correct url name for an object.

        Rather than overriding this method, subclasses may just want to set
        the :attr:`url_key` property.
        """
        if self.url_key is None:
            raise NotImplementedError("Expected the url_key property to be "
                                      "set")
        return self.url_key % name


class InfoLibrary(object):
    """
    A library of classes that should use a specific subclass of Info.
    """

    def __init__(self):
        """
        Set up an initially empty :attr:`library` list.
        """
        self.library = []

    def register(self, info_cls):
        """
        Register a new Info subclass in the library.
        """
        self.library.append(info_cls)

    def __call__(self, obj, *args, **kwargs):
        """
        Build the correct :cls:`Info` wrapper for an object instance.
        """
        matching_cls = Info
        for info_cls in self.library:
            if info_cls.match(obj):
                matching_cls = info_cls
                break
        return matching_cls(obj=obj, *args, **kwargs)


info = InfoLibrary()


def date_format(date):
    """
    Use this function for all date formatting!
    """
    if isinstance(date, (datetime.date, datetime.datetime)):
        return django_date_format(date, format="SHORT_DATE_FORMAT")
    else:
        return ''


def case_insensitive_sort(my_list, item_name='title'):
    """
    Sorts a list of dictionaries by applying str.lower to
    a named dictionary element and sorting by that value.
    """
    aux_list = [(x[item_name].lower(), x) for x in my_list]
    sorted_list = sorted(aux_list, key=lambda k: k[0])
    #        key=cmp_to_key(lambda x, y: cmp(x[0], y[0])))
    return [x[1] for x in sorted_list]


def get_file_path(filefield):
    """Util method for getting a file's storage path"""
    try:
        path, ext = os.path.splitext(filefield.path)
    except NotImplementedError:
        # A naive workaround for cases where the storage backend is S3
        path, ext = os.path.splitext(filefield.name)
    return path, ext


def get_location_model():
    """
    Utility method that returns the Location model registered for this site
    """
    pathparts = settings.AWARNYS_LOCATION_MODEL.split('.')
    modelname = pathparts[-1]
    module = __import__('.'.join(pathparts[:-1]),
                        globals(),
                        locals(),
                        [modelname],
                        0)
    return getattr(module, modelname)


def get_location_model_applabel():
    """
    Utility method that returns the Location model's app_label
    """
    instance = get_location_model()()
    return "{}.{}".format(instance._meta.app_label, instance._meta.object_name)


"""
Aviation core utilities
"""


def actionable_by_profile(discussion, profile):
    """
    Returns True if `profile` can take action on `discussion`.
    """
    if not profile:
        actionable = False
    else:
        uncleared_mentions = discussion.mentions.filter(profile=profile,
                                                        date_cleared=None)
        if not uncleared_mentions:
            # Collaborators can act on not-completed ToDo discussions.
            if discussion.is_todo and not discussion.is_completed and \
                    discussion.attached_to.is_collaborator(profile):
                actionable = True
            else:
                actionable = False
        else:
            actionable = True

    return actionable


def do_cprofile(func):
    """Python Profiling Decorator

    How to use:
     1. add `@do_cprofile` above the function you want to profile
     2. in the web browser, go to the url / perform the action required to execute the function you want to profile
     3. shell into the docker container
        `docker exec -it awarnysaviation_awarnys-aviation_1 /bin/bash`
     4. navigate to the profile directory
        - to get the profile directory:
            `echo "from aviation.settings.base_dirs import PROFILE_DIR; print(PROFILE_DIR);" | python3 ./manage.py shell`
        `cd /usr/apps/awarnys/aviation/local/profile` (if running on local, as of April 2018)
     5. install snakeviz so you can see the profile. no reason to make it a project dependency because its only used ad hoc
        `pip install snakeviz`
     6. start the snakeviz server
        `snakeviz -H 0.0.0.0 -p 8081 -s {your_function_name}.prof`
     7. go to the provided web route location after the snakeviz server starts
    """

    def profiled_func(*args, **kwargs):
        profile = cProfile.Profile()
        try:
            profile.enable()
            result = func(*args, **kwargs)
            profile.disable()
            return result
        finally:
            profile.dump_stats(PROFILE_DIR + '/' + str(func.__name__) + ".prof")

    return profiled_func


# Determine if a value is a positive number
# Useful for input validation, especially for query parameters
def validate_pos_num(val):
    try:
        num = int(val)
    except ValueError:
        return False

    if num <= 0:
        return False

    return True


# Get a slice of a queryset
# page - The slice number we want
# page_size - The size of the slice
def slice_queryset(queryset, page, page_size):
    if queryset:

        # Handle invalid input
        if validate_pos_num(page):
            page = int(page)
        else:
            page = 1

        if validate_pos_num(page_size):
            page_size = int(page_size)
        else:
            page_size = 20

        # Get the slice
        start = page_size * (page - 1)
        end = page_size * page
        return queryset[start:end]
    return queryset


# Get a query parameter value
# request - The Request containing the query parameters
# param_name - The name of the parameter. This should be a string.
# default_val - Our default value if there's a problem getting the parameter
def get_query_param(request, param_name, default_val):
    if param_name in request.GET:
        param_val = request.GET[param_name]
        if validate_pos_num(param_val):
            param_val = int(param_val)
            return param_val
    return default_val

def get_history(instance):
    """
    Get all the activity record stream associated with a partuicular record.
    """
    from actstream.models import action_object_stream
    activity = action_object_stream(instance)
    return activity

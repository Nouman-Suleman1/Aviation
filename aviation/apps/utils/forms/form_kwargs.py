def get_form_kwargs(request):
    """
    A simple helper which returns the correct kwargs when a POST request is
    used.

    Usage::

        form = MyForm(**get_form_kwargs(request))
        if form.is_valid():
            ...

    """
    if request.method == 'POST':
        return {'data': request.POST, 'files': request.FILES}
    return {'data': None, 'files': None}

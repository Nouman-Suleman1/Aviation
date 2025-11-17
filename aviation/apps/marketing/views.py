'''
Marketing views
'''
from django.conf import settings
from django.shortcuts import redirect, render
from django.views import generic
from django.views.generic.edit import FormView
from aviation.apps.marketing.forms import ContactForm
from aviation.apps.client.views import register_client
from aviation.apps.account.decorators import check_client_only
from aviation.apps.account.utils import redirect_to_non_client

def static_page(request, template_name=None, logged_in_can_view=False):
    """
    Render a static page with conditional context for logged-in/logged-out users.
    """
    # Redirect if logged in and not allowed to view
    if not logged_in_can_view and request.user.is_authenticated:
        return redirect('dashboard-dashboard')

    # Redirect to non-client view if not authenticated and non-client context is present
    if not request.user.is_authenticated and hasattr(request, 'awarnys_client'):
        prefix = getattr(request, 'non_client_prefix', None)
        if prefix:
            return redirect_to_non_client(request)

    # Context for base template based on authentication status
    base_template = "marketing/base_logged-in.html" if request.user.is_authenticated else "marketing/base_logged-out.html"

    return render(request, template_name or "default_template.html", {
        'base_template': base_template,
        'template_name': template_name,
    })

@check_client_only
def static_client_page(request, template_name):
    """
    Render a static page for clients only with optional analytics context.
    """
    context = {'use_analytics': getattr(settings, 'USE_ANALYTICS', False)}
    return render(request, template_name, context)



def contact_page(request, thanks=False):
    """
    Contact page with form handling.
    """
    form = ContactForm(request.POST or None)

    if form.is_valid():
        form.send_email()
        thanks = True
        return redirect('/contact/thanks/')

    base_template = "marketing/base_logged-in.html" if request.user.is_authenticated else "marketing/base_logged-out.html"

    return render(request, 'marketing/contact.html', {
        'form': form,
        'base_template': base_template,
        'thanks': thanks,
    })


def marketing_register_client(request, template_name='marketing/sign-up.html'):
    '''
    Override the default register client view/template
    for the marketing context.
    '''
    response = register_client(request, template_name=template_name)

    return response

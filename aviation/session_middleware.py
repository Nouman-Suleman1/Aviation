import os
from datetime import datetime, timedelta
from django.contrib import auth
from django.http import HttpResponseRedirect
from django.utils.deprecation import MiddlewareMixin

class AutoLogout(MiddlewareMixin):
    def process_request(self, request):
        if 'remember_me' in request.session:
            if request.session['remember_me'] == True:
                return

        if not request.user or not request.user.is_authenticated:
            return

        timeout = os.environ.get('AUTO_LOGOUT_DELAY')
        timeout_as_number = int(timeout)

        try:
            if datetime.now() - request.session['last_touch'] > timedelta(seconds=timeout_as_number):
                auth.logout(request)
                del request.session['last_touch']
                response = HttpResponseRedirect("/identity/login")
                response.delete_cookie('sessionid')
                return response
        except KeyError:
            pass

        request.session['last_touch'] = datetime.now()

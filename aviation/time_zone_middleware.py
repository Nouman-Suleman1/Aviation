from django.utils import timezone
import pytz

class UserTimeZoneMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user_time_zone = request.session.get('time_zone')
        if user_time_zone:
            timezone.activate(pytz.timezone(user_time_zone))    
        else:
            timezone.deactivate()
        response = self.get_response(request)
        return response

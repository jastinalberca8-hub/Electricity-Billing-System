from django.conf import settings
from django.contrib import messages


class SessionExpiredMessageMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        session_cookie = request.COOKIES.get(settings.SESSION_COOKIE_NAME)
        if session_cookie:
            request.session.get("_auth_user_id")
            if request.session.session_key is None:
                messages.error(request, "Session Expired")

        return self.get_response(request)

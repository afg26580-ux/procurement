from django.conf import settings
from django.middleware.locale import LocaleMiddleware as DjangoLocaleMiddleware


class ArabicDefaultLocaleMiddleware(DjangoLocaleMiddleware):
    """Keep Arabic as the interface language until the user picks another one."""

    def process_request(self, request):
        cookie_name = settings.LANGUAGE_COOKIE_NAME
        session_language = getattr(request, "session", {}).get("_language")
        if cookie_name not in request.COOKIES and not session_language:
            request.COOKIES = {**request.COOKIES, cookie_name: settings.LANGUAGE_CODE}
        super().process_request(request)

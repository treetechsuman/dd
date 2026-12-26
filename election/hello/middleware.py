from django.conf import settings


class NoIndexMiddleware:
    """Ask search engines not to list any page while SITE_NOINDEX is on."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if settings.SITE_NOINDEX:
            response['X-Robots-Tag'] = 'noindex, nofollow'
        return response

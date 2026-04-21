from django.conf import settings


def django_debug(request):
    """Expose DEBUG to templates without relying on INTERNAL_IPS (needed for 127.0.0.1, 0.0.0.0)."""
    return {"django_debug": settings.DEBUG}

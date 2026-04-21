from django.conf import settings
from django.contrib.auth.views import redirect_to_login
from django.shortcuts import redirect
from django.urls import reverse


class GlobalAuthWallMiddleware:
    """
    Enforces login for all routes except explicit exemptions.
    Approved users (or staff) may access the app; others see pending approval.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path_info

        if self._is_exempt(path):
            return self.get_response(request)

        user = request.user
        if not user.is_authenticated:
            return redirect_to_login(request.get_full_path(), login_url=settings.LOGIN_URL)

        if user.is_staff:
            return self.get_response(request)

        if not getattr(user, "is_approved", False):
            pending_prefix = reverse("journal:pending")
            if path == pending_prefix or path.startswith(pending_prefix):
                return self.get_response(request)
            return redirect(reverse("journal:pending"))

        return self.get_response(request)

    @staticmethod
    def _is_exempt(path: str) -> bool:
        exempt_prefixes = getattr(
            settings,
            "AUTH_WALL_EXEMPT_PREFIXES",
            (),
        )
        for prefix in exempt_prefixes:
            if path.startswith(prefix):
                return True
        return False

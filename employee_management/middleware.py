from django.http import JsonResponse

from .utils import decode_jwt


class AuthMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):

        if request.path.startswith("/api/secure/"):
            token = request.headers.get("Authorization")

            if not token:
                return JsonResponse({"error": "Token missing"}, status=401)

            token = token.replace("Bearer ", "")
            decoded = decode_jwt(token)

            if not decoded:
                return JsonResponse({"error": "Invalid or expired token"}, status=401)

            request.user_id = decoded["user_id"]

        return self.get_response(request)

class DisableCSRFCheckForApi:
    """
    Development convenience middleware:
    Mark requests to API endpoints as exempt from CSRF checks so clients like Postman
    can easily call PUT/POST/DELETE without a CSRF cookie.

    IMPORTANT: For production, remove this middleware and use proper token/JWT authentication.
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Only disable CSRF for API routes under '/api/' — adjust as needed.
        if request.path.startswith("/api/"):
            request._dont_enforce_csrf_checks = True
        return self.get_response(request)

"""Tiny CORS middleware (no extra package needed).

The API is public, read-only and uses no cookies, so allowing any origin is safe.
Restrict it by setting CORS_ALLOWED_ORIGINS="https://your-frontend.vercel.app".
"""
import os

from django.http import HttpResponse


class SimpleCorsMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        raw = os.environ.get("CORS_ALLOWED_ORIGINS", "*")
        self.allowed = [o.strip().rstrip("/") for o in raw.split(",") if o.strip()]

    def __call__(self, request):
        origin = request.headers.get("Origin")
        if request.method == "OPTIONS" and origin:
            response = HttpResponse(status=204)  # answer the browser's preflight
        else:
            response = self.get_response(request)

        if origin and ("*" in self.allowed or origin in self.allowed):
            response["Access-Control-Allow-Origin"] = origin
            response["Vary"] = "Origin"
            response["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
            response["Access-Control-Allow-Headers"] = "Content-Type"
            response["Access-Control-Max-Age"] = "86400"
        return response

"""Minimal Django settings for ChatUap. No database is needed."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# On Vercel set SECRET_KEY in Project Settings -> Environment Variables.
SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-change-me")
DEBUG = os.environ.get("DEBUG", "0") == "1"
ALLOWED_HOSTS = [
    h.strip()
    for h in os.environ.get("ALLOWED_HOSTS", ".vercel.app,localhost,127.0.0.1").split(",")
    if h.strip()
]

INSTALLED_APPS = ["chat"]

MIDDLEWARE = [
    "chat.cors.SimpleCorsMiddleware",
    "django.middleware.common.CommonMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {}  # the answers come from data/knowledge.json, not a database

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Dhaka"
USE_TZ = True
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

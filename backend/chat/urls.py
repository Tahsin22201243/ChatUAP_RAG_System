from django.urls import path

from . import views

urlpatterns = [
    path("chat/", views.chat, name="chat"),
    path("suggestions/", views.suggestions, name="suggestions"),
    path("health/", views.health, name="health"),
]

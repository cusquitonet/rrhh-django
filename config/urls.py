"""Rutas del proyecto. Por ahora solo el panel de administración."""
from django.contrib import admin
from django.urls import path

urlpatterns = [
    path("admin/", admin.site.urls),
]

from django.contrib import admin
from django.urls import include, path, re_path

from django.conf import settings
from django.conf.urls.static import static
from django.contrib.sitemaps.views import sitemap
from django.db import connection
from django.http import HttpResponse, JsonResponse
from django.views.decorators.http import require_GET
from django.views.static import serve

from malabar_routes_app.sitemaps import (
    StaticViewSitemap,
    TourPackageSitemap,
    DestinationSitemap,
    ActivitySitemap,
    BlogSitemap,
)

sitemaps = {
    "static": StaticViewSitemap,
    "packages": TourPackageSitemap,
    "destinations": DestinationSitemap,
    "activities": ActivitySitemap,
    "blog": BlogSitemap,
}


def robots_txt(request):
    """Serve robots.txt for search engine crawlers"""
    content = """User-agent: *
Disallow: /django-admin/
Disallow: /login/
Disallow: /dashboard/
Disallow: /activities/create/
Disallow: /media/private/
Allow: /static/
Allow: /

Sitemap: https://malabaroutes.com/sitemap.xml
"""
    return HttpResponse(content, content_type="text/plain")


@require_GET
def health_check(request):
    """Used by Render's health check. Returns 200 if the app and database are up."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except Exception:
        return JsonResponse({"status": "error", "database": "down"}, status=503)
    return JsonResponse({"status": "ok"})


urlpatterns = [

    # Health check (Render)
    path("health/", health_check, name="health_check"),

    # SEO
    path("robots.txt", robots_txt, name="robots_txt"),
    path(
        "sitemap.xml",
        sitemap,
        {"sitemaps": sitemaps},
        name="django.contrib.sitemaps.views.sitemap",
    ),

    # Serve uploaded media files even when DEBUG = False
    re_path(
        r"^media/(?P<path>.*)$",
        serve,
        {"document_root": settings.MEDIA_ROOT},
    ),

    # Django built-in admin
    path(
        "django-admin/",
        admin.site.urls,
    ),

    # Malabar Tours website/admin
    path(
        "",
        include("malabar_routes_app.urls"),
    ),
]

handler404 = "malabar_routes_app.views.custom_404"

if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT,
    )
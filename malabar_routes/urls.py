from django.contrib import admin
from django.urls import include, path

from django.conf import settings
from django.conf.urls.static import static
from django.contrib.sitemaps.views import sitemap
from django.http import HttpResponse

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


urlpatterns = [

    # SEO
    path("robots.txt", robots_txt, name="robots_txt"),
    path(
        "sitemap.xml",
        sitemap,
        {"sitemaps": sitemaps},
        name="django.contrib.sitemaps.views.sitemap",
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
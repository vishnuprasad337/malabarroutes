"""
sitemap.py  (place next to models.py in your app)

Sitemap classes for https://malabaroutes.com
URL paths below were taken from the live site, so no URL names are needed.
"""
from django.contrib.sitemaps import Sitemap

from .models import TourPackage, Destination, Blog, Activity


class MalabaroutesSitemap(Sitemap):
    """Base sitemap class for Malabaroutes"""
    protocol = "https"

    def get_domain(self, site=None):
        return "malabaroutes.com"


# --------- Static Pages ---------
class StaticViewSitemap(MalabaroutesSitemap):
    priority = 0.6
    changefreq = "weekly"

    def items(self):
        return [
            "/",
            "/about/",
            "/packages/",
            "/activities/",
            "/destinations/",
            "/gallery/",
            "/blogs/",
            "/contact/",
        ]

    def location(self, item):
        return item


# --------- Tour Packages ---------
class TourPackageSitemap(MalabaroutesSitemap):
    changefreq = "weekly"
    priority = 0.9

    def items(self):
        return TourPackage.objects.all()

    def lastmod(self, obj):
        return obj.created_at

    def location(self, obj):
        return f"/packages/{obj.slug}/"


# --------- Destinations ---------
class DestinationSitemap(MalabaroutesSitemap):
    changefreq = "monthly"
    priority = 0.8

    def items(self):
        return Destination.objects.all()

    def lastmod(self, obj):
        return obj.created_at

    def location(self, obj):
        return f"/destinations/{obj.slug}/"


# --------- Activities / Experiences ---------
class ActivitySitemap(MalabaroutesSitemap):
    changefreq = "weekly"
    priority = 0.7

    def items(self):
        return Activity.objects.filter(is_active=True)

    def lastmod(self, obj):
        return obj.updated_at

    def location(self, obj):
        return f"/activities/{obj.slug}/"


# --------- Blog ---------
class BlogSitemap(MalabaroutesSitemap):
    changefreq = "weekly"
    priority = 0.6

    def items(self):
        return Blog.objects.all()

    def lastmod(self, obj):
        return obj.created_at

    def location(self, obj):
        return f"/blogs/{obj.slug}/"
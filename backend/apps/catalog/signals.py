from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from apps.editorial.sitemap import invalidate_sitemaps

from .models import CatalogSEO, CompanyProfile, PlatformProfile


@receiver(post_save, sender=CatalogSEO)
@receiver(post_save, sender=CompanyProfile)
@receiver(post_save, sender=PlatformProfile)
@receiver(post_delete, sender=CatalogSEO)
@receiver(post_delete, sender=CompanyProfile)
@receiver(post_delete, sender=PlatformProfile)
def invalidate_catalog_sitemap(**kwargs: object) -> None:
    invalidate_sitemaps()

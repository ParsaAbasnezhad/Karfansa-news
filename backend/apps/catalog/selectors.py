from __future__ import annotations

from typing import Any
from urllib.parse import quote

from django.core import signing
from django.db.models import QuerySet

from .models import (
    CatalogAudience,
    CatalogMedia,
    CatalogSection,
    CatalogSEO,
    CatalogService,
    CompanyProfile,
    PlatformProfile,
    catalog_content_updated_at,
)


def published_company() -> CompanyProfile | None:
    company = CompanyProfile.objects.filter(pk=1, is_published=True).first()
    if company and not company.publication_issues():
        return company
    return None


def published_platform() -> PlatformProfile | None:
    platform = PlatformProfile.objects.filter(pk=1, is_published=True).first()
    if platform and not platform.publication_issues():
        return platform
    return None


def published_services() -> QuerySet[CatalogService]:
    return CatalogService.objects.filter(is_published=True).prefetch_related("gallery")


def published_audiences() -> QuerySet[CatalogAudience]:
    return CatalogAudience.objects.filter(is_published=True)


def published_sections() -> QuerySet[CatalogSection]:
    return CatalogSection.objects.filter(is_published=True, is_visible=True)


def published_media() -> QuerySet[CatalogMedia]:
    return CatalogMedia.objects.filter(is_published=True).exclude(kind=CatalogMedia.Kind.PDF)


def media_url(field: Any, *, preview: bool = False) -> str:
    if not media_exists(field):
        return ""
    try:
        token = signing.dumps(
            {
                "model": field.instance._meta.model_name,
                "pk": field.instance.pk,
                "field": field.field.name,
                "preview": preview,
            },
            salt="catalog.media.v1",
        )
        return f"/api/v1/catalog/media/?token={quote(token)}"
    except ValueError:
        return ""


def media_exists(field: Any) -> bool:
    if not field:
        return False
    try:
        return bool(field.storage.exists(field.name))
    except (OSError, ValueError):
        return False


def catalog_payload() -> dict[str, Any]:
    company = published_company()
    platform = published_platform()
    services = list(published_services())
    audiences = list(published_audiences())
    sections = list(published_sections())
    media = [item for item in published_media() if media_exists(item.file)]
    seo = CatalogSEO.objects.filter(pk=1).first()
    pdf = (
        CatalogMedia.objects.filter(kind=CatalogMedia.Kind.PDF, is_published=True)
        .exclude(file="")
        .order_by("-file_updated_at", "-id")
        .first()
    )
    content_updated = catalog_content_updated_at()
    download_available = bool(
        (company or platform)
        and pdf
        and pdf.file_updated_at
        and (content_updated is None or pdf.file_updated_at >= content_updated)
    )

    company_data = None
    if company:
        company_data = {
            "official_name": company.official_name,
            "english_name": company.english_name,
            "short_intro": company.short_intro,
            "description": company.description,
            "slogan": company.slogan,
            "mission": company.mission,
            "vision": company.vision,
            "values": company.values,
            "manager_name": company.manager_name,
            "manager_title": company.manager_title,
            "manager_bio": company.manager_bio,
            "logo": media_url(company.logo),
            "secondary_logo": media_url(company.secondary_logo),
            "cover_image": media_url(company.cover_image),
            "website_url": company.website_url,
            "platform_website_url": company.platform_website_url,
            "email": company.email,
            "phone_numbers": company.phone_numbers,
            "office_address": company.office_address,
            "registration_number": company.registration_number,
            "national_identifier": company.national_identifier,
            "establishment_year": company.establishment_year,
            "social_links": [
                {"title": item.title, "url": item.url}
                for item in company.social_links.filter(is_published=True)
            ],
        }

    platform_data = None
    if platform:
        platform_data = {
            "name": platform.name,
            "introduction": platform.introduction,
            "description": platform.description,
            "capabilities": platform.capabilities,
            "platform_url": platform.platform_url,
            "primary_cta_label": platform.primary_cta_label,
            "primary_cta_url": platform.primary_cta_url,
            "secondary_cta_label": platform.secondary_cta_label,
            "secondary_cta_url": platform.secondary_cta_url,
            "screenshots": [
                media_item(item) for item in media if item.kind == CatalogMedia.Kind.SCREENSHOT
            ],
        }

    return {
        "is_available": company is not None or platform is not None,
        "download_available": download_available,
        "company": company_data,
        "platform": platform_data,
        "services": [
            {
                "id": item.pk,
                "title": item.title,
                "slug": item.slug,
                "short_description": item.short_description,
                "description": item.description,
                "icon": item.icon,
                "cover_image": media_url(item.cover_image),
                "gallery": [
                    media_item(image)
                    for image in item.gallery.filter(is_published=True).exclude(
                        kind=CatalogMedia.Kind.PDF
                    )
                    if media_exists(image.file)
                ],
                "platform_url": item.platform_url,
                "sort_order": item.sort_order,
                "is_featured": item.is_featured,
            }
            for item in services
        ],
        "audiences": [
            {
                "id": item.pk,
                "title": item.title,
                "description": item.description,
                "icon": item.icon,
                "image": media_url(item.image),
                "benefits": item.benefits,
                "sort_order": item.sort_order,
            }
            for item in audiences
        ],
        "sections": [
            {
                "id": item.pk,
                "identifier": item.identifier,
                "section_type": item.section_type,
                "title": item.title,
                "subtitle": item.subtitle,
                "body": item.body,
                "image": media_url(item.image),
                "sort_order": item.sort_order,
            }
            for item in sections
        ],
        "media": [media_item(item) for item in media],
        "seo": (
            {
                "meta_title": seo.meta_title,
                "meta_description": seo.meta_description,
                "og_image": media_url(seo.og_image),
                "canonical_url": seo.canonical_url,
                "social_description": seo.social_description,
                "robots": seo.robots,
            }
            if seo and (company or platform)
            else None
        ),
    }


def media_item(item: CatalogMedia) -> dict[str, Any]:
    return {
        "id": item.pk,
        "kind": item.kind,
        "file": media_url(item.file),
        "alt_text": item.alt_text,
        "caption": item.caption,
        "sort_order": item.sort_order,
    }

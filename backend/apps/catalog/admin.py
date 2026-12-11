from __future__ import annotations

import csv
import io
from typing import TYPE_CHECKING, Any

from django.contrib import admin
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.urls import URLPattern, path, reverse
from django.utils.html import format_html

from . import selectors
from .models import (
    CatalogAudience,
    CatalogMedia,
    CatalogSection,
    CatalogSEO,
    CatalogService,
    CatalogSocialLink,
    CompanyProfile,
    PartnershipRequest,
    PlatformProfile,
)
from .qr import SOURCE_PATTERN, catalog_qr_asset

if TYPE_CHECKING:

    class CompanyProfileAdminBase(admin.ModelAdmin[CompanyProfile]): ...

    class PlatformProfileAdminBase(admin.ModelAdmin[PlatformProfile]): ...

    class CatalogServiceAdminBase(admin.ModelAdmin[CatalogService]): ...

    class CatalogAudienceAdminBase(admin.ModelAdmin[CatalogAudience]): ...

    class CatalogSectionAdminBase(admin.ModelAdmin[CatalogSection]): ...

    class CatalogMediaAdminBase(admin.ModelAdmin[CatalogMedia]): ...

    class PartnershipRequestAdminBase(admin.ModelAdmin[PartnershipRequest]): ...

    class CatalogSEOAdminBase(admin.ModelAdmin[CatalogSEO]): ...

    class CatalogSocialLinkAdminBase(admin.ModelAdmin[CatalogSocialLink]): ...
else:
    CompanyProfileAdminBase = admin.ModelAdmin
    PlatformProfileAdminBase = admin.ModelAdmin
    CatalogServiceAdminBase = admin.ModelAdmin
    CatalogAudienceAdminBase = admin.ModelAdmin
    CatalogSectionAdminBase = admin.ModelAdmin
    CatalogMediaAdminBase = admin.ModelAdmin
    PartnershipRequestAdminBase = admin.ModelAdmin
    CatalogSEOAdminBase = admin.ModelAdmin
    CatalogSocialLinkAdminBase = admin.ModelAdmin


@admin.register(CompanyProfile)
class CompanyProfileAdmin(CompanyProfileAdminBase):
    list_display = ("official_name", "is_published", "updated_at")
    search_fields = ("official_name", "english_name")
    readonly_fields = (
        "publication_check",
        "catalog_preview",
        "qr_download_links",
        "created_at",
        "updated_at",
    )
    fieldsets = (
        (
            "هویت شرکت",
            {"fields": ("official_name", "english_name", "slogan", "short_intro", "description")},
        ),
        (
            "مأموریت و مدیریت",
            {
                "fields": (
                    "mission",
                    "vision",
                    "values",
                    "manager_name",
                    "manager_title",
                    "manager_bio",
                )
            },
        ),
        ("نشان و تصویر", {"fields": ("logo", "secondary_logo", "cover_image")}),
        (
            "راه‌های ارتباطی",
            {
                "fields": (
                    "website_url",
                    "platform_website_url",
                    "email",
                    "phone_numbers",
                    "office_address",
                )
            },
        ),
        (
            "اطلاعات ثبتی",
            {"fields": ("registration_number", "national_identifier", "establishment_year")},
        ),
        (
            "انتشار، پیش‌نمایش و کد QR",
            {
                "fields": (
                    "is_published",
                    "publication_check",
                    "catalog_preview",
                    "qr_download_links",
                )
            },
        ),
        ("زمان‌بندی", {"fields": ("created_at", "updated_at")}),
    )

    def has_add_permission(self, request: HttpRequest) -> bool:
        return not CompanyProfile.objects.exists() and super().has_add_permission(request)

    def has_delete_permission(
        self, request: HttpRequest, obj: CompanyProfile | None = None
    ) -> bool:
        return False

    @admin.display(description="بررسی اطلاعات لازم برای انتشار")
    def publication_check(self, obj: CompanyProfile) -> str:
        missing = obj.publication_issues() if obj else []
        return "آماده انتشار" if not missing else f"موارد تکمیل‌نشده: {', '.join(missing)}"

    @admin.display(description="دریافت کد QR کاتالوگ")
    def qr_download_links(self, obj: CompanyProfile) -> str:
        if not obj:
            return "پس از ذخیره اطلاعات شرکت در دسترس است."
        svg_url = reverse("admin:catalog_companyprofile_qr", args=("svg",))
        png_url = reverse("admin:catalog_companyprofile_qr", args=("png",))
        return format_html(
            '<a href="{}?source=exhibition">دریافت SVG</a> · '
            '<a href="{}?source=exhibition">دریافت PNG</a>',
            svg_url,
            png_url,
        )

    @admin.display(description="پیش‌نمایش محتوا")
    def catalog_preview(self, obj: CompanyProfile) -> str:
        if not obj:
            return "پس از ایجاد اطلاعات شرکت در دسترس است."
        return format_html(
            '<a href="{}" target="_blank" rel="noopener noreferrer">مشاهدهٔ پیش‌نمایش کاتالوگ</a>',
            reverse("admin:catalog_companyprofile_preview"),
        )

    def get_urls(self) -> list[URLPattern]:
        urls = super().get_urls()
        custom = [
            path(
                "qr/<str:format>/",
                self.admin_site.admin_view(self.download_qr),
                name="catalog_companyprofile_qr",
            ),
            path(
                "preview/",
                self.admin_site.admin_view(self.preview_catalog),
                name="catalog_companyprofile_preview",
            ),
        ]
        return custom + urls

    def preview_catalog(self, request: HttpRequest) -> HttpResponse:
        required_models = (
            CompanyProfile,
            PlatformProfile,
            CatalogService,
            CatalogAudience,
            CatalogSection,
            CatalogMedia,
        )
        if not all(
            request.user.has_perm(f"catalog.view_{model._meta.model_name}")
            or request.user.has_perm(f"catalog.change_{model._meta.model_name}")
            for model in required_models
        ):
            return HttpResponse(status=403)
        company = CompanyProfile.objects.filter(pk=1).first()
        return render(
            request,
            "catalog/admin_preview.html",
            {
                "company": company,
                "company_logo_url": (
                    selectors.media_url(company.logo, preview=True) if company else ""
                ),
                "company_cover_url": (
                    selectors.media_url(company.cover_image, preview=True) if company else ""
                ),
                "platform": PlatformProfile.objects.filter(pk=1).first(),
                "services": CatalogService.objects.all(),
                "audiences": CatalogAudience.objects.all(),
                "sections": CatalogSection.objects.all(),
                "media": [
                    {
                        "kind": item.kind,
                        "caption": item.caption,
                        "alt_text": item.alt_text,
                        "is_published": item.is_published,
                        "preview_url": selectors.media_url(item.file, preview=True),
                    }
                    for item in CatalogMedia.objects.all()
                ],
            },
        )

    def download_qr(self, request: HttpRequest, format: str) -> HttpResponse:
        if not self.has_view_permission(request):
            return HttpResponse(status=403)
        source = request.GET.get("source", "catalog").strip()
        if not SOURCE_PATTERN.fullmatch(source):
            return HttpResponse("شناسه کارزار معتبر نیست.", status=400, content_type="text/plain")
        try:
            data, content_type, filename = catalog_qr_asset(source, format)
        except ValueError as exc:
            status = 400 if "کارزار" in str(exc) else 404 if "قالب" in str(exc) else 503
            return HttpResponse(str(exc), status=status, content_type="text/plain")
        response = HttpResponse(data, content_type=content_type)
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        return response


@admin.register(PlatformProfile)
class PlatformProfileAdmin(PlatformProfileAdminBase):
    list_display = ("name", "platform_url", "is_published", "updated_at")
    readonly_fields = ("publication_check", "created_at", "updated_at")
    fieldsets = (
        (
            "معرفی پلتفرم",
            {"fields": ("name", "introduction", "description", "capabilities", "platform_url")},
        ),
        (
            "پیوندهای اقدام",
            {
                "fields": (
                    "primary_cta_label",
                    "primary_cta_url",
                    "secondary_cta_label",
                    "secondary_cta_url",
                )
            },
        ),
        ("انتشار", {"fields": ("is_published", "publication_check")}),
        ("زمان‌بندی", {"fields": ("created_at", "updated_at")}),
    )

    def has_add_permission(self, request: HttpRequest) -> bool:
        return not PlatformProfile.objects.exists() and super().has_add_permission(request)

    def has_delete_permission(
        self, request: HttpRequest, obj: PlatformProfile | None = None
    ) -> bool:
        return False

    @admin.display(description="بررسی اطلاعات لازم برای انتشار")
    def publication_check(self, obj: PlatformProfile) -> str:
        missing = obj.publication_issues() if obj else []
        return "آماده انتشار" if not missing else f"موارد تکمیل‌نشده: {', '.join(missing)}"


@admin.register(CatalogService)
class CatalogServiceAdmin(CatalogServiceAdminBase):
    list_display = ("title", "sort_order", "is_featured", "is_published", "updated_at")
    list_editable = ("sort_order", "is_featured", "is_published")
    list_filter = ("is_published", "is_featured")
    search_fields = ("title", "slug", "short_description")
    ordering = ("sort_order", "id")
    filter_horizontal = ("gallery",)


@admin.register(CatalogAudience)
class CatalogAudienceAdmin(CatalogAudienceAdminBase):
    list_display = ("title", "sort_order", "is_published", "updated_at")
    list_editable = ("sort_order", "is_published")
    list_filter = ("is_published",)
    search_fields = ("title", "description", "benefits")
    ordering = ("sort_order", "id")


@admin.register(CatalogSection)
class CatalogSectionAdmin(CatalogSectionAdminBase):
    list_display = ("title", "section_type", "sort_order", "is_visible", "is_published")
    list_editable = ("sort_order", "is_visible", "is_published")
    list_filter = ("section_type", "is_visible", "is_published")
    search_fields = ("identifier", "title", "subtitle", "body")
    ordering = ("sort_order", "id")
    readonly_fields = ("publication_check",)
    fields = (
        "identifier",
        "section_type",
        "title",
        "subtitle",
        "body",
        "image",
        "sort_order",
        "is_visible",
        "is_published",
        "publication_check",
    )

    @admin.display(description="بررسی انتشار")
    def publication_check(self, obj: CatalogSection) -> str:
        return "آماده انتشار" if obj and obj.title.strip() else "عنوان بخش را وارد کنید."


@admin.register(CatalogMedia)
class CatalogMediaAdmin(CatalogMediaAdminBase):
    list_display = ("caption", "kind", "sort_order", "is_published", "file_updated_at")
    list_editable = ("sort_order", "is_published")
    list_filter = ("kind", "is_published")
    search_fields = ("alt_text", "caption")
    ordering = ("sort_order", "id")
    readonly_fields = ("file_preview", "file_updated_at", "created_at", "updated_at")
    fields = (
        "kind",
        "file",
        "file_preview",
        "alt_text",
        "caption",
        "sort_order",
        "is_published",
        "file_updated_at",
        "created_at",
        "updated_at",
    )

    @admin.display(description="پیش‌نمایش یا دریافت")
    def file_preview(self, obj: CatalogMedia) -> str:
        if not obj or not obj.file:
            return "فایلی بارگذاری نشده است."
        return format_html(
            '<a href="{}" rel="noopener noreferrer">مشاهدهٔ امن فایل</a>',
            selectors.media_url(obj.file, preview=True),
        )


@admin.register(CatalogSocialLink)
class CatalogSocialLinkAdmin(CatalogSocialLinkAdminBase):
    list_display = ("title", "company", "sort_order", "is_published")
    list_editable = ("sort_order", "is_published")
    list_filter = ("is_published",)
    search_fields = ("title", "url")
    ordering = ("sort_order", "id")
    autocomplete_fields = ("company",)


@admin.register(PartnershipRequest)
class PartnershipRequestAdmin(PartnershipRequestAdminBase):
    change_list_template = "admin/catalog/partnershiprequest/change_list.html"
    list_display = (
        "full_name",
        "company_name",
        "phone",
        "subject",
        "status",
        "source_campaign",
        "created_at",
    )
    list_filter = ("status", "created_at", "source_campaign")
    search_fields = ("full_name", "company_name", "phone", "email", "subject", "message")
    readonly_fields = (
        "full_name",
        "company_name",
        "phone",
        "email",
        "subject",
        "message",
        "privacy_consent",
        "source_campaign",
        "created_at",
        "updated_at",
    )
    date_hierarchy = "created_at"
    ordering = ("status", "-created_at")
    list_per_page = 40
    autocomplete_fields = ("assigned_to",)
    fieldsets = (
        ("اطلاعات درخواست‌دهنده", {"fields": ("full_name", "company_name", "phone", "email")}),
        (
            "درخواست همکاری",
            {"fields": ("subject", "message", "privacy_consent", "source_campaign", "created_at")},
        ),
        ("پیگیری داخلی", {"fields": ("status", "internal_notes", "assigned_to", "updated_at")}),
    )

    def has_add_permission(self, request: HttpRequest) -> bool:
        return False

    def get_urls(self) -> list[URLPattern]:
        urls = super().get_urls()
        custom = [
            path(
                "export-csv/",
                self.admin_site.admin_view(self.export_csv),
                name="catalog_partnershiprequest_export",
            )
        ]
        return custom + urls

    def changelist_view(
        self, request: HttpRequest, extra_context: dict[str, Any] | None = None
    ) -> HttpResponse:
        extra_context = extra_context or {}
        extra_context["catalog_export_url"] = reverse("admin:catalog_partnershiprequest_export")
        return super().changelist_view(request, extra_context=extra_context)

    def export_csv(self, request: HttpRequest) -> HttpResponse:
        if not self.has_view_permission(request):
            return HttpResponse(status=403)
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(
            ("نام", "شرکت", "تلفن", "رایانامه", "موضوع", "پیام", "وضعیت", "کارزار", "تاریخ")
        )
        for item in self.get_queryset(request).order_by("-created_at").iterator():
            writer.writerow(
                (
                    _safe_csv_cell(item.full_name),
                    _safe_csv_cell(item.company_name),
                    _safe_csv_cell(item.phone),
                    _safe_csv_cell(item.email),
                    _safe_csv_cell(item.subject),
                    _safe_csv_cell(item.message),
                    _safe_csv_cell(item.get_status_display()),
                    _safe_csv_cell(item.source_campaign),
                    item.created_at.isoformat(),
                )
            )
        response = HttpResponse(
            "\ufeff" + output.getvalue(), content_type="text/csv; charset=utf-8"
        )
        response["Content-Disposition"] = 'attachment; filename="catalog-partnership-requests.csv"'
        return response


@admin.register(CatalogSEO)
class CatalogSEOAdmin(CatalogSEOAdminBase):
    fields = (
        "meta_title",
        "meta_description",
        "og_image",
        "canonical_url",
        "social_description",
        "robots",
    )

    def has_add_permission(self, request: HttpRequest) -> bool:
        return not CatalogSEO.objects.exists() and super().has_add_permission(request)

    def has_delete_permission(self, request: HttpRequest, obj: CatalogSEO | None = None) -> bool:
        return False


def _safe_csv_cell(value: str) -> str:
    if value.lstrip(" \t\r\n").startswith(("=", "+", "-", "@")):
        return f"'{value}"
    return value

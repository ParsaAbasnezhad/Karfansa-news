# ruff: noqa: RUF001 - Persian labels intentionally use Arabic-script characters.
from __future__ import annotations

from datetime import datetime
from typing import Any, Self

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import EmailValidator
from django.db import models
from django.utils import timezone

from apps.common.image_validation import validate_staff_image
from apps.common.models import TimeStampedModel

from .validators import catalog_upload_to, validate_catalog_file, validate_external_https_url

CATALOG_ICON_CHOICES = (
    ("building", "کسب‌وکار"),
    ("box", "محصول"),
    ("compass", "فرصت"),
    ("briefcase", "همکاری"),
    ("news", "گزارش"),
    ("ticket", "حمل‌ونقل"),
    ("file", "امکانات"),
)


class CatalogSingleton(models.Model):
    class Meta:
        abstract = True

    def save(self, *args: Any, **kwargs: Any) -> None:
        self.pk = 1
        super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> tuple[int, dict[str, int]]:
        raise ValidationError("این تنظیمات قابل حذف نیست.")

    @classmethod
    def load(cls: type[Self]) -> Self:
        obj, _created = cls._default_manager.get_or_create(pk=1)
        return obj


class CompanyProfile(CatalogSingleton, TimeStampedModel):
    official_name = models.CharField(max_length=200, blank=True, verbose_name="نام رسمی شرکت")
    english_name = models.CharField(max_length=200, blank=True, verbose_name="نام انگلیسی شرکت")
    short_intro = models.CharField(max_length=500, blank=True, verbose_name="معرفی کوتاه")
    description = models.TextField(blank=True, verbose_name="معرفی کامل")
    slogan = models.CharField(max_length=240, blank=True, verbose_name="شعار برند")
    mission = models.TextField(blank=True, verbose_name="مأموریت")
    vision = models.TextField(blank=True, verbose_name="چشم‌انداز")
    values = models.TextField(blank=True, verbose_name="ارزش‌های شرکت")
    manager_name = models.CharField(max_length=160, blank=True, verbose_name="نام مدیر")
    manager_title = models.CharField(max_length=160, blank=True, verbose_name="عنوان مدیر")
    manager_bio = models.TextField(blank=True, verbose_name="زندگی‌نامه مدیر")
    logo = models.ImageField(
        upload_to=catalog_upload_to,
        validators=[validate_staff_image],
        blank=True,
        verbose_name="نشان اصلی",
    )
    secondary_logo = models.ImageField(
        upload_to=catalog_upload_to,
        validators=[validate_staff_image],
        blank=True,
        verbose_name="نشان دوم",
    )
    cover_image = models.ImageField(
        upload_to=catalog_upload_to,
        validators=[validate_staff_image],
        blank=True,
        verbose_name="تصویر روی جلد",
    )
    website_url = models.URLField(
        max_length=500,
        blank=True,
        validators=[validate_external_https_url],
        verbose_name="وب‌سایت رسمی",
    )
    platform_website_url = models.URLField(
        max_length=500,
        blank=True,
        default="https://karfansa.ir",
        validators=[validate_external_https_url],
        verbose_name="وب‌سایت پلتفرم",
    )
    email = models.EmailField(blank=True, validators=[EmailValidator()], verbose_name="رایانامه")
    phone_numbers = models.TextField(blank=True, verbose_name="شماره‌های تماس")
    office_address = models.TextField(blank=True, verbose_name="نشانی دفتر")
    registration_number = models.CharField(max_length=80, blank=True, verbose_name="شماره ثبت")
    national_identifier = models.CharField(max_length=20, blank=True, verbose_name="شناسه ملی شرکت")
    establishment_year = models.PositiveSmallIntegerField(
        null=True, blank=True, verbose_name="سال تأسیس"
    )
    is_published = models.BooleanField(default=False, verbose_name="انتشار اطلاعات شرکت")

    class Meta:
        verbose_name = "اطلاعات شرکت"
        verbose_name_plural = "اطلاعات شرکت"

    def __str__(self) -> str:
        return self.official_name or "اطلاعات شرکت"

    def save(self, *args: Any, **kwargs: Any) -> None:
        if self.is_published:
            self.full_clean()
        super().save(*args, **kwargs)

    def publication_issues(self) -> list[str]:
        required = {
            "official_name": "نام رسمی شرکت",
            "short_intro": "معرفی کوتاه",
            "description": "معرفی کامل",
            "slogan": "شعار برند",
            "mission": "مأموریت",
            "vision": "چشم‌انداز",
        }
        return [label for field, label in required.items() if not getattr(self, field).strip()]

    def clean(self) -> None:
        super().clean()
        if self.is_published and self.publication_issues():
            raise ValidationError(
                {
                    "is_published": (
                        f"برای انتشار این موارد را تکمیل کنید: "
                        f"{', '.join(self.publication_issues())}."
                    )
                }
            )


class CatalogSocialLink(TimeStampedModel):
    company = models.ForeignKey(
        CompanyProfile, on_delete=models.CASCADE, related_name="social_links", verbose_name="شرکت"
    )
    title = models.CharField(max_length=80, verbose_name="عنوان شبکه")
    url = models.URLField(
        max_length=500, validators=[validate_external_https_url], verbose_name="نشانی شبکه"
    )
    sort_order = models.PositiveIntegerField(default=0, verbose_name="ترتیب نمایش")
    is_published = models.BooleanField(default=False, verbose_name="انتشار")

    class Meta:
        ordering = ("sort_order", "id")
        verbose_name = "پیوند شبکه اجتماعی"
        verbose_name_plural = "پیوندهای شبکه‌های اجتماعی"

    def __str__(self) -> str:
        return self.title

    def save(self, *args: Any, **kwargs: Any) -> None:
        if self.is_published:
            self.full_clean()
        super().save(*args, **kwargs)


class PlatformProfile(CatalogSingleton, TimeStampedModel):
    name = models.CharField(max_length=200, blank=True, verbose_name="نام پلتفرم")
    introduction = models.CharField(max_length=500, blank=True, verbose_name="معرفی کوتاه")
    description = models.TextField(blank=True, verbose_name="معرفی کامل")
    capabilities = models.TextField(blank=True, verbose_name="توانمندی‌های اصلی")
    platform_url = models.URLField(
        max_length=500,
        blank=True,
        default="https://karfansa.ir",
        validators=[validate_external_https_url],
        verbose_name="نشانی پلتفرم",
    )
    primary_cta_label = models.CharField(
        max_length=100, blank=True, verbose_name="عنوان پیوند اصلی"
    )
    primary_cta_url = models.URLField(
        max_length=500,
        blank=True,
        validators=[validate_external_https_url],
        verbose_name="مقصد پیوند اصلی",
    )
    secondary_cta_label = models.CharField(
        max_length=100, blank=True, verbose_name="عنوان پیوند دوم"
    )
    secondary_cta_url = models.URLField(
        max_length=500,
        blank=True,
        validators=[validate_external_https_url],
        verbose_name="مقصد پیوند دوم",
    )
    is_published = models.BooleanField(default=False, verbose_name="انتشار معرفی پلتفرم")

    class Meta:
        verbose_name = "معرفی پلتفرم کارفنسا"
        verbose_name_plural = "معرفی پلتفرم کارفنسا"

    def __str__(self) -> str:
        return self.name or "معرفی پلتفرم کارفنسا"

    def save(self, *args: Any, **kwargs: Any) -> None:
        if self.is_published:
            self.full_clean()
        super().save(*args, **kwargs)

    def publication_issues(self) -> list[str]:
        required = {
            "name": "نام پلتفرم",
            "introduction": "معرفی کوتاه",
            "description": "معرفی کامل",
            "platform_url": "نشانی پلتفرم",
        }
        return [label for field, label in required.items() if not getattr(self, field).strip()]

    def clean(self) -> None:
        super().clean()
        if self.is_published and self.publication_issues():
            raise ValidationError(
                {
                    "is_published": (
                        f"برای انتشار این موارد را تکمیل کنید: "
                        f"{', '.join(self.publication_issues())}."
                    )
                }
            )


class CatalogMedia(TimeStampedModel):
    class Kind(models.TextChoices):
        IMAGE = "image", "تصویر"
        SCREENSHOT = "screenshot", "تصویر صفحه پلتفرم"
        CORPORATE = "corporate", "تصویر شرکتی"
        PDF = "pdf", "پیوست PDF"

    kind = models.CharField(max_length=20, choices=Kind.choices, verbose_name="گونه رسانه")
    file = models.FileField(
        upload_to=catalog_upload_to,
        validators=[validate_catalog_file],
        verbose_name="فایل",
        help_text="فقط تصویر معتبر یا PDF حداکثر ۲۰ مگابایت پذیرفته می‌شود.",
    )
    alt_text = models.CharField(max_length=240, blank=True, verbose_name="متن جایگزین")
    caption = models.CharField(max_length=300, blank=True, verbose_name="زیرنویس")
    sort_order = models.PositiveIntegerField(default=0, verbose_name="ترتیب نمایش")
    is_published = models.BooleanField(default=False, verbose_name="انتشار رسانه")
    file_updated_at = models.DateTimeField(
        null=True, blank=True, editable=False, verbose_name="زمان جایگزینی فایل"
    )

    class Meta:
        ordering = ("sort_order", "id")
        verbose_name = "رسانه کاتالوگ"
        verbose_name_plural = "رسانه‌های کاتالوگ"

    def __str__(self) -> str:
        return self.caption or self.alt_text or self.get_kind_display()

    def clean(self) -> None:
        super().clean()
        filename = self.file.name or "" if self.file else ""
        if self.file and self.kind == self.Kind.PDF and not filename.lower().endswith(".pdf"):
            raise ValidationError({"file": "برای پیوست PDF فقط فایل PDF انتخاب کنید."})
        if self.file and self.kind != self.Kind.PDF and filename.lower().endswith(".pdf"):
            raise ValidationError({"file": "برای رسانه تصویری، فایل تصویر انتخاب کنید."})
        if self.is_published and not self.file:
            raise ValidationError({"file": "برای انتشار رسانه، بارگذاری فایل الزامی است."})

    def save(self, *args: Any, **kwargs: Any) -> None:
        if self.file and not getattr(self.file, "_committed", True):
            self.file_updated_at = timezone.now()
        if self.is_published:
            self.full_clean()
        super().save(*args, **kwargs)


class CatalogService(TimeStampedModel):
    title = models.CharField(max_length=180, verbose_name="عنوان")
    slug = models.SlugField(max_length=180, unique=True, verbose_name="شناسه نشانی")
    short_description = models.CharField(max_length=500, verbose_name="توضیح کوتاه")
    description = models.TextField(blank=True, verbose_name="توضیح کامل")
    icon = models.CharField(
        max_length=60, blank=True, choices=CATALOG_ICON_CHOICES, verbose_name="شناسه نماد"
    )
    cover_image = models.ImageField(
        upload_to=catalog_upload_to,
        validators=[validate_staff_image],
        blank=True,
        verbose_name="تصویر روی کارت",
    )
    gallery = models.ManyToManyField(
        CatalogMedia, blank=True, related_name="services", verbose_name="گالری رسانه"
    )
    platform_url = models.URLField(
        max_length=500,
        blank=True,
        validators=[validate_external_https_url],
        verbose_name="پیوند مرتبط",
    )
    sort_order = models.PositiveIntegerField(default=0, verbose_name="ترتیب نمایش")
    is_featured = models.BooleanField(default=False, verbose_name="خدمت برجسته")
    is_published = models.BooleanField(default=False, verbose_name="انتشار")

    class Meta:
        ordering = ("sort_order", "id")
        verbose_name = "خدمت کاتالوگ"
        verbose_name_plural = "خدمات و امکانات"

    def __str__(self) -> str:
        return self.title

    def clean(self) -> None:
        super().clean()
        if self.is_published and not self.short_description.strip():
            raise ValidationError({"short_description": "برای انتشار، توضیح کوتاه را تکمیل کنید."})

    def save(self, *args: Any, **kwargs: Any) -> None:
        if self.is_published:
            self.full_clean()
        super().save(*args, **kwargs)


class CatalogAudience(TimeStampedModel):
    title = models.CharField(max_length=180, verbose_name="عنوان مخاطب")
    description = models.TextField(verbose_name="توضیحات")
    icon = models.CharField(
        max_length=60, blank=True, choices=CATALOG_ICON_CHOICES, verbose_name="شناسه نماد"
    )
    image = models.ImageField(
        upload_to=catalog_upload_to,
        validators=[validate_staff_image],
        blank=True,
        verbose_name="تصویر",
    )
    benefits = models.TextField(blank=True, verbose_name="مزیت‌ها")
    sort_order = models.PositiveIntegerField(default=0, verbose_name="ترتیب نمایش")
    is_published = models.BooleanField(default=False, verbose_name="انتشار")

    class Meta:
        ordering = ("sort_order", "id")
        verbose_name = "مخاطب کاتالوگ"
        verbose_name_plural = "مخاطبان هدف"

    def __str__(self) -> str:
        return self.title

    def save(self, *args: Any, **kwargs: Any) -> None:
        if self.is_published:
            self.full_clean()
        super().save(*args, **kwargs)


class CatalogSection(TimeStampedModel):
    class SectionType(models.TextChoices):
        HERO = "hero", "آغاز کاتالوگ"
        ABOUT = "about", "درباره شرکت"
        PLATFORM = "platform", "معرفی پلتفرم"
        SERVICES = "services", "خدمات"
        AUDIENCES = "audiences", "مخاطبان"
        WORKFLOW = "workflow", "روش کار"
        BENEFITS = "benefits", "ارزش پیشنهادی"
        CONTACT = "contact", "ارتباط و همکاری"

    identifier = models.SlugField(max_length=80, unique=True, verbose_name="شناسه بخش")
    section_type = models.CharField(
        max_length=20, choices=SectionType.choices, verbose_name="قالب بخش"
    )
    title = models.CharField(max_length=200, blank=True, verbose_name="عنوان")
    subtitle = models.CharField(max_length=300, blank=True, verbose_name="زیرعنوان")
    body = models.TextField(blank=True, verbose_name="متن")
    image = models.ImageField(
        upload_to=catalog_upload_to,
        validators=[validate_staff_image],
        blank=True,
        verbose_name="تصویر",
    )
    sort_order = models.PositiveIntegerField(default=0, verbose_name="ترتیب نمایش")
    is_visible = models.BooleanField(default=True, verbose_name="نمایش در صفحه")
    is_published = models.BooleanField(default=False, verbose_name="انتشار")

    class Meta:
        ordering = ("sort_order", "id")
        verbose_name = "بخش کاتالوگ"
        verbose_name_plural = "بخش‌های کاتالوگ"

    def __str__(self) -> str:
        return self.title or self.identifier

    def clean(self) -> None:
        super().clean()
        if self.is_published and not self.title.strip():
            raise ValidationError({"title": "برای انتشار، عنوان بخش را تکمیل کنید."})

    def save(self, *args: Any, **kwargs: Any) -> None:
        if self.is_published:
            self.full_clean()
        super().save(*args, **kwargs)


class PartnershipRequest(TimeStampedModel):
    class Status(models.TextChoices):
        NEW = "new", "جدید"
        REVIEWING = "reviewing", "در حال بررسی"
        CONTACTED = "contacted", "تماس گرفته شد"
        COMPLETED = "completed", "تکمیل‌شده"
        CLOSED = "closed", "بسته‌شده"

    full_name = models.CharField(max_length=120, verbose_name="نام و نام خانوادگی")
    company_name = models.CharField(max_length=200, blank=True, verbose_name="نام شرکت")
    phone = models.CharField(max_length=24, verbose_name="شماره تماس")
    email = models.EmailField(blank=True, verbose_name="رایانامه")
    subject = models.CharField(max_length=160, verbose_name="موضوع همکاری")
    message = models.TextField(max_length=3000, verbose_name="پیام")
    privacy_consent = models.BooleanField(verbose_name="پذیرش حریم خصوصی")
    source_campaign = models.CharField(max_length=64, blank=True, verbose_name="منبع/کارزار")
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.NEW, verbose_name="وضعیت درخواست"
    )
    internal_notes = models.TextField(blank=True, verbose_name="یادداشت داخلی")
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        limit_choices_to={"is_staff": True},
        related_name="assigned_catalog_requests",
        verbose_name="کارشناس مسئول",
    )

    class Meta:
        ordering = ("-created_at",)
        verbose_name = "درخواست همکاری"
        verbose_name_plural = "درخواست‌های همکاری"

    def __str__(self) -> str:
        return f"{self.subject} — {self.full_name}"


class CatalogSEO(CatalogSingleton, TimeStampedModel):
    class Robots(models.TextChoices):
        INDEX = "index,follow", "نمایه شود"
        NOINDEX = "noindex,follow", "نمایه نشود"
        NOFOLLOW = "noindex,nofollow", "نمایه و پیوندها دنبال نشوند"

    meta_title = models.CharField(max_length=180, blank=True, verbose_name="عنوان متا")
    meta_description = models.CharField(max_length=320, blank=True, verbose_name="توضیحات متا")
    og_image = models.ImageField(
        upload_to=catalog_upload_to,
        validators=[validate_staff_image],
        blank=True,
        verbose_name="تصویر شبکه‌های اجتماعی",
    )
    canonical_url = models.URLField(
        max_length=500,
        blank=True,
        validators=[validate_external_https_url],
        verbose_name="نشانی اصلی",
    )
    social_description = models.CharField(
        max_length=320, blank=True, verbose_name="توضیح اشتراک‌گذاری"
    )
    robots = models.CharField(
        max_length=30, choices=Robots.choices, default=Robots.INDEX, verbose_name="تنظیم نمایه‌سازی"
    )

    class Meta:
        verbose_name = "تنظیمات سئو کاتالوگ"
        verbose_name_plural = "تنظیمات سئو کاتالوگ"

    def __str__(self) -> str:
        return self.meta_title or "تنظیمات سئو کاتالوگ"


def catalog_content_updated_at() -> datetime | None:
    updated = [
        *CompanyProfile.objects.values_list("updated_at", flat=True),
        *PlatformProfile.objects.values_list("updated_at", flat=True),
        *CatalogService.objects.values_list("updated_at", flat=True),
        *CatalogAudience.objects.values_list("updated_at", flat=True),
        *CatalogSocialLink.objects.values_list("updated_at", flat=True),
        *CatalogMedia.objects.exclude(kind=CatalogMedia.Kind.PDF).values_list(
            "updated_at", flat=True
        ),
        *CatalogSection.objects.values_list("updated_at", flat=True),
        *CatalogSEO.objects.values_list("updated_at", flat=True),
    ]
    return max(updated) if updated else None

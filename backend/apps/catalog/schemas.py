from __future__ import annotations

import re
from typing import Self

from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import validate_email
from ninja import Schema
from pydantic import Field, field_validator, model_validator


class CatalogMediaOut(Schema):
    id: int
    kind: str
    file: str
    alt_text: str
    caption: str
    sort_order: int


class CatalogSocialLinkOut(Schema):
    title: str
    url: str


class CompanyProfileOut(Schema):
    official_name: str
    english_name: str
    short_intro: str
    description: str
    slogan: str
    mission: str
    vision: str
    values: str
    manager_name: str
    manager_title: str
    manager_bio: str
    logo: str
    secondary_logo: str
    cover_image: str
    website_url: str
    platform_website_url: str
    email: str
    phone_numbers: str
    office_address: str
    registration_number: str
    national_identifier: str
    establishment_year: int | None
    social_links: list[CatalogSocialLinkOut]


class PlatformProfileOut(Schema):
    name: str
    introduction: str
    description: str
    capabilities: str
    platform_url: str
    primary_cta_label: str
    primary_cta_url: str
    secondary_cta_label: str
    secondary_cta_url: str
    screenshots: list[CatalogMediaOut]


class CatalogServiceOut(Schema):
    id: int
    title: str
    slug: str
    short_description: str
    description: str
    icon: str
    cover_image: str
    gallery: list[CatalogMediaOut]
    platform_url: str
    sort_order: int
    is_featured: bool


class CatalogAudienceOut(Schema):
    id: int
    title: str
    description: str
    icon: str
    image: str
    benefits: str
    sort_order: int


class CatalogSectionOut(Schema):
    id: int
    identifier: str
    section_type: str
    title: str
    subtitle: str
    body: str
    image: str
    sort_order: int


class CatalogSEOOut(Schema):
    meta_title: str
    meta_description: str
    og_image: str
    canonical_url: str
    social_description: str
    robots: str


class CatalogOut(Schema):
    is_available: bool
    download_available: bool
    company: CompanyProfileOut | None
    platform: PlatformProfileOut | None
    services: list[CatalogServiceOut]
    audiences: list[CatalogAudienceOut]
    sections: list[CatalogSectionOut]
    media: list[CatalogMediaOut]
    seo: CatalogSEOOut | None


class PartnershipRequestIn(Schema):
    full_name: str = Field(min_length=2, max_length=120)
    company_name: str = Field(default="", max_length=200)
    phone: str = Field(min_length=8, max_length=24)
    email: str = Field(default="", max_length=254)
    subject: str = Field(min_length=2, max_length=160)
    message: str = Field(min_length=10, max_length=3000)
    privacy_consent: bool
    website: str = Field(default="", max_length=200)

    @field_validator(
        "full_name",
        "company_name",
        "phone",
        "email",
        "subject",
        "message",
        "website",
        mode="before",
    )
    @classmethod
    def strip_text(cls, value: str) -> str:
        if not isinstance(value, str):
            raise ValueError("مقدار واردشده باید متن باشد.")
        return value.strip()

    @field_validator("phone")
    @classmethod
    def normalize_phone(cls, value: str) -> str:
        translation = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
        compact = re.sub(r"[\s()-]", "", value.translate(translation))
        if re.fullmatch(r"09\d{9}", compact):
            compact = f"+98{compact[1:]}"
        elif re.fullmatch(r"0098\d{10}", compact):
            compact = f"+{compact[2:]}"
        if not re.fullmatch(r"\+?[1-9]\d{7,14}", compact):
            raise ValueError("شماره تماس معتبر وارد کنید.")
        return compact

    @field_validator("email")
    @classmethod
    def validate_optional_email(cls, value: str) -> str:
        if value:
            try:
                validate_email(value)
            except DjangoValidationError as exc:
                raise ValueError("نشانی رایانامه معتبر نیست.") from exc
        return value.lower()

    @field_validator("privacy_consent")
    @classmethod
    def require_consent(cls, value: bool) -> bool:
        if not value:
            raise ValueError("برای ثبت درخواست، پذیرش حریم خصوصی الزامی است.")
        return value

    @model_validator(mode="after")
    def ensure_nonempty(self) -> Self:
        if len(self.full_name) < 2 or len(self.subject) < 2 or len(self.message) < 10:
            raise ValueError("لطفاً اطلاعات درخواست را کامل کنید.")
        return self


class PartnershipRequestOut(Schema):
    message: str

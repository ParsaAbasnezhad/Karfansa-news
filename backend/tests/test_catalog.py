from __future__ import annotations

import io

import pytest
import qrcode  # type: ignore[import-untyped]
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from PIL import Image

from apps.catalog.models import (
    CatalogMedia,
    CatalogService,
    CompanyProfile,
    PartnershipRequest,
    PlatformProfile,
)
from apps.catalog.selectors import media_url
from apps.catalog.validators import validate_catalog_file, validate_external_https_url
from apps.users.models import User

COMPANY = {
    "official_name": "کارفنسا",
    "short_intro": "معرفی کوتاه شرکت",
    "description": "معرفی کامل شرکت",
    "slogan": "شعار شرکت",
    "mission": "مأموریت شرکت",
    "vision": "چشم‌انداز شرکت",
    "is_published": True,
}
PARTNERSHIP = {
    "full_name": "نام مخاطب",
    "company_name": "شرکت نمونه",
    "phone": "09121234567",
    "email": "",
    "subject": "همکاری تجاری",
    "message": "برای همکاری با کارفنسا پیام می‌دهم.",
    "privacy_consent": True,
    "website": "",
}


def test_public_catalog_qr_encodes_karfansaplus(
    client: Client, monkeypatch: pytest.MonkeyPatch
) -> None:
    encoded: list[str] = []
    original_add_data = qrcode.QRCode.add_data

    def capture_data(self: qrcode.QRCode, data: str, *args: object, **kwargs: object) -> None:
        encoded.append(data)
        original_add_data(self, data, *args, **kwargs)

    monkeypatch.setattr(qrcode.QRCode, "add_data", capture_data)

    svg = client.get("/api/v1/catalog/qr/")
    png = client.get("/api/v1/catalog/qr/?format=png")
    invalid = client.get("/api/v1/catalog/qr/?format=jpeg")

    assert svg.status_code == 200 and svg["Content-Type"] == "image/svg+xml"
    assert b"<svg" in svg.content
    assert png.status_code == 200 and png["Content-Type"] == "image/png"
    assert png.content.startswith(b"\x89PNG")
    assert invalid.status_code == 400
    assert encoded == ["https://karfansaplus.ir", "https://karfansaplus.ir"]


@pytest.mark.django_db
def test_company_publication_requires_approved_required_fields() -> None:
    company = CompanyProfile(is_published=True)
    with pytest.raises(ValidationError, match="برای انتشار"):
        company.save()

    company = CompanyProfile.objects.create(**COMPANY)
    assert company.pk == 1
    assert CompanyProfile.objects.count() == 1


@pytest.mark.django_db
def test_public_api_returns_published_content_only(client: Client) -> None:
    CompanyProfile.objects.create(**COMPANY)
    PlatformProfile.objects.create(
        name="پلتفرم",
        introduction="معرفی",
        description="توضیحات",
        platform_url="https://karfansa.ir",
        is_published=True,
    )
    live = CatalogService.objects.create(
        title="خدمت منتشرشده", slug="published", short_description="توضیح", is_published=True
    )
    draft = CatalogService.objects.create(
        title="خدمت پیش‌نویس", slug="draft", short_description="پیش‌نویس", is_published=False
    )

    response = client.get("/api/v1/catalog/")
    payload = response.json()

    assert response.status_code == 200
    assert payload["is_available"] is True
    assert payload["company"]["official_name"] == "کارفنسا"
    assert payload["platform"]["platform_url"] == "https://karfansa.ir"
    assert [item["id"] for item in payload["services"]] == [live.pk]
    assert draft.title not in str(payload)
    assert "internal_notes" not in payload
    assert client.get("/api/v1/catalog/company/").json()["official_name"] == "کارفنسا"
    assert client.get("/api/v1/catalog/platform/").json()["name"] == "پلتفرم"


@pytest.mark.django_db
def test_catalog_is_unpublished_until_a_profile_is_approved(client: Client) -> None:
    CompanyProfile.objects.create(official_name="پیش‌نویس", is_published=False)

    response = client.get("/api/v1/catalog/")
    page = client.get("/catalog")

    assert response.status_code == 200
    assert response.json()["is_available"] is False
    assert response.json()["company"] is None
    assert page.status_code == 200
    assert 'content="noindex,follow' in page.content.decode()
    assert "به‌زودی" in page.content.decode()
    assert "پیش‌نویس" not in page.content.decode()
    assert "<nav " not in page.content.decode()
    assert "<footer " not in page.content.decode()


@pytest.mark.django_db
def test_catalog_public_html_is_independent_from_news_shell(client: Client) -> None:
    CompanyProfile.objects.create(**COMPANY)

    page = client.get("/catalog")
    html = page.content.decode()

    assert page.status_code == 200
    assert 'class="seo-catalog"' in html
    assert "<nav " not in html
    assert "<footer " not in html
    assert 'property="og:site_name" content="کارفنسا"' in html
    assert "NewsMediaOrganization" not in html


@pytest.mark.django_db
def test_partnership_form_requires_csrf_and_consent_and_records_campaign(
    client: Client, settings
) -> None:
    settings.CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
    cache.clear()
    browser = Client(enforce_csrf_checks=True)
    path = "/api/v1/catalog/partnership-requests/?source=exhibition"
    assert browser.post(path, PARTNERSHIP, content_type="application/json").status_code == 403
    browser.get("/api/v1/catalog/csrf/")
    csrf = browser.cookies["csrftoken"].value
    headers = {"HTTP_X_CSRFTOKEN": csrf, "REMOTE_ADDR": "203.0.113.42"}

    invalid = browser.post(
        path,
        {**PARTNERSHIP, "privacy_consent": False},
        content_type="application/json",
        **headers,
    )
    assert invalid.status_code == 422
    valid = browser.post(path, PARTNERSHIP, content_type="application/json", **headers)

    assert valid.status_code == 201
    saved = PartnershipRequest.objects.get()
    assert saved.phone == "+989121234567"
    assert saved.source_campaign == "exhibition"
    assert saved.status == PartnershipRequest.Status.NEW
    assert "internal_notes" not in valid.json()


@pytest.mark.django_db
def test_partnership_form_rate_limits_and_rejects_spam(client: Client, settings) -> None:
    settings.CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
    cache.clear()
    browser = Client(enforce_csrf_checks=True)
    browser.get("/api/v1/catalog/csrf/")
    headers = {
        "HTTP_X_CSRFTOKEN": browser.cookies["csrftoken"].value,
        "REMOTE_ADDR": "203.0.113.43",
    }
    spam = browser.post(
        "/api/v1/catalog/partnership-requests/",
        {**PARTNERSHIP, "website": "spam.example"},
        content_type="application/json",
        **headers,
    )
    assert spam.status_code == 400
    responses = [
        browser.post(
            "/api/v1/catalog/partnership-requests/",
            PARTNERSHIP,
            content_type="application/json",
            **headers,
        )
        for _ in range(4)
    ]
    assert [response.status_code for response in responses] == [201, 201, 201, 429]
    assert PartnershipRequest.objects.count() == 3


@pytest.mark.django_db
def test_url_and_upload_validators_reject_unsafe_destinations_and_files() -> None:
    for unsafe in ("javascript:alert(1)", "//example.com/path", "http://example.com"):
        with pytest.raises(ValidationError):
            validate_external_https_url(unsafe)
    validate_external_https_url("https://karfansa.ir")

    with pytest.raises(ValidationError):
        validate_catalog_file(SimpleUploadedFile("script.svg", b"<svg></svg>"))
    with pytest.raises(ValidationError):
        validate_catalog_file(SimpleUploadedFile("fake.pdf", b"not a PDF"))


@pytest.mark.django_db
def test_admin_qr_assets_and_request_export_require_admin_permissions(client: Client) -> None:
    staff = User.objects.create_user(username="catalog-staff", password="irrelevant", is_staff=True)
    client.force_login(staff)
    export_url = "/admin/catalog/partnershiprequest/export-csv/"
    assert client.get(export_url).status_code == 403

    staff.is_superuser = True
    staff.save(update_fields=("is_superuser",))
    svg = client.get("/admin/catalog/companyprofile/qr/svg/?source=exhibition")
    png = client.get("/admin/catalog/companyprofile/qr/png/?source=exhibition")
    invalid = client.get("/admin/catalog/companyprofile/qr/svg/?source=bad%20source")
    export = client.get(export_url)

    assert svg.status_code == 200 and b"<svg" in svg.content
    assert png.status_code == 200 and png.content.startswith(b"\x89PNG")
    assert invalid.status_code == 400
    assert export.status_code == 200
    assert export["Content-Type"].startswith("text/csv")
    PartnershipRequest.objects.create(
        full_name="مخاطب",
        phone="+989121234567",
        subject="=1+1",
        message="پیام برای همکاری",
        privacy_consent=True,
    )
    csv_response = client.get(export_url)
    assert b"'=1+1" in csv_response.content


@pytest.mark.django_db
def test_catalog_media_is_served_only_through_signed_publication_aware_url(
    client: Client,
) -> None:
    output = io.BytesIO()
    Image.new("RGB", (4, 4), color="white").save(output, format="PNG")
    media = CatalogMedia.objects.create(
        kind=CatalogMedia.Kind.IMAGE,
        file=SimpleUploadedFile("catalog.png", output.getvalue(), content_type="image/png"),
        alt_text="تصویر آزمایشی",
        is_published=True,
    )
    url = media_url(media.file)

    public = client.get(url)
    optimized = client.get(url + "&format=webp")
    media.is_published = False
    media.save()
    hidden = client.get(url)
    hidden_optimized = client.get(url + "&format=webp")

    assert public.status_code == 200
    assert public["Content-Type"] == "image/png"
    assert b"".join(public.streaming_content).startswith(b"\x89PNG")
    assert optimized.status_code == 200
    assert optimized["Content-Type"] == "image/webp"
    assert optimized.content.startswith(b"RIFF")
    assert hidden.status_code == 400
    assert hidden_optimized.status_code == 400


@pytest.mark.django_db
def test_missing_published_media_does_not_expose_a_broken_url(client: Client) -> None:
    output = io.BytesIO()
    Image.new("RGB", (4, 4), color="white").save(output, format="PNG")
    media = CatalogMedia.objects.create(
        kind=CatalogMedia.Kind.IMAGE,
        file=SimpleUploadedFile("missing.png", output.getvalue(), content_type="image/png"),
        is_published=True,
    )
    media.file.storage.delete(media.file.name)

    assert media_url(media.file) == ""
    assert client.get("/api/v1/catalog/").json()["media"] == []


@pytest.mark.django_db
def test_published_webp_media_is_served_when_mime_database_lacks_webp(client: Client) -> None:
    output = io.BytesIO()
    Image.new("RGB", (4, 4), color="white").save(output, format="WEBP")
    media = CatalogMedia.objects.create(
        kind=CatalogMedia.Kind.IMAGE,
        file=SimpleUploadedFile("catalog.webp", output.getvalue(), content_type="image/webp"),
        is_published=True,
    )

    response = client.get(media_url(media.file))

    assert response.status_code == 200
    assert response["Content-Type"] == "image/webp"
    assert b"".join(response.streaming_content).startswith(b"RIFF")


@pytest.mark.django_db
def test_stale_pdf_is_not_publicly_downloadable(client: Client) -> None:
    item = CatalogMedia.objects.create(
        kind=CatalogMedia.Kind.PDF,
        file=SimpleUploadedFile("catalog.pdf", b"%PDF-1.7\ncontent"),
        is_published=True,
    )
    assert item.file_updated_at is not None
    CompanyProfile.objects.create(**COMPANY)

    response = client.get("/api/v1/catalog/download/")

    assert response.status_code == 400
    assert "download_available" in client.get("/api/v1/catalog/").json()


@pytest.mark.django_db
def test_current_pdf_is_available_with_published_catalog(client: Client) -> None:
    CompanyProfile.objects.create(**COMPANY)
    CatalogMedia.objects.create(
        kind=CatalogMedia.Kind.PDF,
        file=SimpleUploadedFile("catalog.pdf", b"%PDF-1.7\ncontent"),
        is_published=True,
    )

    assert client.get("/api/v1/catalog/").json()["download_available"] is True
    response = client.get("/api/v1/catalog/download/")
    assert response.status_code == 200
    assert response["Content-Type"] == "application/pdf"
    assert b"".join(response.streaming_content).startswith(b"%PDF")

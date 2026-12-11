# ruff: noqa: RUF001 - Persian copy intentionally uses Arabic-script characters.
from __future__ import annotations

import hashlib
import io
import mimetypes
import re
from typing import Any, cast
from urllib.parse import quote

from django.core import signing
from django.core.cache import cache
from django.http import FileResponse, HttpRequest, HttpResponse
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from ninja import Router, Status
from ninja.decorators import decorate_view
from PIL import Image, ImageOps, UnidentifiedImageError

from apps.common.client_ip import client_ip
from apps.common.exceptions import AppError, RateLimitedError

from . import selectors
from .models import (
    CatalogAudience,
    CatalogMedia,
    CatalogSection,
    CatalogSEO,
    CatalogService,
    CompanyProfile,
    PartnershipRequest,
    catalog_content_updated_at,
)
from .qr import public_catalog_qr_asset
from .schemas import (
    CatalogAudienceOut,
    CatalogOut,
    CatalogServiceOut,
    CompanyProfileOut,
    PartnershipRequestIn,
    PartnershipRequestOut,
    PlatformProfileOut,
)

router = Router()
SOURCE_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
CatalogMediaRecord = (
    CatalogAudience | CatalogMedia | CatalogSection | CatalogSEO | CatalogService | CompanyProfile
)
CatalogMediaRecordClass = (
    type[CatalogAudience]
    | type[CatalogMedia]
    | type[CatalogSection]
    | type[CatalogSEO]
    | type[CatalogService]
    | type[CompanyProfile]
)


@router.get("/", response=CatalogOut, operation_id="catalog_overview")
def catalog_overview(request: HttpRequest) -> dict[str, object]:
    return selectors.catalog_payload()


@router.get("/company/", response=CompanyProfileOut | None, operation_id="catalog_company")
def catalog_company(request: HttpRequest) -> dict[str, Any] | None:
    return cast(dict[str, Any] | None, selectors.catalog_payload()["company"])


@router.get("/platform/", response=PlatformProfileOut | None, operation_id="catalog_platform")
def catalog_platform(request: HttpRequest) -> dict[str, Any] | None:
    return cast(dict[str, Any] | None, selectors.catalog_payload()["platform"])


@router.get("/services/", response=list[CatalogServiceOut], operation_id="catalog_services")
def catalog_services(request: HttpRequest) -> list[dict[str, Any]]:
    return cast(list[dict[str, Any]], selectors.catalog_payload()["services"])


@router.get("/audiences/", response=list[CatalogAudienceOut], operation_id="catalog_audiences")
def catalog_audiences(request: HttpRequest) -> list[dict[str, Any]]:
    return cast(list[dict[str, Any]], selectors.catalog_payload()["audiences"])


@router.get("/csrf/", operation_id="catalog_partnership_csrf")
@decorate_view(ensure_csrf_cookie)
def partnership_csrf(request: HttpRequest) -> dict[str, str]:
    return {"message": "ok"}


@router.post(
    "/partnership-requests/",
    response={201: PartnershipRequestOut},
    operation_id="catalog_partnership_request_create",
)
@decorate_view(csrf_protect)
def create_partnership_request(
    request: HttpRequest, payload: PartnershipRequestIn
) -> Status[PartnershipRequestOut]:
    if payload.website:
        raise AppError("درخواست معتبر نیست.")

    remote_addr = client_ip(request)
    throttle_id = hashlib.sha256(remote_addr.encode()).hexdigest()
    throttle_key = f"catalog-partnership:{throttle_id}"
    cache.add(throttle_key, 0, timeout=3600)
    attempts = cache.incr(throttle_key)
    if attempts > 3:
        raise RateLimitedError("تعداد درخواست‌ها زیاد است. کمی بعد دوباره تلاش کنید.")

    source = request.GET.get("source", "").strip()
    if source and not SOURCE_PATTERN.fullmatch(source):
        raise AppError("شناسه کارزار معتبر نیست.")
    PartnershipRequest.objects.create(
        full_name=payload.full_name,
        company_name=payload.company_name,
        phone=payload.phone,
        email=payload.email,
        subject=payload.subject,
        message=payload.message,
        privacy_consent=payload.privacy_consent,
        source_campaign=source,
    )
    return Status(201, PartnershipRequestOut(message="درخواست همکاری شما ثبت شد."))


@router.get("/download/", operation_id="catalog_download")
def catalog_download(request: HttpRequest) -> HttpResponse | FileResponse:
    if not selectors.published_company() and not selectors.published_platform():
        raise AppError("کاتالوگ منتشرشده‌ای در دسترس نیست.")
    item = (
        CatalogMedia.objects.filter(kind=CatalogMedia.Kind.PDF, is_published=True)
        .exclude(file="")
        .order_by("-file_updated_at", "-id")
        .first()
    )
    content_updated = catalog_content_updated_at()
    if (
        item is None
        or item.file_updated_at is None
        or (content_updated is not None and item.file_updated_at < content_updated)
    ):
        raise AppError("نسخهٔ قابل دانلود کاتالوگ در دسترس نیست.")
    return FileResponse(
        item.file.open("rb"),
        as_attachment=True,
        filename=quote("Karfansa-Catalog.pdf"),
        content_type="application/pdf",
    )


@router.get("/qr/", operation_id="catalog_print_qr")
def catalog_print_qr(request: HttpRequest, format: str = "svg") -> HttpResponse:
    try:
        data, content_type, _filename = public_catalog_qr_asset(format)
    except ValueError as exc:
        return HttpResponse(str(exc), status=400, content_type="text/plain")
    response = HttpResponse(data, content_type=content_type)
    response["Cache-Control"] = "public, max-age=3600"
    response["X-Content-Type-Options"] = "nosniff"
    return response


@router.get("/media/", operation_id="catalog_media_file")
def catalog_media_file(request: HttpRequest, token: str) -> HttpResponse | FileResponse:
    try:
        payload = signing.loads(token, salt="catalog.media.v1")
    except signing.BadSignature as exc:
        raise AppError("رسانه در دسترس نیست.") from exc

    media_models: dict[str, CatalogMediaRecordClass] = {
        "companyprofile": CompanyProfile,
        "catalogmedia": CatalogMedia,
        "catalogservice": CatalogService,
        "catalogaudience": CatalogAudience,
        "catalogsection": CatalogSection,
        "catalogseo": CatalogSEO,
    }
    model = media_models.get(payload.get("model"))
    field_name = payload.get("field")
    if model is None or not isinstance(field_name, str):
        raise AppError("رسانه در دسترس نیست.")
    item = model._default_manager.filter(pk=payload.get("pk")).first()
    if item is None:
        raise AppError("رسانه در دسترس نیست.")

    preview = payload.get("preview") is True
    if preview:
        if not request.user.is_authenticated or not request.user.is_staff:
            raise AppError("رسانه در دسترس نیست.")
        if not request.user.has_perm(
            f"catalog.view_{model._meta.model_name}"
        ) and not request.user.has_perm(f"catalog.change_{model._meta.model_name}"):
            raise AppError("رسانه در دسترس نیست.")
    elif not _is_public_media(item):
        raise AppError("رسانه در دسترس نیست.")

    allowed_fields = {
        "companyprofile": {"logo", "secondary_logo", "cover_image"},
        "catalogmedia": {"file"},
        "catalogservice": {"cover_image"},
        "catalogaudience": {"image"},
        "catalogsection": {"image"},
        "catalogseo": {"og_image"},
    }
    model_name = model._meta.model_name or ""
    if field_name not in allowed_fields.get(model_name, set()):
        raise AppError("رسانه در دسترس نیست.")
    media_file = getattr(item, field_name)
    if not media_file:
        raise AppError("رسانه در دسترس نیست.")
    if media_file.name.lower().endswith(".pdf"):
        if not preview or not isinstance(item, CatalogMedia) or item.kind != CatalogMedia.Kind.PDF:
            raise AppError("رسانه در دسترس نیست.")
        response: HttpResponse | FileResponse = FileResponse(
            media_file.open("rb"),
            as_attachment=True,
            filename="catalog-preview.pdf",
            content_type="application/pdf",
        )
        response["Cache-Control"] = "no-store"
        response["X-Content-Type-Options"] = "nosniff"
        return response
    content_type = (
        "image/webp"
        if media_file.name.lower().endswith(".webp")
        else mimetypes.guess_type(media_file.name)[0]
    )
    if content_type not in {"image/jpeg", "image/png", "image/webp", "image/gif"}:
        raise AppError("رسانه در دسترس نیست.")
    if request.GET.get("format") == "webp" and content_type in {"image/jpeg", "image/png"}:
        cache_id = hashlib.sha256(media_file.name.encode()).hexdigest()
        cache_key = f"catalog:webp:{cache_id}:1800"
        data = cache.get(cache_key)
        if data is None:
            try:
                with media_file.open("rb") as source, Image.open(source) as original:
                    picture = ImageOps.exif_transpose(original)
                    picture.thumbnail((1800, 1800), Image.Resampling.LANCZOS)
                    if picture.mode not in {"RGB", "RGBA"}:
                        picture = picture.convert("RGBA" if "A" in picture.getbands() else "RGB")
                    output = io.BytesIO()
                    picture.save(output, format="WEBP", quality=82, method=5)
                    data = output.getvalue()
            except (OSError, UnidentifiedImageError) as exc:
                raise AppError("رسانه در دسترس نیست.") from exc
            cache.set(cache_key, data, timeout=86400)
        response = HttpResponse(data, content_type="image/webp")
        response["X-Content-Type-Options"] = "nosniff"
        response["Cache-Control"] = "no-store"
        return response
    response = FileResponse(media_file.open("rb"), content_type=content_type)
    response["X-Content-Type-Options"] = "nosniff"
    response["Cache-Control"] = "no-store"
    return response


def _is_public_media(item: CatalogMediaRecord) -> bool:
    if isinstance(item, CompanyProfile):
        return selectors.published_company() is not None
    if isinstance(item, CatalogMedia):
        return item.is_published and item.kind != CatalogMedia.Kind.PDF
    if isinstance(item, (CatalogService, CatalogAudience)):
        return item.is_published
    if isinstance(item, CatalogSection):
        return item.is_published and item.is_visible
    if isinstance(item, CatalogSEO):
        return bool(selectors.published_company() or selectors.published_platform())
    return False

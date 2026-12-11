from __future__ import annotations

import io
import re

import qrcode  # type: ignore[import-untyped]
from django.conf import settings
from qrcode.image.svg import SvgPathImage  # type: ignore[import-untyped]

SOURCE_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
PUBLIC_CATALOG_QR_URL = "https://karfansaplus.ir"


def catalog_qr_asset(source: str, image_format: str) -> tuple[bytes, str, str]:
    if not SOURCE_PATTERN.fullmatch(source):
        raise ValueError("شناسه کارزار معتبر نیست.")
    base = getattr(settings, "SEO_SITE_URL", "").rstrip("/")
    if not base:
        raise ValueError("نشانی اصلی سایت تنظیم نشده است.")
    url = f"{base}/catalog?source={source}"
    return _render_qr_asset(url, image_format)


def public_catalog_qr_asset(image_format: str) -> tuple[bytes, str, str]:
    return _render_qr_asset(PUBLIC_CATALOG_QR_URL, image_format)


def _render_qr_asset(url: str, image_format: str) -> tuple[bytes, str, str]:
    if image_format not in {"svg", "png"}:
        raise ValueError("قالب کد QR پشتیبانی نمی‌شود.")
    qr = qrcode.QRCode(box_size=8, border=4, error_correction=qrcode.constants.ERROR_CORRECT_M)
    qr.add_data(url)
    qr.make(fit=True)
    output = io.BytesIO()
    if image_format == "svg":
        qr.make_image(image_factory=SvgPathImage).save(output)
        return output.getvalue(), "image/svg+xml", "karfansa-catalog.svg"
    qr.make_image(fill_color="#142b43", back_color="white").save(output, format="PNG")
    return output.getvalue(), "image/png", "karfansa-catalog.png"

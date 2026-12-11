from __future__ import annotations

from pathlib import Path
from urllib.parse import urlparse
from uuid import uuid4

from django.core.exceptions import ValidationError
from django.core.files import File
from django.utils import timezone

from apps.advertising.validators import validate_safe_destination_url
from apps.common.image_validation import validate_staff_image

MAX_CATALOG_FILE_BYTES = 20 * 1024 * 1024
ALLOWED_CATALOG_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".pdf"}


def catalog_upload_to(instance: object, filename: str) -> str:
    extension = Path(filename).suffix.lower()
    if extension not in ALLOWED_CATALOG_EXTENSIONS:
        extension = ".bin"
    kind = getattr(instance, "kind", "file")
    return f"catalog/{kind}/{timezone.now():%Y/%m}/{uuid4().hex}{extension}"


def validate_catalog_file(value: File[bytes]) -> None:
    if getattr(value, "_committed", False):
        return
    extension = Path(value.name or "").suffix.lower()
    if extension not in ALLOWED_CATALOG_EXTENSIONS:
        raise ValidationError("فقط تصویرهای مجاز یا فایل PDF قابل بارگذاری هستند.")
    if value.size > MAX_CATALOG_FILE_BYTES:
        raise ValidationError("حجم فایل باید حداکثر بیست مگابایت باشد.")
    if extension == ".pdf":
        upload = getattr(value, "file", value)
        position = upload.tell()
        try:
            upload.seek(0)
            if upload.read(5) != b"%PDF-":
                raise ValidationError("محتوای فایل با قالب PDF مطابقت ندارد.")
        finally:
            upload.seek(position)
    else:
        validate_staff_image(value)


def validate_external_https_url(value: str) -> None:
    validate_safe_destination_url(value)
    if value:
        parsed = urlparse(value.strip())
        if parsed.scheme and parsed.scheme.lower() != "https":
            raise ValidationError("برای پیوند بیرونی فقط نشانی HTTPS مجاز است.")

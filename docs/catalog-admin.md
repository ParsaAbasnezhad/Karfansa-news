# Karfansa Catalog

The catalog is part of the existing Django project. It is served at `/catalog`,
uses the configured `SEO_SITE_URL` for its canonical address,
and stores editorial content in the `catalog` app. No company or platform
profile is seeded or automatically published.

## Publishing content

1. Apply the additive migration with `python manage.py migrate`.
2. Sign in at `/admin` using an account with the catalog model permissions.
3. Add the singleton **اطلاعات شرکت** and **معرفی پلتفرم کارفنسا** profiles.
   Complete the required fields shown in each publication check before enabling
   publication. The platform URL defaults to `https://karfansa.ir`.
4. Add services, audiences, sections and media. Set ordering and publication
   explicitly. Section layouts are predefined; section content is plain text.
5. Add social links and SEO values as needed. Unpublished items are omitted
   from public API responses.
6. Use **پیش‌نمایش محتوا** on the company profile to view drafts. The preview
   requires staff permissions for all catalog resources and is not indexable.

Files are validated server-side. Images are limited by the shared image
validator; catalog media and PDFs are limited to 20 MiB and receive randomized
storage names. Public media URLs are signed and checked against publication
state. The production Nginx route blocks direct access to `/media/catalog/`.

## PDF and QR

The approved catalog can be printed or saved as PDF from `/catalog`. To provide
a downloadable PDF, upload that print-ready file as **رسانه کاتالوگ**, choose
**پیوست PDF**, and publish it. The download endpoint only serves the latest
published PDF when its upload time is at least as recent as the published
catalog content; content changes make the old PDF unavailable until replaced.

The QR displayed in the public catalog and print view points directly to
`https://karfansaplus.ir`. Download it as SVG from `/api/v1/catalog/qr/` or
as PNG from `/api/v1/catalog/qr/?format=png`.

Authorized staff can download exhibition QR assets in SVG or PNG from the
company profile. Their destination is built from `SEO_SITE_URL` and includes
the validated `source=exhibition` campaign parameter.

## Public routes

- `/catalog` — responsive public catalog.
- `/api/v1/catalog/` — approved catalog overview.
- `/api/v1/catalog/company/`, `/platform/`, `/services/`, `/audiences/` —
  published catalog resources.
- `/api/v1/catalog/partnership-requests/` — CSRF-protected, rate-limited form.
- `/api/v1/catalog/download/` — current approved PDF, when available.

Partnership requests, including contact details and internal notes, are only
available to authorized staff in Django Admin. The CSV export is permission
checked and protects spreadsheet formula cells.

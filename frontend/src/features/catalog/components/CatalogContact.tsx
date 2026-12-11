import { useMemo, useState, type FormEvent } from "react";

import { LOGO } from "@/components/layout/logo";
import { sanitizePlainText } from "@/lib/safe-text-utils";
import { submitPartnershipRequest } from "../api";
import type { CatalogContent, CatalogSection, PartnershipRequest } from "../types";
import { mediaSrc } from "../media";

const EMPTY: PartnershipRequest = {
  full_name: "", company_name: "", phone: "", email: "", subject: "",
  message: "", privacy_consent: false, website: "",
};

export function CatalogContact({ section, catalog }: { section: CatalogSection; catalog: CatalogContent }) {
  const [values, setValues] = useState<PartnershipRequest>(EMPTY);
  const [submitting, setSubmitting] = useState(false);
  const [feedback, setFeedback] = useState("");
  const [error, setError] = useState("");
  const source = useMemo(() => {
    const value = new URLSearchParams(typeof window === "undefined" ? "" : window.location.search).get("source") || "";
    return /^[A-Za-z0-9_-]{1,64}$/.test(value) ? value : "";
  }, []);
  const company = catalog.company;
  const title = sanitizePlainText(section.title || "گفت‌وگو را آغاز کنیم");
  const shareUrl = catalog.seo?.canonical_url || (typeof window === "undefined" ? "" : window.location.href);

  async function share() {
    try {
      if (navigator.share) {
        await navigator.share({ title, url: shareUrl });
        return;
      }
      await navigator.clipboard.writeText(shareUrl);
      setFeedback("پیوند کاتالوگ کپی شد.");
    } catch {
      setFeedback("اشتراک‌گذاری انجام نشد.");
    }
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSubmitting(true);
    setError("");
    setFeedback("");
    try {
      const response = await submitPartnershipRequest(values, source);
      setFeedback(response.message);
      setValues(EMPTY);
    } catch {
      setError("ثبت درخواست انجام نشد. لطفاً اطلاعات را بررسی و دوباره تلاش کنید.");
    } finally {
      setSubmitting(false);
    }
  }

  return <section className="catalog-section catalog-contact" id="catalog-contact">
    <div className="catalog-heading">
      <span className="catalog-index">۰۶ / ارتباط</span>
      <div><h2>{title}</h2>
        {section.subtitle ? <p>{sanitizePlainText(section.subtitle)}</p> : null}
      </div>
    </div>
    {section.body ? <p className="catalog-contact-intro">{sanitizePlainText(section.body)}</p> : null}
    <div className="catalog-contact-layout">
      <div className="catalog-contact-info">
        <div className="catalog-contact-mark">
          <img src={mediaSrc(company?.logo || LOGO)} alt="" width={48} height={48} loading="lazy"
            onError={(event) => { event.currentTarget.src = LOGO; }} />
          <span>{sanitizePlainText(company?.official_name || catalog.platform?.name || "کارفنسا")}</span>
        </div>
        {(company?.website_url || company?.platform_website_url || company?.email || company?.phone_numbers || company?.office_address || company?.social_links.length) ? (
          <address className="catalog-address">
            {company.website_url ? <a href={company.website_url} target="_blank" rel="noopener noreferrer">وب‌سایت رسمی <span aria-hidden="true">↗</span></a> : null}
            {company.platform_website_url ? <a href={company.platform_website_url} target="_blank" rel="noopener noreferrer">وب‌سایت پلتفرم <span aria-hidden="true">↗</span></a> : null}
            {company.email ? <a href={"mailto:" + company.email} dir="ltr">{company.email}</a> : null}
            {company.phone_numbers ? <p dir="ltr">{sanitizePlainText(company.phone_numbers)}</p> : null}
            {company.office_address ? <p>{sanitizePlainText(company.office_address)}</p> : null}
            {company.social_links.map((link) => <a key={link.url} href={link.url} target="_blank" rel="noopener noreferrer">
              {sanitizePlainText(link.title)} <span aria-hidden="true">↗</span></a>)}
          </address>
        ) : null}
        <div className="catalog-contact-tools">
          <div className="catalog-qr">
            <img src="/api/v1/catalog/qr/?v=karfansaplus" alt="کد QR کاتالوگ کارفنسا" width={100} height={100} loading="lazy" />
            <p>نسخه دیجیتال کاتالوگ<br /><small>اسکن کنید و به اشتراک بگذارید</small></p>
          </div>
          <div className="catalog-contact-links">
            <button type="button" onClick={() => void share()}>اشتراک‌گذاری <span aria-hidden="true">↗</span></button>
            {catalog.download_available ? <a href="/api/v1/catalog/download/">دریافت PDF <span aria-hidden="true">↓</span></a> : null}
            <button type="button" onClick={() => window.print()}>چاپ / ذخیره PDF <span aria-hidden="true">↓</span></button>
          </div>
        </div>
      </div>
      <form className="catalog-form" onSubmit={(event) => void submit(event)}>
        <h3>درخواست همکاری</h3>
        <p>برای شروع گفت‌وگو، پیام خود را ارسال کنید.</p>
        <div className="catalog-form-row">
          <label>نام و نام خانوادگی
            <input autoComplete="name" required maxLength={120} value={values.full_name}
              onChange={(event) => setValues({ ...values, full_name: event.target.value })} />
          </label>
          <label>نام شرکت <small>اختیاری</small>
            <input autoComplete="organization" maxLength={200} value={values.company_name}
              onChange={(event) => setValues({ ...values, company_name: event.target.value })} />
          </label>
        </div>
        <div className="catalog-form-row">
          <label>شماره تماس
            <input type="tel" autoComplete="tel" required maxLength={24} value={values.phone}
              onChange={(event) => setValues({ ...values, phone: event.target.value })} />
          </label>
          <label>رایانامه <small>اختیاری</small>
            <input type="email" autoComplete="email" maxLength={254} value={values.email}
              onChange={(event) => setValues({ ...values, email: event.target.value })} />
          </label>
        </div>
        <label>موضوع همکاری
          <input required maxLength={160} value={values.subject}
            onChange={(event) => setValues({ ...values, subject: event.target.value })} />
        </label>
        <label>پیام
          <textarea required minLength={10} maxLength={3000} rows={4} value={values.message}
            onChange={(event) => setValues({ ...values, message: event.target.value })} />
        </label>
        <label className="catalog-honeypot" aria-hidden="true">وب‌سایت
          <input tabIndex={-1} autoComplete="off" value={values.website}
            onChange={(event) => setValues({ ...values, website: event.target.value })} />
        </label>
        <label className="catalog-consent">
          <input type="checkbox" required checked={values.privacy_consent}
            onChange={(event) => setValues({ ...values, privacy_consent: event.target.checked })} />
          <span>با استفاده از اطلاعاتم برای پیگیری این درخواست موافقم.</span>
        </label>
        {error ? <p className="catalog-form-error" role="alert">{error}</p> : null}
        {feedback ? <p className="catalog-form-success" role="status">{feedback}</p> : null}
        <button className="catalog-button" type="submit" disabled={submitting}>
          {submitting ? "در حال ثبت…" : "ثبت درخواست همکاری"} <span aria-hidden="true">←</span>
        </button>
      </form>
    </div>
    <div className="catalog-print-qr">
      <img src="/api/v1/catalog/qr/?v=karfansaplus" alt="کد QR کاتالوگ کارفنسا" width={100} height={100} />
    </div>
  </section>;
}

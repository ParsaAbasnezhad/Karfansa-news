import { useEffect, useMemo, useState, type ReactNode } from "react";
import { useQuery } from "@tanstack/react-query";

import { LOGO } from "@/components/layout/logo";
import { usePageMeta } from "@/hooks/use-page-meta";
import { sanitizePlainText } from "@/lib/safe-text-utils";
import { fetchCatalog } from "./api";
import { CatalogContact } from "./components/CatalogContact";
import { CatalogIcon, ServiceDetail } from "./components/ServiceDetail";
import { MediaLightbox } from "./components/MediaLightbox";
import { useCatalogTheme } from "./hooks/useCatalogTheme";
import { useReveal } from "./hooks/useReveal";
import { mediaSrc } from "./media";
import type {
  CatalogAudience,
  CatalogContent,
  CatalogMedia,
  CatalogPlatform,
  CatalogSection,
  CatalogService,
} from "./types";
import "./catalog.css";

type SectionType = CatalogSection["section_type"];
const SECTION_ORDER: SectionType[] = [
  "hero", "about", "services", "audiences", "benefits", "workflow", "platform", "contact",
];

function clean(value: string | undefined): string {
  return sanitizePlainText((value || "").replace(/\*\*/g, "").trim());
}

function Copy({ value, className }: { value?: string | undefined; className?: string }) {
  if (!value?.trim()) return null;
  return (
    <div className={className ? "catalog-copy " + className : "catalog-copy"}>
      {value.split(/\r?\n\s*\r?\n/).filter(Boolean).map((paragraph, index) => (
        <p key={index}>{clean(paragraph)}</p>
      ))}
    </div>
  );
}

function Reveal({ children, className = "" }: { children: ReactNode; className?: string }) {
  const ref = useReveal<HTMLDivElement>();
  return <div ref={ref} className={"catalog-reveal " + className}>{children}</div>;
}

function Heading({ label, title, subtitle }: { label: string; title: string; subtitle?: string }) {
  return (
    <div className="catalog-heading">
      <span className="catalog-index">{label}</span>
      <div>
        <h2>{clean(title)}</h2>
        {subtitle ? <p>{clean(subtitle)}</p> : null}
      </div>
    </div>
  );
}

function defaultSection(type: SectionType): CatalogSection {
  return { id: -SECTION_ORDER.indexOf(type) - 1, identifier: type, section_type: type,
    title: "", subtitle: "", body: "", image: "", sort_order: 0 };
}

function orderedSections(catalog: CatalogContent): CatalogSection[] {
  const sections = [...catalog.sections];
  const has = (type: SectionType) => sections.some((section) => section.section_type === type);
  if (!has("hero") && (catalog.company || catalog.platform)) sections.push(defaultSection("hero"));
  if (!has("about") && catalog.company) sections.push(defaultSection("about"));
  if (!has("services") && catalog.services.length) sections.push(defaultSection("services"));
  if (!has("audiences") && catalog.audiences.length) sections.push(defaultSection("audiences"));
  if (!has("platform") && catalog.platform) sections.push(defaultSection("platform"));
  if (!has("contact")) sections.push(defaultSection("contact"));
  return sections.sort((a, b) =>
    SECTION_ORDER.indexOf(a.section_type) - SECTION_ORDER.indexOf(b.section_type) ||
    a.sort_order - b.sort_order || a.id - b.id
  );
}

function useOrganizationJsonLd(catalog?: CatalogContent) {
  useEffect(() => {
    const company = catalog?.company;
    const platform = catalog?.platform;
    if (!catalog?.is_available || (!company && !platform)) return;
    const data: Record<string, unknown> = {
      "@context": "https://schema.org",
      "@type": "Organization",
      name: company?.official_name || company?.english_name || platform?.name,
    };
    if (company?.english_name && company.official_name) data.alternateName = company.english_name;
    if (company?.website_url || platform?.platform_url) data.url = company?.website_url || platform?.platform_url;
    if (company?.logo) data.logo = company.logo;
    if (company?.email) data.email = company.email;
    if (company?.phone_numbers) data.telephone = company.phone_numbers.split(/[\n,،]/)[0]?.trim();
    if (company?.office_address) data.address = { "@type": "PostalAddress", streetAddress: company.office_address };
    if (company?.social_links.length) data.sameAs = company.social_links.map((link) => link.url);
    if (company?.short_intro || platform?.introduction) data.description = company?.short_intro || platform?.introduction;
    const script = document.createElement("script");
    script.id = "catalog-org-jsonld";
    script.type = "application/ld+json";
    script.textContent = JSON.stringify(data);
    document.head.appendChild(script);
    return () => script.remove();
  }, [catalog]);
}

function BrandIntro({ section, catalog, toggleTheme, theme }: {
  section: CatalogSection; catalog: CatalogContent; toggleTheme: () => void; theme: string;
}) {
  const { company, platform } = catalog;
  const [imageFailed, setImageFailed] = useState(false);
  const brand = clean(company?.official_name || platform?.name || "کارفنسا");
  const primaryUrl = platform?.primary_cta_url || platform?.platform_url || company?.website_url;
  const intro = company?.short_intro || section.body.split(/\r?\n\s*\r?\n/)[0] || platform?.introduction;
  return (
    <section className="catalog-intro" id="catalog-home" aria-labelledby="catalog-title">
      <div className="catalog-intro-copy">
        <div className="catalog-brandline">
          <img src={mediaSrc(company?.logo || LOGO)} alt="" width={56} height={56} fetchPriority="high"
            onError={(event) => { event.currentTarget.src = LOGO; }} />
          <span>{brand}</span>
          {company?.english_name ? <small dir="ltr">{clean(company.english_name)}</small> : null}
        </div>
        <div className="catalog-intro-main">
          <span className="catalog-index">معرفی سازمانی / ۰۱</span>
          <h1 id="catalog-title">{brand}</h1>
          {(company?.slogan || section.title) ? <p className="catalog-slogan">{clean(company?.slogan || section.title)}</p> : null}
          {intro ? <p className="catalog-intro-text">{clean(intro)}</p> : null}
          <div className="catalog-intro-actions">
            {primaryUrl ? (
              <a className="catalog-button" href={primaryUrl} target="_blank" rel="noopener noreferrer">
                {clean(platform?.primary_cta_label || "مشاهده کارفنسا")} <span aria-hidden="true">↗</span>
              </a>
            ) : <a className="catalog-button" href="#catalog-services">آشنایی با خدمات <span aria-hidden="true">←</span></a>}
            <a className="catalog-inline-link" href="#catalog-contact">ارتباط و همکاری <span aria-hidden="true">←</span></a>
          </div>
        </div>
        <button type="button" className="catalog-theme" onClick={toggleTheme}
          aria-label={theme === "dark" ? "فعال‌سازی حالت روشن" : "فعال‌سازی حالت تیره"}>
          {theme === "dark" ? "حالت روشن" : "حالت تیره"}
        </button>
      </div>
      <div className={"catalog-intro-art" + (section.image && !imageFailed ? " has-image" : "")} aria-hidden="true">
        {section.image && !imageFailed ? <img src={mediaSrc(section.image)} alt="" width={600} height={480}
          fetchPriority="high" onError={() => setImageFailed(true)} /> : null}
        <svg viewBox="0 0 480 360" preserveAspectRatio="xMidYMid meet">
          <path d="M24 291C116 267 136 127 239 160S355 278 456 67" />
          <path d="M46 92C146 152 198 27 282 80S387 241 452 210" />
          <path d="M76 320L240 159 452 209M46 92L282 80 456 67" />
          <circle cx="46" cy="92" r="5"/><circle cx="240" cy="159" r="6"/>
          <circle cx="282" cy="80" r="5"/><circle cx="452" cy="209" r="5"/>
          <circle cx="456" cy="67" r="4"/>
        </svg>
        <span className="catalog-art-caption">KARFANSA <i /> DIGITAL CATALOG</span>
      </div>
    </section>
  );
}

function About({ section, catalog, onOpenLightbox }: {
  section: CatalogSection; catalog: CatalogContent;
  onOpenLightbox: (items: CatalogMedia[], index: number) => void;
}) {
  const { company } = catalog;
  const [imageFailed, setImageFailed] = useState(false);
  const gallery = catalog.media.filter((media) => media.kind === "corporate" || media.kind === "image");
  const image = section.image || company?.cover_image || gallery[0]?.file;
  const body = section.body || company?.description;
  const paragraphs = (body || "").split(/\r?\n\s*\r?\n/).filter(Boolean);
  if (!body && !company?.mission && !company?.vision && !company?.values && !company?.manager_name) return null;
  return (
    <section className="catalog-section" id="catalog-about">
      <Reveal>
        <Heading label="۰۲ / درباره" title={section.title || "درباره کارفنسا"} subtitle={section.subtitle} />
        <div className={"catalog-about-layout" + (image && !imageFailed ? "" : " has-no-image")}>
          <div className="catalog-about-copy">
            <Copy value={paragraphs.slice(0, 2).join("\n\n")} />
            {paragraphs.length > 2 ? <details className="catalog-more catalog-about-more">
              <summary>ادامه درباره شرکت</summary>
              <Copy value={paragraphs.slice(2).join("\n\n")} />
            </details> : null}
            {(company?.mission || company?.vision || company?.values) ? (
              <div className="catalog-principles">
                {company.mission ? <div><h3>مأموریت</h3><Copy value={company.mission} /></div> : null}
                {company.vision ? <div><h3>چشم‌انداز</h3><Copy value={company.vision} /></div> : null}
                {company.values ? <div><h3>ارزش‌ها</h3><Copy value={company.values} /></div> : null}
              </div>
            ) : null}
          </div>
          {image && !imageFailed ? <figure className="catalog-about-image">
            <img src={mediaSrc(image)}
              alt={gallery[0]?.file === image ? clean(gallery[0].alt_text) : ""}
              width={640} height={480} loading="lazy" decoding="async"
              onError={() => setImageFailed(true)} />
            {gallery[0]?.file === image && gallery[0].caption ? <figcaption>{clean(gallery[0].caption)}</figcaption> : null}
          </figure> : null}
        </div>
        {company?.manager_name ? (
          <div className="catalog-manager">
            <span className="catalog-index">مدیریت</span>
            <div><h3>{clean(company.manager_name)}</h3>
              {company.manager_title ? <p>{clean(company.manager_title)}</p> : null}
              <Copy value={company.manager_bio} />
            </div>
          </div>
        ) : null}
        {(company?.establishment_year || company?.registration_number || company?.national_identifier) ? (
          <dl className="catalog-company-details">
            {company.establishment_year ? <div><dt>سال تأسیس</dt><dd>{company.establishment_year}</dd></div> : null}
            {company.registration_number ? <div><dt>شماره ثبت</dt><dd>{clean(company.registration_number)}</dd></div> : null}
            {company.national_identifier ? <div><dt>شناسه ملی</dt><dd>{clean(company.national_identifier)}</dd></div> : null}
          </dl>
        ) : null}
        {gallery.length > 1 ? <div className="catalog-gallery">
          {gallery.slice(1).map((item, index) => (
            <figure key={item.id}>
              <button type="button" onClick={() => onOpenLightbox(gallery, index + 1)} aria-label={"نمایش " + clean(item.alt_text || item.caption)}>
                <img src={mediaSrc(item.file)} alt={clean(item.alt_text)} width={280} height={190} loading="lazy" decoding="async" />
              </button>
              {item.caption ? <figcaption>{clean(item.caption)}</figcaption> : null}
            </figure>
          ))}
        </div> : null}
      </Reveal>
    </section>
  );
}

function Services({ section, services, onOpenService }: {
  section: CatalogSection; services: CatalogService[]; onOpenService: (service: CatalogService) => void;
}) {
  const [imageFailed, setImageFailed] = useState(false);
  if (!services.length) return null;
  return (
    <section className="catalog-section" id="catalog-services">
      <Reveal>
        <Heading label="۰۳ / خدمات" title={section.title || "خدمات کارفنسا"} subtitle={section.subtitle} />
        <div className="catalog-services-intro">
          <p>{clean(section.body.split(/\r?\n\s*\r?\n/)[0] || "")}</p>
          {section.image && !imageFailed ? <img src={mediaSrc(section.image)} alt="" width={360} height={200}
            loading="lazy" decoding="async" onError={() => setImageFailed(true)} /> : null}
        </div>
        <div className="catalog-service-list">
          {services.map((service, index) => (
            <article className={"catalog-service" + (service.is_featured ? " is-featured" : "")} key={service.id}>
              <div className="catalog-service-sign">
                {service.cover_image ? <img src={mediaSrc(service.cover_image)} alt="" width={120} height={100} loading="lazy" decoding="async" />
                  : <CatalogIcon name={service.icon} />}
              </div>
              <div className="catalog-service-content">
                <span className="catalog-index">{String(index + 1).padStart(2, "0")}</span>
                <h3>{clean(service.title)}</h3>
                {service.short_description ? <p>{clean(service.short_description)}</p> : null}
              </div>
              <div className="catalog-service-actions">
                {(service.description || service.gallery.length) ? (
                  <button type="button" onClick={() => onOpenService(service)} aria-label={"جزئیات " + clean(service.title)}>
                    جزئیات <span aria-hidden="true">←</span>
                  </button>
                ) : null}
                {service.platform_url ? <a href={service.platform_url} target="_blank" rel="noopener noreferrer">لینک مرتبط ↗</a> : null}
              </div>
            </article>
          ))}
        </div>
        {section.body.includes("**") ? <details className="catalog-more">
          <summary>شرح کامل خدمات</summary><Copy value={section.body} />
        </details> : null}
      </Reveal>
    </section>
  );
}

function Audiences({ section, audiences }: { section: CatalogSection; audiences: CatalogAudience[] }) {
  if (!audiences.length) return null;
  return <section className="catalog-section">
    <Reveal>
      <Heading label="۰۴ / مخاطبان" title={section.title || "مخاطبان کارفنسا"} subtitle={section.subtitle} />
      <Copy value={section.body} />
      <div className="catalog-audience-list">
        {audiences.map((audience) => <article key={audience.id}>
          {audience.image ? <img src={mediaSrc(audience.image)} alt="" width={100} height={100} loading="lazy" decoding="async" />
            : <CatalogIcon name={audience.icon} />}
          <div><h3>{clean(audience.title)}</h3><Copy value={audience.description} /><Copy value={audience.benefits} /></div>
        </article>)}
      </div>
    </Reveal>
  </section>;
}

function Benefits({ section }: { section: CatalogSection }) {
  const [imageFailed, setImageFailed] = useState(false);
  const paragraphs = section.body.split(/\r?\n\s*\r?\n/).filter(Boolean);
  const items: { title: string; body: string }[] = [];
  const lead: string[] = [];
  const closing: string[] = [];
  let seenItem = false;
  for (const paragraph of paragraphs) {
    const lines = paragraph.split(/\r?\n/);
    const match = lines[0]?.match(/^\*\*([۰-۹0-9]+[.،]\s*.+?)\*\*$/);
    if (match) {
      items.push({ title: clean(match[1]), body: clean(lines.slice(1).join(" ")) });
      seenItem = true;
    } else if (seenItem) closing.push(paragraph);
    else lead.push(paragraph);
  }
  if (!section.body && !section.image) return null;
  return <section className="catalog-section catalog-benefits" id="catalog-benefits">
    <Reveal>
      <Heading label="۰۴ / ارزش" title={section.title || "ارزش پیشنهادی"} subtitle={section.subtitle} />
      <div className="catalog-benefits-lead">
        <Copy value={lead.join("\n\n")} />
        {section.image && !imageFailed ? <img src={mediaSrc(section.image)} alt="" width={420} height={260}
          loading="lazy" decoding="async" onError={() => setImageFailed(true)} /> : null}
      </div>
      {items.length ? <div className="catalog-benefits-grid">
        {items.map((item, index) => <article key={index}>
          <span className="catalog-index">{String(index + 1).padStart(2, "0")}</span>
          <h3>{item.title.replace(/^[۰-۹0-9]+[.،]\s*/, "")}</h3>
          <p>{item.body}</p>
        </article>)}
      </div> : null}
      {closing.length ? <p className="catalog-benefits-closing">{clean(closing.join(" "))}</p> : null}
    </Reveal>
  </section>;
}

function Workflow({ section }: { section: CatalogSection }) {
  if (!section.body.trim()) return null;
  return <section className="catalog-section">
    <Reveal>
      <Heading label="۰۴ / مسیر" title={section.title || "مسیر همکاری"} subtitle={section.subtitle} />
      <ol className="catalog-workflow">
        {section.body.split(/\r?\n/).filter(Boolean).map((step, index) =>
          <li key={index}><span className="catalog-index">{String(index + 1).padStart(2, "0")}</span>{clean(step)}</li>)}
      </ol>
    </Reveal>
  </section>;
}

function Platform({ section, platform, onOpenLightbox }: {
  section: CatalogSection; platform: CatalogPlatform;
  onOpenLightbox: (items: CatalogMedia[], index: number) => void;
}) {
  const capabilities = platform.capabilities.split(/\r?\n/).map((item) => clean(item.replace(/^[-•]\s*/, ""))).filter(Boolean);
  const primaryUrl = platform.primary_cta_url || platform.platform_url;
  return <section className="catalog-section catalog-platform" id="catalog-platform">
    <Reveal>
      <Heading label="۰۵ / پلتفرم" title={section.title || platform.name} subtitle={section.subtitle || platform.introduction} />
      <div className="catalog-platform-layout">
        <div className="catalog-platform-copy">
          <Copy value={section.body || platform.description} />
          <div className="catalog-platform-actions">
            {primaryUrl ? <a className="catalog-button" href={primaryUrl} target="_blank" rel="noopener noreferrer">
              {clean(platform.primary_cta_label || "مشاهده پلتفرم")} <span aria-hidden="true">↗</span></a> : null}
            {platform.secondary_cta_label && platform.secondary_cta_url ? (
              <a className="catalog-inline-link" href={platform.secondary_cta_url} target="_blank" rel="noopener noreferrer">
                {clean(platform.secondary_cta_label)} ↗</a>) : null}
          </div>
        </div>
        <div className="catalog-platform-panel">
          {platform.screenshots.length ? <div className="catalog-screenshots">
            {platform.screenshots.map((item, index) => (
              <button type="button" key={item.id} onClick={() => onOpenLightbox(platform.screenshots, index)}
                aria-label={"نمایش تصویر " + (index + 1)}>
                <img src={mediaSrc(item.file)} alt={clean(item.alt_text)} width={500} height={320} loading="lazy" decoding="async" />
              </button>
            ))}
          </div> : <div className="catalog-platform-symbol" aria-hidden="true">
            <span>K</span><svg viewBox="0 0 320 170"><path d="M2 140L91 76 173 110 266 30 318 68"/><circle cx="91" cy="76" r="4"/><circle cx="173" cy="110" r="4"/><circle cx="266" cy="30" r="4"/></svg>
          </div>}
          {capabilities.length ? <>
            <p className="catalog-panel-label">قابلیت‌های منتشرشده</p>
            <ul className="catalog-capabilities">
              {capabilities.slice(0, 6).map((item, index) => <li key={index}>{item}</li>)}
            </ul>
            {capabilities.length > 6 ? <details className="catalog-more catalog-platform-more">
              <summary>همه قابلیت‌ها</summary>
              <ul className="catalog-capabilities">
                {capabilities.slice(6).map((item, index) => <li key={index}>{item}</li>)}
              </ul>
            </details> : null}
          </> : null}
        </div>
      </div>
    </Reveal>
  </section>;
}

export function CatalogPage() {
  const catalogQuery = useQuery({ queryKey: ["catalog"], queryFn: ({ signal }) => fetchCatalog(signal) });
  const [activeService, setActiveService] = useState<CatalogService | null>(null);
  const [lightbox, setLightbox] = useState<{ items: CatalogMedia[]; index: number } | null>(null);
  const { theme, toggleTheme } = useCatalogTheme();
  const catalog = catalogQuery.data;
  const sections = useMemo(() => catalog?.is_available ? orderedSections(catalog) : [], [catalog]);
  const title = catalog?.seo?.meta_title || catalog?.company?.official_name || catalog?.platform?.name || "کاتالوگ کارفنسا";
  usePageMeta(title, catalog?.seo?.meta_description || catalog?.company?.short_intro || catalog?.platform?.introduction, {
    image: catalog?.seo?.og_image || catalog?.company?.cover_image,
    canonicalUrl: catalog?.seo?.canonical_url || undefined,
    allowExternalCanonical: true,
    siteName: catalog?.company?.official_name || catalog?.platform?.name || "کارفنسا",
    socialDescription: catalog?.seo?.social_description || undefined,
    robots: catalog?.is_available
      ? catalog.seo?.robots === "noindex,nofollow" ? "noindex,nofollow"
        : catalog.seo?.robots === "noindex,follow" ? "noindex,follow" : "index,follow"
      : "noindex,follow",
  });
  useOrganizationJsonLd(catalog);
  if (catalogQuery.isPending) return <main className="catalog catalog-state" dir="rtl" data-theme={theme} aria-busy="true">
    <img src={LOGO} alt="" width={56} height={56} /><p role="status">در حال بارگذاری کاتالوگ…</p>
  </main>;
  if (catalogQuery.isError || !catalog) return <main className="catalog catalog-state" dir="rtl" data-theme={theme}>
    <p role="alert">بارگذاری کاتالوگ انجام نشد.</p>
    <button className="catalog-button" type="button" onClick={() => void catalogQuery.refetch()}>تلاش دوباره</button>
  </main>;
  if (!catalog.is_available) return <main className="catalog catalog-state" dir="rtl" data-theme={theme}>
    <img src={LOGO} alt="" width={64} height={64} />
    <h1>کاتالوگ در حال آماده‌سازی است</h1>
    <p>اطلاعات پس از تأیید و انتشار در دسترس خواهد بود.</p>
  </main>;
  return <main className="catalog" dir="rtl" data-theme={theme}>
    <a className="catalog-skip" href="#catalog-home">رفتن به محتوای کاتالوگ</a>
    <div className="catalog-page">
      {sections.map((section) => {
        switch (section.section_type) {
          case "hero": return <BrandIntro key={section.id} section={section} catalog={catalog} theme={theme} toggleTheme={toggleTheme} />;
          case "about": return <About key={section.id} section={section} catalog={catalog}
            onOpenLightbox={(items, index) => setLightbox({ items, index })} />;
          case "services": return <Services key={section.id} section={section} services={catalog.services} onOpenService={setActiveService} />;
          case "audiences": return <Audiences key={section.id} section={section} audiences={catalog.audiences} />;
          case "benefits": return <Benefits key={section.id} section={section} />;
          case "workflow": return <Workflow key={section.id} section={section} />;
          case "platform": return catalog.platform ? <Platform key={section.id} section={section} platform={catalog.platform}
            onOpenLightbox={(items, index) => setLightbox({ items, index })} /> : null;
          case "contact": return <CatalogContact key={section.id} section={section} catalog={catalog} />;
        }
      })}
    </div>
    {activeService ? <ServiceDetail service={activeService} onClose={() => setActiveService(null)}
      onOpenGallery={(index) => setLightbox({ items: activeService.gallery, index })} /> : null}
    {lightbox ? <MediaLightbox items={lightbox.items} index={lightbox.index}
      onClose={() => setLightbox(null)} onChange={(index) => setLightbox({ ...lightbox, index })} /> : null}
  </main>;
}

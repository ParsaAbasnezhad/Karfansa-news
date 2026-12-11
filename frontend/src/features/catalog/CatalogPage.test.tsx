import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { createElement } from "react";
import { renderToString } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { CatalogPage } from "./CatalogPage";
import type { CatalogContent } from "./types";

const EMPTY_CATALOG: CatalogContent = {
  is_available: false,
  download_available: false,
  company: null,
  platform: null,
  services: [],
  audiences: [],
  sections: [],
  media: [],
  seo: null,
};

function renderCatalog(content: CatalogContent): string {
  Object.defineProperty(globalThis, "window", {
    configurable: true,
    value: { location: { search: "" } },
  });
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false, staleTime: Infinity } },
  });
  queryClient.setQueryData(["catalog"], content);
  return renderToString(
    createElement(QueryClientProvider, { client: queryClient }, createElement(CatalogPage)),
  );
}

describe("CatalogPage", () => {
  it("shows a clear unpublished state without inventing corporate information", () => {
    const markup = renderCatalog(EMPTY_CATALOG);

    expect(markup).toContain("کاتالوگ در حال آماده‌سازی است");
    expect(markup).not.toContain("تعداد کاربران");
    expect(markup).not.toContain("آمار");
  });

  it("renders approved content as a standalone brochure without navigation chrome", () => {
    const markup = renderCatalog({
      ...EMPTY_CATALOG,
      is_available: true,
      company: {
        official_name: "کارفنسا",
        english_name: "",
        short_intro: "معرفی تأییدشده",
        description: "شرح شرکت",
        slogan: "شعار تأییدشده",
        mission: "مأموریت",
        vision: "چشم‌انداز",
        values: "",
        manager_name: "",
        manager_title: "",
        manager_bio: "",
        logo: "",
        secondary_logo: "",
        cover_image: "",
        website_url: "",
        platform_website_url: "",
        email: "",
        phone_numbers: "",
        office_address: "",
        registration_number: "",
        national_identifier: "",
        establishment_year: null,
        social_links: [],
      },
    });

    expect(markup).toContain("شعار تأییدشده");
    expect(markup).toContain('class="catalog-intro"');
    expect(markup).toContain('id="catalog-about"');
    expect(markup).toContain('id="catalog-contact"');
    expect(markup).not.toContain("<nav");
    expect(markup).not.toContain("<footer");
    expect(markup).not.toContain("catalog-mobile-bar");
    expect(markup).toContain("معرفی تأییدشده");
  });
});

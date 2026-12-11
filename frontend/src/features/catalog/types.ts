export interface CatalogMedia {
  id: number;
  kind: "image" | "screenshot" | "corporate" | "pdf";
  file: string;
  alt_text: string;
  caption: string;
  sort_order: number;
}

export interface CatalogSocialLink {
  title: string;
  url: string;
}

export interface CatalogCompany {
  official_name: string;
  english_name: string;
  short_intro: string;
  description: string;
  slogan: string;
  mission: string;
  vision: string;
  values: string;
  manager_name: string;
  manager_title: string;
  manager_bio: string;
  logo: string;
  secondary_logo: string;
  cover_image: string;
  website_url: string;
  platform_website_url: string;
  email: string;
  phone_numbers: string;
  office_address: string;
  registration_number: string;
  national_identifier: string;
  establishment_year: number | null;
  social_links: CatalogSocialLink[];
}

export interface CatalogPlatform {
  name: string;
  introduction: string;
  description: string;
  capabilities: string;
  platform_url: string;
  primary_cta_label: string;
  primary_cta_url: string;
  secondary_cta_label: string;
  secondary_cta_url: string;
  screenshots: CatalogMedia[];
}

export interface CatalogService {
  id: number;
  title: string;
  slug: string;
  short_description: string;
  description: string;
  icon: string;
  cover_image: string;
  gallery: CatalogMedia[];
  platform_url: string;
  sort_order: number;
  is_featured: boolean;
}

export interface CatalogAudience {
  id: number;
  title: string;
  description: string;
  icon: string;
  image: string;
  benefits: string;
  sort_order: number;
}

export interface CatalogSection {
  id: number;
  identifier: string;
  section_type:
    "hero" | "about" | "platform" | "services" | "audiences" | "workflow" | "benefits" | "contact";
  title: string;
  subtitle: string;
  body: string;
  image: string;
  sort_order: number;
}

export interface CatalogContent {
  is_available: boolean;
  download_available: boolean;
  company: CatalogCompany | null;
  platform: CatalogPlatform | null;
  services: CatalogService[];
  audiences: CatalogAudience[];
  sections: CatalogSection[];
  media: CatalogMedia[];
  seo: {
    meta_title: string;
    meta_description: string;
    og_image: string;
    canonical_url: string;
    social_description: string;
    robots: string;
  } | null;
}

export interface PartnershipRequest {
  full_name: string;
  company_name: string;
  phone: string;
  email: string;
  subject: string;
  message: string;
  privacy_consent: boolean;
  website: string;
}

export interface PartnershipResponse {
  message: string;
}

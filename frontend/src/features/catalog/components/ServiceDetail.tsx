import { useId, useRef } from "react";

import { Icon, type IconName } from "@/components/ui/Icon";
import { sanitizePlainText } from "@/lib/safe-text-utils";
import type { CatalogService } from "../types";
import { useCatalogDialog } from "../hooks/useCatalogDialog";
import { mediaSrc } from "../media";

const CATALOG_ICONS: Record<string, IconName> = {
  building: "building",
  box: "box",
  compass: "compass",
  briefcase: "briefcase",
  news: "news",
  ticket: "ticket",
  file: "file",
};

interface ServiceDetailProps {
  service: CatalogService;
  onClose: () => void;
  onOpenGallery?: (startIndex: number) => void;
}

export function ServiceDetail({ service, onClose, onOpenGallery }: ServiceDetailProps) {
  const titleId = useId();
  const dialogRef = useRef<HTMLDivElement>(null);
  const icon = CATALOG_ICONS[service.icon];
  useCatalogDialog(dialogRef, onClose);

  return (
    <div
      className="catalog-drawer-backdrop"
      role="presentation"
      onClick={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
    >
      <div
        className="catalog-drawer"
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        ref={dialogRef}
        tabIndex={-1}
      >
        <div className="catalog-drawer-head">
          <div>
            <h2 id={titleId}>{sanitizePlainText(service.title)}</h2>
          </div>
          <button type="button" className="catalog-icon-button" onClick={onClose} aria-label="بستن جزئیات خدمت">
            ×
          </button>
        </div>
        {service.cover_image ? (
          <img className="catalog-drawer-cover" src={mediaSrc(service.cover_image)} alt="" width={640} height={320} />
        ) : icon ? (
          <span className="catalog-card-icon catalog-drawer-icon">
            <Icon name={icon} />
          </span>
        ) : null}
        {service.short_description ? (
          <p className="catalog-drawer-lead">{sanitizePlainText(service.short_description)}</p>
        ) : null}
        {service.description ? (
          <div className="catalog-prose">
            <p>{sanitizePlainText(service.description)}</p>
          </div>
        ) : null}
        {service.gallery.length ? (
          <div className="catalog-drawer-gallery">
            {service.gallery.map((image, galleryIndex) => (
              <button
                key={image.id}
                type="button"
                className="catalog-media-thumb"
                onClick={() => onOpenGallery?.(galleryIndex)}
              >
                <img src={mediaSrc(image.file)} alt={image.alt_text || ""} width={180} height={130} loading="lazy" decoding="async" />
              </button>
            ))}
          </div>
        ) : null}
        {service.platform_url ? (
          <a
            className="catalog-button"
            href={service.platform_url}
            target="_blank"
            rel="noopener noreferrer"
          >
            اطلاعات بیشتر
            <span aria-hidden="true">↗</span>
          </a>
        ) : null}
      </div>
    </div>
  );
}

export function CatalogIcon({ name }: { name: string }) {
  const icon = CATALOG_ICONS[name];
  return icon ? (
    <span className="catalog-card-icon">
      <Icon name={icon} />
    </span>
  ) : null;
}

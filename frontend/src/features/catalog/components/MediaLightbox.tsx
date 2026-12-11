import { useEffect, useId, useRef } from "react";

import type { CatalogMedia } from "../types";
import { sanitizePlainText } from "@/lib/safe-text-utils";
import { useCatalogDialog } from "../hooks/useCatalogDialog";
import { mediaSrc } from "../media";

interface MediaLightboxProps {
  items: CatalogMedia[];
  index: number;
  onClose: () => void;
  onChange: (index: number) => void;
}

export function MediaLightbox({ items, index, onClose, onChange }: MediaLightboxProps) {
  const titleId = useId();
  const dialogRef = useRef<HTMLDivElement>(null);
  const current = items[index];
  useCatalogDialog(dialogRef, onClose, true);

  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      if (event.key === "ArrowLeft") onChange((index + 1) % items.length);
      if (event.key === "ArrowRight") onChange((index - 1 + items.length) % items.length);
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [index, items.length, onChange]);

  if (!current) return null;

  return (
    <div
      className="catalog-lightbox"
      role="dialog"
      aria-modal="true"
      aria-labelledby={titleId}
      ref={dialogRef}
      tabIndex={-1}
      onClick={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
    >
      <div className="catalog-lightbox-panel">
        <div className="catalog-lightbox-toolbar">
          <p id={titleId}>{sanitizePlainText(current.caption || current.alt_text || "گالری تصویر")}</p>
          <button type="button" className="catalog-icon-button" onClick={onClose} aria-label="بستن گالری">
            ×
          </button>
        </div>
        <img src={mediaSrc(current.file)} alt={current.alt_text || ""} />
        {items.length > 1 ? (
          <div className="catalog-lightbox-nav">
            <button
              type="button"
              className="catalog-icon-button"
              aria-label="تصویر بعدی"
              onClick={() => onChange((index + 1) % items.length)}
            >
              ←
            </button>
            <span>
              {index + 1} / {items.length}
            </span>
            <button
              type="button"
              className="catalog-icon-button"
              aria-label="تصویر قبلی"
              onClick={() => onChange((index - 1 + items.length) % items.length)}
            >
              →
            </button>
          </div>
        ) : null}
      </div>
    </div>
  );
}

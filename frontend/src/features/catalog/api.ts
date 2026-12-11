import { apiClient } from "@/lib/api-client";
import type { CatalogContent, PartnershipRequest, PartnershipResponse } from "./types";

export function fetchCatalog(signal?: AbortSignal): Promise<CatalogContent> {
  return apiClient.get<CatalogContent>("catalog/", signal ? { signal } : undefined);
}

export function submitPartnershipRequest(
  payload: PartnershipRequest,
  source: string,
): Promise<PartnershipResponse> {
  return apiClient.post<PartnershipResponse>(
    "catalog/partnership-requests/",
    payload,
    source ? { query: { source } } : {},
  );
}

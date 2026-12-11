/** Requests the optional optimized representation without changing published media URLs. */
export function mediaSrc(url: string): string {
  if (!url.startsWith("/api/v1/catalog/media/") || url.includes("format=")) return url;
  return url + (url.includes("?") ? "&" : "?") + "format=webp";
}

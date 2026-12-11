import { useEffect, useRef } from "react";

/** Adds `.is-visible` via IntersectionObserver for scroll-entrance animations. */
export function useReveal<T extends HTMLElement>(options?: { once?: boolean; rootMargin?: string }) {
  const ref = useRef<T | null>(null);
  const once = options?.once ?? true;
  const rootMargin = options?.rootMargin ?? "0px 0px -8% 0px";

  useEffect(() => {
    const node = ref.current;
    if (!node || typeof IntersectionObserver === "undefined") {
      node?.classList.add("is-visible");
      return;
    }
    if (
      typeof window.matchMedia === "function" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches
    ) {
      node.classList.add("is-visible");
      return;
    }

    const observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (!entry.isIntersecting) continue;
          entry.target.classList.add("is-visible");
          if (once) observer.unobserve(entry.target);
        }
      },
      { threshold: 0.12, rootMargin },
    );

    observer.observe(node);
    return () => observer.disconnect();
  }, [once, rootMargin]);

  return ref;
}

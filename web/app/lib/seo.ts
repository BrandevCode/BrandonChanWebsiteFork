import { absoluteUrl, site } from "./site";

type MetaInput = {
  title?: string;
  description?: string;
  path: string;
  image?: string | null;
  type?: "website" | "article";
  published?: string;
  updated?: string;
  tags?: string[];
};

export function pageMeta(input: MetaInput) {
  const title = input.title ? `${input.title} | ${site.name}` : site.name;
  const description = input.description || site.description;
  const url = absoluteUrl(input.path);
  const meta: Record<string, string>[] = [
    { title },
    { name: "description", content: description },
    { property: "og:site_name", content: site.name },
    { property: "og:title", content: input.title ?? site.name },
    { property: "og:description", content: description },
    { property: "og:url", content: url },
    { property: "og:type", content: input.type ?? "website" },
    { property: "og:locale", content: site.locale },
    { name: "twitter:card", content: input.image ? "summary_large_image" : "summary" },
    { name: "twitter:title", content: input.title ?? site.name },
    { name: "twitter:description", content: description },
  ];
  if (input.image) {
    meta.push({ property: "og:image", content: absoluteUrl(input.image) });
    meta.push({ name: "twitter:image", content: absoluteUrl(input.image) });
  }
  if (input.published) meta.push({ property: "article:published_time", content: input.published });
  if (input.updated) meta.push({ property: "article:modified_time", content: input.updated });
  for (const tag of input.tags ?? []) meta.push({ property: "article:tag", content: tag });
  return [...meta, { tagName: "link", rel: "canonical", href: url }];
}

export function articleJsonLd(input: {
  title: string;
  description: string;
  path: string;
  image?: string | null;
  published: string;
  updated: string;
}) {
  return {
    "script:ld+json": {
      "@context": "https://schema.org",
      "@type": "BlogPosting",
      headline: input.title,
      description: input.description,
      url: absoluteUrl(input.path),
      mainEntityOfPage: absoluteUrl(input.path),
      datePublished: input.published,
      dateModified: input.updated,
      author: { "@type": "Person", name: site.author, url: site.url },
      ...(input.image ? { image: absoluteUrl(input.image) } : {}),
    },
  };
}

/** HTML and API answers are cached by Vercel's CDN for a minute and served stale while it refreshes. */
export const PAGE_CACHE = "public, max-age=0, s-maxage=60, stale-while-revalidate=86400";
export const FEED_CACHE = "public, max-age=0, s-maxage=600, stale-while-revalidate=86400";

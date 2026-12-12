import { escapeXml } from "./format";
import { absoluteUrl, site } from "./site";
import type { ArticleSummary } from "./types";

function rfc822(iso: string): string {
  const d = new Date(iso.length === 10 ? `${iso}T12:00:00Z` : iso);
  return Number.isNaN(d.getTime()) ? new Date(0).toUTCString() : d.toUTCString();
}

export function buildRss(articles: ArticleSummary[]): string {
  const items = articles
    .map((a) => {
      const url = absoluteUrl(`/${a.slug}`);
      return [
        "<item>",
        `<title>${escapeXml(a.title)}</title>`,
        `<link>${url}</link>`,
        `<guid isPermaLink="true">${url}</guid>`,
        `<pubDate>${rfc822(a.published)}</pubDate>`,
        a.description ? `<description>${escapeXml(a.description)}</description>` : "",
        ...a.tags.map((t) => `<category>${escapeXml(t)}</category>`),
        "</item>",
      ].join("");
    })
    .join("\n");
  const updated = articles[0]?.published ?? new Date().toISOString();
  return `<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
<channel>
<title>${escapeXml(site.name)}</title>
<link>${site.url}</link>
<description>${escapeXml(site.description)}</description>
<language>en</language>
<lastBuildDate>${rfc822(updated)}</lastBuildDate>
<atom:link href="${absoluteUrl("/feed")}" rel="self" type="application/rss+xml"/>
${items}
</channel>
</rss>`;
}

export function buildSitemap(articles: ArticleSummary[]): string {
  const urls = [
    { loc: absoluteUrl("/"), lastmod: articles[0]?.updated },
    { loc: absoluteUrl("/about") },
    ...articles.map((a) => ({ loc: absoluteUrl(`/${a.slug}`), lastmod: a.updated })),
  ];
  return `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
${urls
  .map((u) => `<url><loc>${escapeXml(u.loc)}</loc>${u.lastmod ? `<lastmod>${u.lastmod.slice(0, 10)}</lastmod>` : ""}</url>`)
  .join("\n")}
</urlset>`;
}

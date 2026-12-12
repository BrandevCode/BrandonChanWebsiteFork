import { absoluteUrl } from "~/lib/site";

export function loader({ request }: { request: Request }) {
  // Only the real domain is indexed; preview deployments ask crawlers to stay away.
  const host = new URL(request.url).hostname;
  const production = host === "www.brandonchan.ca" || host === "brandonchan.ca";
  const body = production
    ? `User-agent: *\nAllow: /\nDisallow: /api/\n\nSitemap: ${absoluteUrl("/sitemap.xml")}\n`
    : "User-agent: *\nDisallow: /\n";
  return new Response(body, {
    headers: { "Content-Type": "text/plain; charset=utf-8", "Cache-Control": "public, max-age=0, s-maxage=3600" },
  });
}

import { api, toResponse } from "~/lib/api.server";
import { buildRss } from "~/lib/feed";
import { FEED_CACHE } from "~/lib/seo";

export async function loader() {
  try {
    const { articles } = await api.articles();
    return new Response(buildRss(articles), {
      headers: { "Content-Type": "application/rss+xml; charset=utf-8", "Cache-Control": FEED_CACHE },
    });
  } catch (error) {
    toResponse(error);
  }
}

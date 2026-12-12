import { PostList, TagLinks } from "~/components/post-list";
import { api, toResponse } from "~/lib/api.server";
import { tagSlug } from "~/lib/format";
import { PAGE_CACHE, pageMeta } from "~/lib/seo";
import type { Route } from "./+types/tag";

export async function loader({ params }: Route.LoaderArgs) {
  try {
    const [list, tags] = await Promise.all([api.articles(params.tag), api.tags()]);
    const tag = tags.find((t) => tagSlug(t.name) === params.tag.toLowerCase());
    if (!tag) throw new Response("Not found", { status: 404 });
    return { tag: tag.name, articles: list.articles, tags };
  } catch (error) {
    if (error instanceof Response) throw error;
    toResponse(error);
  }
}

export const headers: Route.HeadersFunction = () => ({ "Cache-Control": PAGE_CACHE });

export function meta({ data, params }: Route.MetaArgs) {
  const name = data?.tag ?? params.tag;
  return pageMeta({ title: `${name} posts`, path: `/tags/${params.tag}`, description: `Posts tagged ${name}.` });
}

export default function Tag({ loaderData, params }: Route.ComponentProps) {
  return (
    <div className="space-y-6">
      <h1 className="text-3xl font-semibold tracking-tight">{loaderData.tag}</h1>
      <TagLinks tags={loaderData.tags} active={params.tag.toLowerCase()} />
      <PostList articles={loaderData.articles} />
    </div>
  );
}

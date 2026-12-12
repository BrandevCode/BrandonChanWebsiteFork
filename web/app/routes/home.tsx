import { NotionBlocks } from "~/components/notion-blocks";
import { Prose } from "~/components/layout";
import { PostList, TagLinks } from "~/components/post-list";
import { api, toResponse } from "~/lib/api.server";
import { excerpt } from "~/lib/format";
import { PAGE_CACHE, pageMeta } from "~/lib/seo";
import { site } from "~/lib/site";
import type { Route } from "./+types/home";

export async function loader() {
  try {
    const [info, list, tags] = await Promise.all([api.site(), api.articles(), api.tags()]);
    return { info, articles: list.articles, tags };
  } catch (error) {
    toResponse(error);
  }
}

export const headers: Route.HeadersFunction = () => ({ "Cache-Control": PAGE_CACHE });

export function meta({ data }: Route.MetaArgs) {
  return pageMeta({
    path: "/",
    description: (data && excerpt(data.info.intro)) || site.description,
    image: data?.info.avatar,
  });
}

export default function Home({ loaderData }: Route.ComponentProps) {
  const { info, articles, tags } = loaderData;
  return (
    <div className="space-y-10">
      <section className="flex flex-col items-start gap-5 sm:flex-row sm:items-center">
        {info.avatar ? (
          <img
            src={info.avatar}
            alt={site.author}
            width={96}
            height={96}
            className="pixel size-24 shrink-0 rounded-xl"
          />
        ) : null}
        <div>
          <h1 className="text-3xl font-semibold tracking-tight">{info.title}</h1>
          <Prose>
            <NotionBlocks blocks={info.intro} />
          </Prose>
        </div>
      </section>
      <section className="space-y-6">
        <TagLinks tags={tags} />
        <PostList articles={articles} />
      </section>
    </div>
  );
}

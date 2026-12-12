import { Prose } from "~/components/layout";
import { NotionBlocks } from "~/components/notion-blocks";
import { api, toResponse } from "~/lib/api.server";
import { excerpt } from "~/lib/format";
import { PAGE_CACHE, pageMeta } from "~/lib/seo";
import type { Route } from "./+types/about";

export async function loader() {
  try {
    return await api.about();
  } catch (error) {
    toResponse(error);
  }
}

export const headers: Route.HeadersFunction = () => ({ "Cache-Control": PAGE_CACHE });

export function meta({ data }: Route.MetaArgs) {
  return pageMeta({
    title: data?.title ?? "About",
    path: "/about",
    description: data ? excerpt(data.blocks) : undefined,
    image: data?.cover,
  });
}

export default function About({ loaderData: page }: Route.ComponentProps) {
  return (
    <article className="space-y-8">
      {page.cover ? (
        <img src={page.cover} alt="" className="h-40 w-full rounded-xl object-cover sm:h-56" />
      ) : null}
      <h1 className="text-3xl font-semibold tracking-tight">{page.title}</h1>
      <Prose>
        <NotionBlocks blocks={page.blocks} />
      </Prose>
    </article>
  );
}

import { ArrowLeft, ArrowRight } from "lucide-react";
import { Link, redirect } from "react-router";
import { Prose } from "~/components/layout";
import { NotionBlocks } from "~/components/notion-blocks";
import { api, ApiError, toResponse } from "~/lib/api.server";
import { formatDate, notionId, tagSlug } from "~/lib/format";
import { articleJsonLd, PAGE_CACHE, pageMeta } from "~/lib/seo";
import type { Route } from "./+types/post";

export async function loader({ params }: Route.LoaderArgs) {
  const slug = params.slug;
  try {
    // Old links and Notion page mentions use the page id; send them to the post's slug.
    const id = notionId(slug);
    if (id) {
      const { articles } = await api.articles();
      const match = articles.find((a) => a.id.replace(/-/g, "") === id);
      if (!match) throw new Response("Not found", { status: 404 });
      throw redirect(`/${match.slug}`, 308);
    }
    if (slug !== slug.toLowerCase()) throw redirect(`/${slug.toLowerCase()}`, 308);
    return await api.article(slug);
  } catch (error) {
    if (error instanceof Response) throw error;
    if (error instanceof ApiError && error.status === 422) throw new Response("Not found", { status: 404 });
    toResponse(error);
  }
}

export const headers: Route.HeadersFunction = () => ({ "Cache-Control": PAGE_CACHE });

export function meta({ data }: Route.MetaArgs) {
  if (!data) return [{ title: "Page not found | BranChan" }];
  const path = `/${data.slug}`;
  return [
    ...pageMeta({
      title: data.title,
      description: data.description,
      path,
      image: data.cover,
      type: "article",
      published: data.published,
      updated: data.updated,
      tags: data.tags,
    }),
    articleJsonLd({
      title: data.title,
      description: data.description,
      path,
      image: data.cover,
      published: data.published,
      updated: data.updated,
    }),
  ];
}

export default function Post({ loaderData: post }: Route.ComponentProps) {
  const toc = post.toc.filter((t) => t.level <= 2);
  return (
    <article>
      {post.cover ? (
        <img src={post.cover} alt="" className="mb-8 h-48 w-full rounded-xl object-cover sm:h-64" />
      ) : null}
      <header className="mb-8 space-y-3">
        <h1 className="text-3xl font-semibold tracking-tight sm:text-4xl">{post.title}</h1>
        <p className="text-sm text-neutral-500">
          <time dateTime={post.published}>{formatDate(post.published)}</time> · {post.reading_minutes} min read
        </p>
        {post.tags.length ? (
          <div className="flex flex-wrap gap-2">
            {post.tags.map((t) => (
              <Link
                key={t}
                to={`/tags/${tagSlug(t)}`}
                className="rounded-full border border-neutral-200 px-2.5 py-0.5 text-xs text-neutral-600 hover:border-neutral-400 dark:border-neutral-800 dark:text-neutral-400"
              >
                {t}
              </Link>
            ))}
          </div>
        ) : null}
      </header>

      {toc.length >= 3 ? (
        <details className="mb-8 rounded-lg border border-neutral-200 p-4 text-sm dark:border-neutral-800">
          <summary className="cursor-pointer font-medium">On this page</summary>
          <ul className="mt-3 space-y-1.5">
            {toc.map((t) => (
              <li key={t.id} className={t.level === 2 ? "ml-4" : ""}>
                <a href={`#${t.id}`} className="text-neutral-600 hover:text-neutral-900 dark:text-neutral-400 dark:hover:text-neutral-100">
                  {t.text}
                </a>
              </li>
            ))}
          </ul>
        </details>
      ) : null}

      <Prose>
        <NotionBlocks blocks={post.blocks} />
      </Prose>

      {post.previous || post.next ? (
        <nav className="mt-16 grid gap-4 border-t border-neutral-200 pt-8 text-sm sm:grid-cols-2 dark:border-neutral-800">
          {post.previous ? (
            <Link to={`/${post.previous.slug}`} prefetch="intent" className="group">
              <span className="flex items-center gap-1 text-neutral-500">
                <ArrowLeft className="size-3.5" aria-hidden /> Older
              </span>
              <span className="mt-1 block font-medium group-hover:underline">{post.previous.title}</span>
            </Link>
          ) : (
            <span />
          )}
          {post.next ? (
            <Link to={`/${post.next.slug}`} prefetch="intent" className="group sm:text-right">
              <span className="flex items-center gap-1 text-neutral-500 sm:justify-end">
                Newer <ArrowRight className="size-3.5" aria-hidden />
              </span>
              <span className="mt-1 block font-medium group-hover:underline">{post.next.title}</span>
            </Link>
          ) : null}
        </nav>
      ) : null}
    </article>
  );
}

import { Search } from "lucide-react";
import { useMemo, useState } from "react";
import { Link } from "react-router";
import { formatDate, tagSlug } from "~/lib/format";
import type { ArticleSummary, TagCount } from "~/lib/types";

export function TagLinks({ tags, active }: { tags: TagCount[]; active?: string }) {
  return (
    <div className="flex flex-wrap gap-2">
      <TagChip href="/" label="All" active={!active} />
      {tags.map((t) => (
        <TagChip
          key={t.name}
          href={`/tags/${tagSlug(t.name)}`}
          label={`${t.name} (${t.count})`}
          active={active === tagSlug(t.name)}
        />
      ))}
    </div>
  );
}

function TagChip({ href, label, active }: { href: string; label: string; active: boolean }) {
  return (
    <Link
      to={href}
      prefetch="intent"
      aria-current={active ? "page" : undefined}
      className={`rounded-full border px-3 py-1 text-xs transition-colors ${
        active
          ? "border-neutral-900 bg-neutral-900 text-white dark:border-neutral-100 dark:bg-neutral-100 dark:text-neutral-900"
          : "border-neutral-200 text-neutral-600 hover:border-neutral-400 dark:border-neutral-800 dark:text-neutral-400 dark:hover:border-neutral-600"
      }`}
    >
      {label}
    </Link>
  );
}

export function PostList({ articles }: { articles: ArticleSummary[] }) {
  const [query, setQuery] = useState("");
  const shown = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return articles;
    return articles.filter((a) =>
      [a.title, a.description, ...a.tags].some((v) => v.toLowerCase().includes(q)),
    );
  }, [articles, query]);

  return (
    <div className="space-y-6">
      <label className="relative block">
        <span className="sr-only">Search posts</span>
        <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-neutral-400" aria-hidden />
        <input
          type="search"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search posts"
          className="w-full rounded-lg border border-neutral-200 bg-transparent py-2 pl-9 pr-3 text-sm outline-none placeholder:text-neutral-400 focus:border-neutral-400 dark:border-neutral-800 dark:focus:border-neutral-600"
        />
      </label>
      {shown.length === 0 ? (
        <p className="text-sm text-neutral-500">No posts match “{query}”.</p>
      ) : (
        <ul className="divide-y divide-neutral-200/70 dark:divide-neutral-800/70">
          {shown.map((a) => (
            <li key={a.id}>
              <Link to={`/${a.slug}`} prefetch="intent" className="group flex gap-4 py-5">
                {a.cover ? (
                  <img
                    src={a.cover}
                    alt=""
                    loading="lazy"
                    decoding="async"
                    className="hidden h-20 w-32 shrink-0 rounded-md object-cover sm:block"
                  />
                ) : null}
                <div className="min-w-0">
                  <h2 className="font-medium tracking-tight group-hover:underline group-hover:underline-offset-2">
                    {a.title}
                  </h2>
                  {a.description ? (
                    <p className="mt-1 line-clamp-2 text-sm text-neutral-600 dark:text-neutral-400">{a.description}</p>
                  ) : null}
                  <p className="mt-2 text-xs text-neutral-500">
                    <time dateTime={a.published}>{formatDate(a.published)}</time>
                    {a.tags.length ? ` · ${a.tags.join(", ")}` : null}
                  </p>
                </div>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

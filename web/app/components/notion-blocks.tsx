import { FileText, Link as LinkIcon } from "lucide-react";
import { groupBlocks, plainText } from "~/lib/format";
import type { Block } from "~/lib/types";
import { colorClass, RichText } from "./rich-text";

export function NotionBlocks({ blocks }: { blocks: Block[] }) {
  return (
    <>
      {groupBlocks(blocks).map((group) => {
        if (group.kind === "bulleted") {
          return (
            <ul key={group.items[0].id}>
              {group.items.map((item) => (
                <ListItem key={item.id} block={item} />
              ))}
            </ul>
          );
        }
        if (group.kind === "numbered") {
          return (
            <ol key={group.items[0].id}>
              {group.items.map((item) => (
                <ListItem key={item.id} block={item} />
              ))}
            </ol>
          );
        }
        return <BlockView key={group.block.id} block={group.block} />;
      })}
    </>
  );
}

function ListItem({ block }: { block: Block }) {
  return (
    <li className={colorClass(block.color)}>
      <RichText value={block.rich_text} />
      {block.children?.length ? <NotionBlocks blocks={block.children} /> : null}
    </li>
  );
}

function Children({ block }: { block: Block }) {
  return block.children?.length ? (
    <div className="ml-6">
      <NotionBlocks blocks={block.children} />
    </div>
  ) : null;
}

function Caption({ block }: { block: Block }) {
  if (!block.caption?.length) return null;
  return (
    <figcaption>
      <RichText value={block.caption} />
    </figcaption>
  );
}

function BlockView({ block }: { block: Block }) {
  switch (block.type) {
    case "paragraph":
      if (!block.rich_text?.length && !block.children?.length) return <div className="h-4" />;
      return (
        <>
          <p className={colorClass(block.color)}>
            <RichText value={block.rich_text} />
          </p>
          <Children block={block} />
        </>
      );
    case "heading_1":
    case "heading_2":
    case "heading_3":
    case "heading_4": {
      // The post title is the page's h1, so Notion's heading levels move down by one.
      const level = Math.min(Number(block.type.slice(-1)) + 1, 4);
      const Tag = `h${level}` as "h2" | "h3" | "h4";
      return (
        <Tag id={block.anchor ?? undefined} className="scroll-mt-20">
          <RichText value={block.rich_text} />
        </Tag>
      );
    }
    case "toggle": {
      const isHeading = block.color?.startsWith("h");
      return (
        <details className="my-4 group" id={block.anchor ?? undefined}>
          <summary
            className={`cursor-pointer marker:text-neutral-400 ${isHeading ? "text-xl font-semibold" : ""}`}
          >
            <RichText value={block.rich_text} />
          </summary>
          <div className="ml-5">
            <NotionBlocks blocks={block.children ?? []} />
          </div>
        </details>
      );
    }
    case "quote":
      return (
        <blockquote>
          <RichText value={block.rich_text} />
          {block.children?.length ? <NotionBlocks blocks={block.children} /> : null}
        </blockquote>
      );
    case "callout":
      return (
        <aside
          className={`not-prose my-6 flex gap-3 rounded-lg border border-neutral-200 p-4 dark:border-neutral-800 ${colorClass(block.color) || "bg-neutral-50 dark:bg-neutral-900"}`}
        >
          {block.icon ? <span aria-hidden className="text-xl leading-7">{block.icon}</span> : null}
          <div className="prose prose-neutral dark:prose-invert min-w-0 flex-1 [&>*:first-child]:mt-0 [&>*:last-child]:mb-0">
            <p>
              <RichText value={block.rich_text} />
            </p>
            {block.children?.length ? <NotionBlocks blocks={block.children} /> : null}
          </div>
        </aside>
      );
    case "to_do":
      return (
        <div className="my-1 flex items-start gap-2">
          <input type="checkbox" checked={!!block.checked} readOnly className="mt-1.5" aria-label="To-do" />
          <span className={block.checked ? "text-neutral-500 line-through" : ""}>
            <RichText value={block.rich_text} />
          </span>
        </div>
      );
    case "code":
      return (
        <figure>
          <pre data-language={block.language ?? undefined}>
            <code>{plainText(block.rich_text)}</code>
          </pre>
          <Caption block={block} />
        </figure>
      );
    case "image":
      if (!block.url) return null;
      return (
        <figure>
          <img
            src={block.url}
            alt={plainText(block.caption) || ""}
            loading="lazy"
            decoding="async"
            className="mx-auto rounded-md"
          />
          <Caption block={block} />
        </figure>
      );
    case "video":
      if (block.youtube_id) {
        return (
          <figure>
            <div className="aspect-video overflow-hidden rounded-md">
              <iframe
                className="h-full w-full"
                src={`https://www.youtube-nocookie.com/embed/${block.youtube_id}`}
                title={plainText(block.caption) || "YouTube video"}
                loading="lazy"
                allow="accelerometer; encrypted-media; gyroscope; picture-in-picture; fullscreen"
                allowFullScreen
              />
            </div>
            <Caption block={block} />
          </figure>
        );
      }
      if (!block.url) return null;
      return (
        <figure>
          <video src={block.url} controls preload="metadata" className="w-full rounded-md" />
          <Caption block={block} />
        </figure>
      );
    case "embed":
    case "bookmark":
      if (!block.url) return null;
      return (
        <a
          href={block.url}
          target="_blank"
          rel="noopener noreferrer"
          className="not-prose my-4 flex items-center gap-3 rounded-lg border border-neutral-200 p-3 text-sm no-underline transition-colors hover:bg-neutral-50 dark:border-neutral-800 dark:hover:bg-neutral-900"
        >
          <LinkIcon className="size-4 shrink-0 text-neutral-500" aria-hidden />
          <span className="min-w-0">
            {block.caption?.length ? (
              <span className="block font-medium text-neutral-900 dark:text-neutral-100">
                {plainText(block.caption)}
              </span>
            ) : null}
            <span className="block truncate text-neutral-500">{block.url}</span>
          </span>
        </a>
      );
    case "file":
      if (!block.url) return null;
      return (
        <a
          href={block.url}
          target="_blank"
          rel="noopener noreferrer"
          className="not-prose my-4 flex items-center gap-2 text-sm"
        >
          <FileText className="size-4" aria-hidden />
          {plainText(block.caption) || "Download file"}
        </a>
      );
    case "divider":
      return <hr />;
    case "equation":
      return (
        <pre className="text-center">
          <code>{block.expression}</code>
        </pre>
      );
    case "table":
      return (
        <div className="overflow-x-auto">
          <table>
            <tbody>
              {(block.rows ?? []).map((row, r) => (
                <tr key={r}>
                  {row.map((cell, c) => {
                    const header = (block.has_column_header && r === 0) || (block.has_row_header && c === 0);
                    const Cell = header ? "th" : "td";
                    return (
                      <Cell key={c}>
                        <RichText value={cell} />
                      </Cell>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      );
    case "column_list":
      return (
        <div className="my-6 flex flex-col gap-6 sm:flex-row">
          {(block.columns ?? []).map((col, i) => (
            <div
              key={i}
              className="min-w-0 [&>*:first-child]:mt-0"
              style={{ flex: `${col.ratio ?? 1} 1 0%` }}
            >
              <NotionBlocks blocks={col.children} />
            </div>
          ))}
        </div>
      );
    case "group":
      return <NotionBlocks blocks={block.children ?? []} />;
    default:
      return null;
  }
}

import type { Block, RichText } from "./types";

export function formatDate(iso: string): string {
  const d = new Date(iso.length === 10 ? `${iso}T12:00:00Z` : iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleDateString("en-CA", {
    year: "numeric",
    month: "long",
    day: "numeric",
    timeZone: "UTC",
  });
}

export function plainText(rich: RichText[] | null | undefined): string {
  return (rich ?? []).map((r) => r.text).join("");
}

export function tagSlug(tag: string): string {
  return tag.toLowerCase().trim().replace(/\s+/g, "-");
}

/** Notion page ids, with or without dashes. */
export function notionId(value: string): string | null {
  const hex = value.replace(/-/g, "").toLowerCase();
  return /^[0-9a-f]{32}$/.test(hex) ? hex : null;
}

/** Links between Notion pages become links on this site; the post route redirects ids to slugs. */
export function mapHref(href: string): string {
  const internal = href.match(/^\/([0-9a-f]{32})(?:[?#].*)?$/i);
  if (internal) return `/${internal[1].toLowerCase()}`;
  const notion = href.match(/^https?:\/\/(?:www\.)?notion\.so\/(?:[^/]+\/)?(?:[^/?#]*-)?([0-9a-f]{32})(?:[?#].*)?$/i);
  if (notion) return `/${notion[1].toLowerCase()}`;
  return href;
}

export function isExternal(href: string): boolean {
  return /^https?:\/\//.test(href) && !href.startsWith("https://www.brandonchan.ca");
}

/** Consecutive list items share one <ul> or <ol>. */
export type BlockGroup =
  | { kind: "single"; block: Block }
  | { kind: "bulleted"; items: Block[] }
  | { kind: "numbered"; items: Block[] };

export function groupBlocks(blocks: Block[]): BlockGroup[] {
  const out: BlockGroup[] = [];
  for (const block of blocks) {
    const kind =
      block.type === "bulleted_list_item"
        ? "bulleted"
        : block.type === "numbered_list_item"
          ? "numbered"
          : null;
    const last = out[out.length - 1];
    if (kind && last && last.kind === kind) last.items.push(block);
    else if (kind === "bulleted") out.push({ kind, items: [block] });
    else if (kind === "numbered") out.push({ kind, items: [block] });
    else out.push({ kind: "single", block });
  }
  return out;
}

/** First paragraph of a page, used when Notion has no description. */
export function excerpt(blocks: Block[], max = 160): string {
  for (const b of blocks) {
    const text = plainText(b.rich_text).trim();
    if (b.type === "paragraph" && text) {
      return text.length > max ? `${text.slice(0, max - 1).trimEnd()}…` : text;
    }
  }
  return "";
}

export function escapeXml(value: string): string {
  return value
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&apos;");
}

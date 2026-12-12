import { describe, expect, it } from "vitest";
import { buildRss, buildSitemap } from "./feed";
import { escapeXml, excerpt, formatDate, groupBlocks, mapHref, notionId, tagSlug } from "./format";
import type { ArticleSummary, Block } from "./types";

const post: ArticleSummary = {
  id: "2a665dcc-0429-804d-92d3-e993f3174fa5",
  slug: "i-made-my-first-solo-developed-video-game",
  title: "I Made my First Solo-Developed Video Game",
  description: "Plants & bubbles",
  tags: ["Game Dev"],
  published: "2025-11-09",
  updated: "2025-11-20T10:00:00.000Z",
  featured: false,
  cover: null,
};

describe("format", () => {
  it("formats dates without shifting the day", () => {
    expect(formatDate("2025-11-09")).toBe("November 9, 2025");
  });

  it("makes tag slugs", () => {
    expect(tagSlug("Game Dev")).toBe("game-dev");
  });

  it("recognises Notion ids", () => {
    expect(notionId("2a665dcc-0429-804d-92d3-e993f3174fa5")).toBe("2a665dcc0429804d92d3e993f3174fa5");
    expect(notionId("hey-its-brandon")).toBeNull();
  });

  it("maps Notion links to site links", () => {
    expect(mapHref("/2a665dcc0429804d92d3e993f3174fa5")).toBe("/2a665dcc0429804d92d3e993f3174fa5");
    expect(mapHref("https://www.notion.so/My-Post-2a665dcc0429804d92d3e993f3174fa5?pvs=4")).toBe(
      "/2a665dcc0429804d92d3e993f3174fa5",
    );
    expect(mapHref("https://brandev.itch.io/")).toBe("https://brandev.itch.io/");
  });

  it("groups list items", () => {
    const blocks: Block[] = [
      { id: "1", type: "bulleted_list_item" },
      { id: "2", type: "bulleted_list_item" },
      { id: "3", type: "paragraph" },
      { id: "4", type: "numbered_list_item" },
    ];
    expect(groupBlocks(blocks).map((g) => g.kind)).toEqual(["bulleted", "single", "numbered"]);
  });

  it("makes an excerpt", () => {
    const blocks: Block[] = [
      { id: "1", type: "paragraph", rich_text: [] },
      { id: "2", type: "paragraph", rich_text: [{ text: "Welcome", bold: false, italic: false, strikethrough: false, underline: false, code: false, color: "default" }] },
    ];
    expect(excerpt(blocks)).toBe("Welcome");
  });

  it("escapes xml", () => {
    expect(escapeXml(`<a href="x">&</a>`)).toBe("&lt;a href=&quot;x&quot;&gt;&amp;&lt;/a&gt;");
  });
});

describe("feeds", () => {
  it("uses the real domain in the sitemap", () => {
    const xml = buildSitemap([post]);
    expect(xml).toContain("<loc>https://www.brandonchan.ca/i-made-my-first-solo-developed-video-game</loc>");
    expect(xml).toContain("<lastmod>2025-11-20</lastmod>");
    expect(xml).not.toContain("transitivebullsh");
  });

  it("builds RSS", () => {
    const xml = buildRss([post]);
    expect(xml).toContain("<title>I Made my First Solo-Developed Video Game</title>");
    expect(xml).toContain("Plants &amp; bubbles");
    expect(xml).toContain("Sun, 09 Nov 2025");
  });
});

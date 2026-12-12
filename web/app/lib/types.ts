import { z } from "zod";

export const RichTextSchema = z.object({
  text: z.string(),
  href: z.string().nullish(),
  bold: z.boolean().default(false),
  italic: z.boolean().default(false),
  strikethrough: z.boolean().default(false),
  underline: z.boolean().default(false),
  code: z.boolean().default(false),
  color: z.string().default("default"),
});
export type RichText = z.infer<typeof RichTextSchema>;

export type Block = {
  id: string;
  type: string;
  rich_text?: RichText[] | null;
  children?: Block[] | null;
  anchor?: string | null;
  checked?: boolean | null;
  icon?: string | null;
  color?: string | null;
  language?: string | null;
  url?: string | null;
  caption?: RichText[] | null;
  youtube_id?: string | null;
  has_column_header?: boolean | null;
  has_row_header?: boolean | null;
  rows?: RichText[][][] | null;
  columns?: { ratio?: number | null; children: Block[] }[] | null;
  expression?: string | null;
  original_type?: string | null;
};

export const BlockSchema: z.ZodType<Block> = z.lazy(() =>
  z.object({
    id: z.string(),
    type: z.string(),
    rich_text: z.array(RichTextSchema).nullish(),
    children: z.array(BlockSchema).nullish(),
    anchor: z.string().nullish(),
    checked: z.boolean().nullish(),
    icon: z.string().nullish(),
    color: z.string().nullish(),
    language: z.string().nullish(),
    url: z.string().nullish(),
    caption: z.array(RichTextSchema).nullish(),
    youtube_id: z.string().nullish(),
    has_column_header: z.boolean().nullish(),
    has_row_header: z.boolean().nullish(),
    rows: z.array(z.array(z.array(RichTextSchema))).nullish(),
    columns: z
      .array(z.object({ ratio: z.number().nullish(), children: z.array(BlockSchema) }))
      .nullish(),
    expression: z.string().nullish(),
    original_type: z.string().nullish(),
  }),
) as z.ZodType<Block>;

export const ArticleSummarySchema = z.object({
  id: z.string(),
  slug: z.string(),
  title: z.string(),
  description: z.string(),
  tags: z.array(z.string()),
  published: z.string(),
  updated: z.string(),
  featured: z.boolean(),
  cover: z.string().nullish(),
});
export type ArticleSummary = z.infer<typeof ArticleSummarySchema>;

const LinkSchema = z.object({ slug: z.string(), title: z.string() });

export const ArticleSchema = ArticleSummarySchema.extend({
  reading_minutes: z.number(),
  toc: z.array(z.object({ id: z.string(), level: z.number(), text: z.string() })),
  blocks: z.array(BlockSchema),
  previous: LinkSchema.nullish(),
  next: LinkSchema.nullish(),
});
export type Article = z.infer<typeof ArticleSchema>;

export const ArticleListSchema = z.object({
  articles: z.array(ArticleSummarySchema),
  total: z.number(),
});

export const TagCountSchema = z.array(z.object({ name: z.string(), count: z.number() }));
export type TagCount = z.infer<typeof TagCountSchema>[number];

export const PageSchema = z.object({
  id: z.string(),
  title: z.string(),
  cover: z.string().nullish(),
  icon: z.string().nullish(),
  updated: z.string(),
  blocks: z.array(BlockSchema),
});
export type Page = z.infer<typeof PageSchema>;

export const SiteInfoSchema = z.object({
  title: z.string(),
  avatar: z.string().nullish(),
  intro: z.array(BlockSchema),
});
export type SiteInfo = z.infer<typeof SiteInfoSchema>;

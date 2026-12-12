import type { z } from "zod";
import {
  ArticleListSchema,
  ArticleSchema,
  PageSchema,
  SiteInfoSchema,
  TagCountSchema,
} from "./types";

/**
 * On Vercel the service binding sets API_URL to the FastAPI service of the same deployment.
 * Locally, run the API with `uvicorn app.main:app --port 8000`.
 */
function apiBase(): string {
  const base = process.env.API_URL || process.env.API_BASE_URL || "http://127.0.0.1:8000";
  return base.replace(/\/+$/, "");
}

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

async function get<T>(path: string, schema: z.ZodType<T>): Promise<T> {
  const res = await fetch(`${apiBase()}${path}`, {
    headers: { Accept: "application/json" },
    signal: AbortSignal.timeout(25_000),
  });
  if (!res.ok) throw new ApiError(res.status, `API ${res.status} for ${path}`);
  return schema.parse(await res.json());
}

/** Throws a 404 or 503 Response that the route's error boundary can show. */
export function toResponse(error: unknown): never {
  if (error instanceof ApiError && error.status === 404) {
    throw new Response("Not found", { status: 404 });
  }
  console.error(error);
  throw new Response("The posts can't be loaded right now.", {
    status: 503,
    headers: { "Cache-Control": "no-store" },
  });
}

export const api = {
  articles: (tag?: string) =>
    get(`/api/v1/articles${tag ? `?tag=${encodeURIComponent(tag)}` : ""}`, ArticleListSchema),
  article: (slug: string) => get(`/api/v1/articles/${encodeURIComponent(slug)}`, ArticleSchema),
  tags: () => get("/api/v1/tags", TagCountSchema),
  about: () => get("/api/v1/pages/about", PageSchema),
  site: () => get("/api/v1/site", SiteInfoSchema),
};

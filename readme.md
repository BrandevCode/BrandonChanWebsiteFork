# brandonchan.ca

Brandon Chan's blog. Posts are written in Notion and served by two small apps that deploy together on Vercel:

- `web/` is a React Router 7 site (server rendering, Tailwind, dark mode).
- `api/` is a FastAPI service that reads the Notion "Posts" database through the official Notion API.

`vercel.json` runs both as Vercel Services in one project: `/api/*` goes to the FastAPI service and everything else to the web app. The web app reaches the API through a service binding (`API_URL`). Pages and API answers are cached on Vercel's CDN for a minute and served stale while they refresh, so the site stays on the free Hobby plan.

## Publishing a post

Add a row to the Posts database in Notion and fill in:

| Property | Use |
| --- | --- |
| Name | Title |
| Slug | URL path, like `my-new-post`. If empty, it comes from the title. |
| Published | Date shown on the post. Posts without a date stay hidden. |
| Public | Only checked posts appear on the site. |
| Tags, Description | Shown in lists, tag pages, RSS and link previews. |

Changes show up within about a minute.

## Setup

1. Create an internal integration at notion.so/profile/integrations with read content access.
2. In Notion, open the "Hey, It's Brandon" page, choose Connections and add the integration, so it can read the page, the About page and the Posts database.
3. In the Vercel project, add the integration's secret as the environment variable `NOTION_TOKEN`.

Other settings have defaults in `api/app/config.py` (`ROOT_PAGE_ID`, `POSTS_DATA_SOURCE_ID`, `ABOUT_PAGE_ID`, `CACHE_TTL_SECONDS`).

## Local development

```bash
# API on port 8000
cd api
NOTION_TOKEN=... uv run uvicorn app.main:app --reload --port 8000

# Web on port 5173, proxying /api to port 8000
cd web
pnpm install
pnpm dev
```

API docs are at `/api/docs`.

## Tests

```bash
cd api && uv run pytest
cd web && pnpm typecheck && pnpm test
```

## API

| Route | Returns |
| --- | --- |
| `GET /api/v1/articles?tag=` | Published posts, newest first |
| `GET /api/v1/articles/{slug}` | One post with its blocks, table of contents and neighbours |
| `GET /api/v1/tags` | Tags with post counts |
| `GET /api/v1/pages/about` | The About page |
| `GET /api/v1/site` | Home page title, avatar and intro |
| `GET /api/v1/media/{block,cover,icon}/{id}` | Redirect to a fresh Notion file link |
| `GET /api/v1/health` | Whether Notion is configured |

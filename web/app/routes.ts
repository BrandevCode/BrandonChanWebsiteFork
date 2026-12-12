import { index, route, type RouteConfig } from "@react-router/dev/routes";

export default [
  index("routes/home.tsx"),
  route("about", "routes/about.tsx"),
  route("tags/:tag", "routes/tag.tsx"),
  route("feed", "routes/feed.ts", { id: "feed" }),
  route("feed.xml", "routes/feed.ts", { id: "feed-xml" }),
  route("sitemap.xml", "routes/sitemap.ts"),
  route("robots.txt", "routes/robots.ts"),
  // The old site also served the home page at the root page's own slug.
  route("hey-its-brandon", "routes/home-redirect.ts"),
  route(":slug", "routes/post.tsx"),
  route("*", "routes/not-found.tsx"),
] satisfies RouteConfig;

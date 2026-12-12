import {
  isRouteErrorResponse,
  Links,
  Meta,
  Outlet,
  Scripts,
  ScrollRestoration,
} from "react-router";
import type { Route } from "./+types/root";
import "./app.css";
import { SiteFooter, SiteHeader } from "./components/layout";
import { THEME_SCRIPT } from "./components/theme-toggle";

export const links: Route.LinksFunction = () => [
  { rel: "icon", href: "/favicon.ico", sizes: "any" },
  { rel: "icon", type: "image/png", sizes: "192x192", href: "/favicon-192x192.png" },
  { rel: "apple-touch-icon", href: "/favicon-192x192.png" },
  { rel: "manifest", href: "/manifest.json" },
  { rel: "alternate", type: "application/rss+xml", title: "BranChan", href: "/feed" },
];

export function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <meta charSet="utf-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1" />
        <meta name="theme-color" content="#0a0a0a" media="(prefers-color-scheme: dark)" />
        <meta name="theme-color" content="#ffffff" media="(prefers-color-scheme: light)" />
        <script dangerouslySetInnerHTML={{ __html: THEME_SCRIPT }} />
        <Meta />
        <Links />
      </head>
      <body className="flex min-h-dvh flex-col">
        <SiteHeader />
        <main className="mx-auto w-full max-w-3xl flex-1 px-5 py-10">{children}</main>
        <SiteFooter />
        <ScrollRestoration />
        <Scripts />
      </body>
    </html>
  );
}

export default function App() {
  return <Outlet />;
}

export function ErrorBoundary({ error }: Route.ErrorBoundaryProps) {
  let title = "Something went wrong";
  let detail = "Please try again in a minute.";
  if (isRouteErrorResponse(error)) {
    if (error.status === 404) {
      title = "Page not found";
      detail = "This page doesn't exist, or it isn't published.";
    } else if (error.status === 503) {
      title = "Posts are unavailable";
      detail = "The posts can't be loaded right now. Please try again in a minute.";
    }
  } else if (import.meta.env.DEV && error instanceof Error) {
    detail = error.message;
  }
  return (
    <div className="py-16 text-center">
      <img src="/404.png" alt="" className="mx-auto mb-6 w-40 opacity-90" />
      <h1 className="text-2xl font-semibold tracking-tight">{title}</h1>
      <p className="mt-2 text-neutral-600 dark:text-neutral-400">{detail}</p>
      <a href="/" className="mt-6 inline-block text-sm underline underline-offset-2">
        Back to all posts
      </a>
    </div>
  );
}

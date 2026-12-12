import type { ReactNode } from "react";
import { Link, NavLink } from "react-router";
import { site } from "~/lib/site";
import { ThemeToggle } from "./theme-toggle";

export function SiteHeader() {
  return (
    <header className="sticky top-0 z-10 border-b border-neutral-200/70 bg-white/80 backdrop-blur dark:border-neutral-800/70 dark:bg-neutral-950/80">
      <div className="mx-auto flex h-14 max-w-3xl items-center justify-between px-5">
        <Link to="/" className="font-semibold tracking-tight">
          {site.name}
        </Link>
        <nav className="flex items-center gap-1 text-sm">
          {site.nav.map((item) => (
            <NavLink
              key={item.href}
              to={item.href}
              end
              className={({ isActive }) =>
                `rounded-md px-3 py-1.5 transition-colors hover:bg-neutral-100 dark:hover:bg-neutral-800 ${isActive ? "text-neutral-900 dark:text-neutral-100" : "text-neutral-600 dark:text-neutral-400"}`
              }
            >
              {item.label}
            </NavLink>
          ))}
          <ThemeToggle />
        </nav>
      </div>
    </header>
  );
}

export function SiteFooter() {
  return (
    <footer className="border-t border-neutral-200/70 dark:border-neutral-800/70">
      <div className="mx-auto flex max-w-3xl flex-col gap-3 px-5 py-8 text-sm text-neutral-500 sm:flex-row sm:items-center sm:justify-between">
        <p>
          © {new Date().getFullYear()} {site.author}
        </p>
        <div className="flex gap-4">
          {site.social.map((s) => (
            <a key={s.href} href={s.href} target="_blank" rel="noopener noreferrer" className="hover:text-neutral-900 dark:hover:text-neutral-100">
              {s.label}
            </a>
          ))}
          <a href="/feed" className="hover:text-neutral-900 dark:hover:text-neutral-100">
            RSS
          </a>
        </div>
      </div>
    </footer>
  );
}

export function Prose({ children }: { children: ReactNode }) {
  return (
    <div className="prose prose-neutral dark:prose-invert max-w-none prose-headings:tracking-tight prose-a:underline-offset-2 prose-img:rounded-md prose-figcaption:text-center">
      {children}
    </div>
  );
}

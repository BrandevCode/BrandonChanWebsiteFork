/** Fixed facts about the site. Content comes from Notion through the API. */
export const site = {
  name: "BranChan",
  author: "Brandon Chan",
  url: "https://www.brandonchan.ca",
  description:
    "Brandon Chan's blog about self-discovery, game development, art, code and productivity.",
  locale: "en_CA",
  social: [
    { label: "LinkedIn", href: "https://www.linkedin.com/in/brandonmchan" },
    { label: "YouTube", href: "https://www.youtube.com/@BranGameDev" },
  ],
  nav: [
    { label: "Posts", href: "/" },
    { label: "About", href: "/about" },
  ],
} as const;

export function absoluteUrl(path: string): string {
  if (/^https?:\/\//.test(path)) return path;
  return `${site.url}${path.startsWith("/") ? path : `/${path}`}`;
}

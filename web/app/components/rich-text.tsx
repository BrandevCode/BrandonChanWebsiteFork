import type { ReactNode } from "react";
import { isExternal, mapHref } from "~/lib/format";
import type { RichText as RichTextItem } from "~/lib/types";

const COLORS: Record<string, string> = {
  gray: "text-neutral-500 dark:text-neutral-400",
  brown: "text-amber-800 dark:text-amber-600",
  orange: "text-orange-600 dark:text-orange-400",
  yellow: "text-yellow-600 dark:text-yellow-400",
  green: "text-green-700 dark:text-green-400",
  blue: "text-blue-600 dark:text-blue-400",
  purple: "text-purple-600 dark:text-purple-400",
  pink: "text-pink-600 dark:text-pink-400",
  red: "text-red-600 dark:text-red-400",
};

const BACKGROUNDS: Record<string, string> = {
  gray_background: "bg-neutral-100 dark:bg-neutral-800",
  brown_background: "bg-amber-100 dark:bg-amber-950",
  orange_background: "bg-orange-100 dark:bg-orange-950",
  yellow_background: "bg-yellow-100 dark:bg-yellow-950",
  green_background: "bg-green-100 dark:bg-green-950",
  blue_background: "bg-blue-100 dark:bg-blue-950",
  purple_background: "bg-purple-100 dark:bg-purple-950",
  pink_background: "bg-pink-100 dark:bg-pink-950",
  red_background: "bg-red-100 dark:bg-red-950",
};

export function colorClass(color?: string | null): string {
  if (!color || color === "default") return "";
  return COLORS[color] ?? BACKGROUNDS[color] ?? "";
}

export function RichText({ value }: { value?: RichTextItem[] | null }) {
  if (!value?.length) return null;
  return (
    <>
      {value.map((item, i) => {
        let node: ReactNode = item.text;
        if (item.code) node = <code>{node}</code>;
        if (item.bold) node = <strong>{node}</strong>;
        if (item.italic) node = <em>{node}</em>;
        if (item.strikethrough) node = <s>{node}</s>;
        if (item.underline) node = <u>{node}</u>;
        const color = colorClass(item.color);
        if (color) node = <span className={`${color} rounded-sm`}>{node}</span>;
        if (item.href) {
          const href = mapHref(item.href);
          node = isExternal(href) ? (
            <a href={href} target="_blank" rel="noopener noreferrer">
              {node}
            </a>
          ) : (
            <a href={href}>{node}</a>
          );
        }
        return <span key={i}>{node}</span>;
      })}
    </>
  );
}

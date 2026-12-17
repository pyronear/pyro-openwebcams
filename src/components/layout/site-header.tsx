"use client";

import Image from "next/image";
import Link from "next/link";
import { usePathname } from "next/navigation";

import { useLocale, useTranslations } from "next-intl";

import { cn } from "@/lib/utils";

import { ForestEdge } from "./forest-edge";

const NAV_ITEMS = [
  { href: "", key: "home" },
  { href: "/webcams", key: "webcams" },
  { href: "/scrapping", key: "scrapping" },
  { href: "/tinder", key: "tinder" },
] as const;

const LOCALES = ["fr", "en"] as const;

/** Path without its locale prefix: "/fr/webcams" -> "/webcams". */
const stripLocale = (pathname: string) =>
  pathname.replace(/^\/(en|fr)(?=\/|$)/, "") || "/";

const isActive = (current: string, href: string) => {
  if (href === "") {
    return current === "/";
  }

  return current === href || current.startsWith(`${href}/`);
};

export const SiteHeader = () => {
  const t = useTranslations("layout.nav");
  const locale = useLocale();
  const pathname = usePathname();
  const current = stripLocale(pathname);

  return (
    <header className="pointer-events-none fixed inset-x-0 top-0 z-[1200]">
      <div className="pointer-events-auto relative flex h-16 items-center justify-between gap-3 bg-forest-700 px-4 sm:px-6">
        <Link
          aria-label="Pyronear"
          className="hidden shrink-0 md:block"
          href={`/${locale}`}
        >
          <Image
            alt="Pyronear"
            className="h-6 w-auto"
            height={46}
            priority
            src="/logos/logo-pyronear.svg"
            width={221}
          />
        </Link>

        <nav
          aria-label={t("label")}
          className="mx-auto flex items-center gap-0.5 rounded-full bg-forest-900/60 p-1 ring-1 ring-white/10 md:absolute md:left-1/2 md:-translate-x-1/2"
        >
          {NAV_ITEMS.map((item) => {
            const active = isActive(current, item.href);

            return (
              <Link
                aria-current={active ? "page" : undefined}
                className={cn(
                  "flex items-center gap-1.5 rounded-full px-2.5 py-1.5 text-xs font-semibold transition-colors sm:px-4 sm:text-[13px]",
                  active
                    ? "bg-cream text-forest-800 shadow-sm"
                    : "text-cream/75 hover:bg-white/10 hover:text-cream",
                )}
                href={`/${locale}${item.href}`}
                key={item.key}
              >
                {active && (
                  <span className="hidden size-1.5 rounded-full bg-forest-600 sm:block" />
                )}

                {t(item.key)}
              </Link>
            );
          })}
        </nav>

        <div className="flex shrink-0 items-center rounded-full bg-forest-900/60 p-1 text-[11px] font-bold uppercase ring-1 ring-white/10">
          {LOCALES.map((code) => (
            <Link
              aria-current={code === locale ? "true" : undefined}
              className={cn(
                "rounded-full px-2.5 py-1 transition-colors",
                code === locale
                  ? "bg-cream/90 text-forest-800 max-sm:hidden"
                  : "text-cream/70 hover:text-cream",
              )}
              href={`/${code}${current === "/" ? "" : current}`}
              hrefLang={code}
              key={code}
            >
              {code}
            </Link>
          ))}
        </div>
      </div>

      <ForestEdge className="-mt-px" />
    </header>
  );
};

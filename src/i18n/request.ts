import { Formats, hasLocale } from "next-intl";
import { getRequestConfig } from "next-intl/server";

import { routing } from "@/i18n/routing";

export const formats = {
  dateTime: {
    short: {
      day: "numeric",
      month: "short",
      year: "numeric",
    },
  },
  number: {
    precise: {
      maximumFractionDigits: 5,
    },
  },
  list: {
    enumeration: {
      style: "long",
      type: "conjunction",
    },
  },
} satisfies Formats;

export default getRequestConfig(async ({ requestLocale }) => {
  // Typically corresponds to the `[locale]` segment
  const requested = await requestLocale;
  const locale = hasLocale(routing.locales, requested)
    ? requested
    : routing.defaultLocale;

  const messages = {
    home: (await import(`../../messages/${locale}/home.json`)).default,
    layout: (await import(`../../messages/${locale}/layout.json`)).default,
    notFound: (await import(`../../messages/${locale}/not-found.json`)).default,
    db: (await import(`../../messages/${locale}/db.json`)).default,
    webcams: (await import(`../../messages/${locale}/webcams.json`)).default,
    common: (await import(`../../messages/${locale}/common.json`)).default,
    tinder: (await import(`../../messages/${locale}/tinder.json`)).default,
  };

  return {
    locale,
    messages,
    formats,
  };
});

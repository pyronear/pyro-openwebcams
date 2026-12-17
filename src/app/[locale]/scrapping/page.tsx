import { getTranslations } from "next-intl/server";

import { PageShell } from "@/components/layout/page-shell";
import { ScrappingPanel } from "@/components/webcams/scrapping-panel";

export default async function ScrappingPage() {
  const t = await getTranslations("webcams.scrapping");

  return (
    <PageShell className="flex flex-col items-center justify-center">
      <div className="mb-10 max-w-xl text-center">
        <p className="mb-2 text-xs font-bold uppercase tracking-[0.18em] text-forest-500">
          {t("eyebrow")}
        </p>

        <h1 className="text-3xl font-bold tracking-tight text-forest-900 sm:text-4xl">
          {t("title")}
        </h1>

        <p className="mt-3 text-[15px] leading-relaxed text-forest-900/65">
          {t("description")}
        </p>
      </div>

      <ScrappingPanel />
    </PageShell>
  );
}

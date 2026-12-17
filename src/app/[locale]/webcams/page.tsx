import Link from "next/link";

import { getLocale, getTranslations } from "next-intl/server";

import { Plus, Radar } from "lucide-react";

import { PageShell } from "@/components/layout/page-shell";
import { BackendNotice } from "@/components/webcams/backend-notice";
import { WebcamTable } from "@/components/webcams/webcam-table";

import { getWebcamList } from "@/features/webcams/api/getWebcamList";
import { loadSafely } from "@/features/webcams/api/loadSafely";

export default async function WebcamsPage() {
  const t = await getTranslations("webcams.webcamList");
  const locale = await getLocale();
  const { data: webcams, failed } = await loadSafely(getWebcamList, []);

  return (
    <PageShell
      actions={
        <>
          <Link
            className="flex h-10 items-center gap-2 rounded-full bg-white px-4 text-sm font-semibold text-forest-800 shadow-sm ring-1 ring-black/5 transition-colors hover:bg-forest-50"
            href={`/${locale}/scrapping`}
          >
            <Radar className="size-4" />

            {t("scrapLink")}
          </Link>

          <Link
            className="flex h-10 items-center gap-2 rounded-full bg-forest-700 px-4 text-sm font-semibold text-cream shadow-sm transition-colors hover:bg-forest-800"
            href={`/${locale}/webcams/new`}
          >
            <Plus className="size-4" />

            {t("addLink")}
          </Link>
        </>
      }
      className="max-w-7xl"
      description={t("description")}
      eyebrow={t("eyebrow")}
      title={t("title")}
    >
      {failed && <BackendNotice className="mb-4" />}

      <WebcamTable webcams={webcams} />
    </PageShell>
  );
}

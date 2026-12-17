import { getTranslations } from "next-intl/server";

import { PageShell } from "@/components/layout/page-shell";
import { BackendNotice } from "@/components/webcams/backend-notice";
import { WebcamSwipeDeck } from "@/components/webcams/webcam-swipe-deck";

import { getWebcamList } from "@/features/webcams/api/getWebcamList";
import { loadSafely } from "@/features/webcams/api/loadSafely";

export default async function TinderPage() {
  const t = await getTranslations("tinder");
  const { data, failed } = await loadSafely(getWebcamList, []);
  const candidates = data.filter(
    (webcam) => webcam.integrationStatus.code === "EVALUATION",
  );

  return (
    <PageShell className="max-w-3xl">
      <div className="mx-auto mb-8 max-w-xl text-center">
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

      {failed && <BackendNotice className="mx-auto mb-6 max-w-md" />}

      <WebcamSwipeDeck webcams={candidates} />
    </PageShell>
  );
}

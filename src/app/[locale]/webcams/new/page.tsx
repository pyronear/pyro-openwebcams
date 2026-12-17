import { getTranslations } from "next-intl/server";

import { PageShell } from "@/components/layout/page-shell";
import { WebcamForm } from "@/components/webcams/webcam-form";

import { createWebcam } from "../action";

export default async function NewWebcamPage() {
  const t = await getTranslations("webcams.webcamCreation");

  return (
    <PageShell
      className="max-w-2xl"
      description={t("description")}
      eyebrow={t("eyebrow")}
      title={t("title")}
    >
      <div className="rounded-3xl bg-white p-6 shadow-float sm:p-8">
        <WebcamForm action={createWebcam} />
      </div>
    </PageShell>
  );
}

import { useTranslations } from "next-intl";

import { CloudOff } from "lucide-react";

import { cn } from "@/lib/utils";

/** Shown when the FastAPI backend could not be reached. */
export const BackendNotice = ({ className }: { className?: string }) => {
  const t = useTranslations("common.backendError");

  return (
    <div
      className={cn(
        "flex items-start gap-3 rounded-2xl border border-amber-200 bg-amber-50/95 px-4 py-3 text-sm text-amber-900 shadow-float backdrop-blur",
        className,
      )}
      role="status"
    >
      <CloudOff className="mt-0.5 size-4 shrink-0" />

      <div>
        <p className="font-semibold">{t("title")}</p>

        <p className="text-amber-900/75">{t("description")}</p>
      </div>
    </div>
  );
};

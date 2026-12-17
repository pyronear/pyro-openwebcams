"use client";

import { useTranslations } from "next-intl";

import { cn } from "@/lib/utils";

import { ActivityStatus } from "@/types/webcam-types";

const pill =
  "inline-flex items-center gap-1.5 whitespace-nowrap rounded-full px-2.5 py-0.5 text-[11px] font-semibold";

const ACTIVITY_STYLES: Record<ActivityStatus, string> = {
  ACTIVE: "bg-emerald-100 text-emerald-800",
  INACTIVE: "bg-rose-100 text-rose-800",
  SUSPECTED_INACTIVE: "bg-amber-100 text-amber-800",
};

const ACTIVITY_DOTS: Record<ActivityStatus, string> = {
  ACTIVE: "bg-emerald-500",
  INACTIVE: "bg-rose-500",
  SUSPECTED_INACTIVE: "bg-amber-500",
};

export const ActivityBadge = ({
  status,
}: {
  status: ActivityStatus | null | undefined;
}) => {
  const t = useTranslations("webcams.webcamList.activityStatus");
  const tCommon = useTranslations("common");

  if (!status) {
    return (
      <span className={cn(pill, "bg-stone-100 text-stone-500")}>
        <span className="size-1.5 rounded-full bg-stone-400" />

        {tCommon("unknown")}
      </span>
    );
  }

  return (
    <span className={cn(pill, ACTIVITY_STYLES[status])}>
      <span
        className={cn(
          "size-1.5 rounded-full",
          ACTIVITY_DOTS[status],
          status === "ACTIVE" && "animate-pulse",
        )}
      />

      {t(status)}
    </span>
  );
};

export const INTEGRATION_STYLES: Record<string, string> = {
  EVALUATION: "bg-ember/20 text-amber-900",
  INTEGRATED: "bg-forest-100 text-forest-800",
  REJECTED: "bg-stone-200 text-stone-600",
};

export const IntegrationBadge = ({
  code,
  labelKey,
}: {
  code: string;
  labelKey: string;
}) => {
  const t = useTranslations("db");

  return (
    <span
      className={cn(
        pill,
        INTEGRATION_STYLES[code] ?? "bg-stone-100 text-stone-600",
      )}
    >
      {t(labelKey)}
    </span>
  );
};

"use client";

import { useMemo, useState } from "react";

import { useFormatter, useTranslations } from "next-intl";

import { ExternalLink, Search, Video } from "lucide-react";

import { Input } from "@/components/ui/input";

import { cn } from "@/lib/utils";

import { WebcamWithStatus } from "@/types/webcam-types";

import { ActivityBadge, IntegrationBadge } from "./webcam-badges";

const STATUS_FILTERS = ["ALL", "INTEGRATED", "EVALUATION", "REJECTED"] as const;

type StatusFilter = (typeof STATUS_FILTERS)[number];

const STATUS_FILTER_KEYS: Record<StatusFilter, string> = {
  ALL: "all",
  EVALUATION: "evaluation",
  INTEGRATED: "integrated",
  REJECTED: "rejected",
};

type WebcamTableProps = {
  webcams: WebcamWithStatus[];
};

export const WebcamTable = ({ webcams }: WebcamTableProps) => {
  const t = useTranslations("webcams.webcamList");
  const tHome = useTranslations("home.map.type");
  const format = useFormatter();
  const [query, setQuery] = useState("");
  const [status, setStatus] = useState<StatusFilter>("ALL");

  const counts = useMemo(() => {
    const result: Record<StatusFilter, number> = {
      ALL: webcams.length,
      EVALUATION: 0,
      INTEGRATED: 0,
      REJECTED: 0,
    };

    webcams.forEach((webcam) => {
      const code = webcam.integrationStatus.code as StatusFilter;

      if (code in result) {
        result[code] += 1;
      }
    });

    return result;
  }, [webcams]);

  const visible = useMemo(() => {
    const needle = query.trim().toLowerCase();

    return webcams.filter(
      (webcam) =>
        (status === "ALL" || webcam.integrationStatus.code === status) &&
        (!needle ||
          webcam.name.toLowerCase().includes(needle) ||
          webcam.url?.toLowerCase().includes(needle)),
    );
  }, [query, status, webcams]);

  const number = (value: number | null, suffix = "") =>
    value === null ? "—" : `${format.number(value)}${suffix}`;

  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
        <div className="flex flex-wrap gap-1.5">
          {STATUS_FILTERS.map((filter) => (
            <button
              aria-pressed={status === filter}
              className={cn(
                "flex items-center gap-2 rounded-full px-3.5 py-1.5 text-[13px] font-semibold transition-colors",
                status === filter
                  ? "bg-forest-700 text-cream shadow-sm"
                  : "bg-white text-forest-900/60 ring-1 ring-black/5 hover:text-forest-900",
              )}
              key={filter}
              onClick={() => setStatus(filter)}
              type="button"
            >
              {t(`filters.${STATUS_FILTER_KEYS[filter]}`)}

              <span
                className={cn(
                  "rounded-full px-1.5 text-[11px]",
                  status === filter
                    ? "bg-cream/20"
                    : "bg-stone-100 text-forest-900/50",
                )}
              >
                {counts[filter]}
              </span>
            </button>
          ))}
        </div>

        <div className="relative md:w-72">
          <Search className="absolute left-3.5 top-1/2 size-4 -translate-y-1/2 text-forest-900/35" />

          <Input
            aria-label={t("searchPlaceholder")}
            className="h-10 rounded-full border-transparent bg-white pl-10 shadow-sm ring-1 ring-black/5 focus-visible:ring-forest-500/40 focus-visible:ring-offset-0"
            onChange={(event) => setQuery(event.target.value)}
            placeholder={t("searchPlaceholder")}
            type="search"
            value={query}
          />
        </div>
      </div>

      <div className="overflow-hidden rounded-3xl bg-white shadow-float ring-1 ring-black/5">
        <div className="overflow-x-auto">
          <table className="w-full min-w-[920px] text-left text-sm">
            <thead>
              <tr className="whitespace-nowrap border-b border-stone-100 text-[11px] font-bold uppercase tracking-wider text-forest-900/45">
                <th className="px-5 py-3.5">{t("tableHeader.name")}</th>

                <th className="px-3 py-3.5">
                  {t("tableHeader.integrationStatus")}
                </th>

                <th className="px-3 py-3.5">
                  {t("tableHeader.activityStatus")}
                </th>

                <th className="px-3 py-3.5">{t("tableHeader.mediaType")}</th>

                <th className="px-3 py-3.5 text-right">
                  {t("tableHeader.refreshMinutes")}
                </th>

                <th className="px-3 py-3.5 text-right">
                  {t("tableHeader.angleOfView")}
                </th>

                <th className="px-3 py-3.5 text-right">
                  {t("tableHeader.elevation")}
                </th>

                <th className="px-5 py-3.5 text-right">
                  {t("tableHeader.coordinates")}
                </th>
              </tr>
            </thead>

            <tbody>
              {visible.map((webcam) => (
                <tr
                  className="border-b border-stone-100 transition-colors last:border-0 hover:bg-forest-50/60"
                  key={webcam.id}
                >
                  <td className="px-5 py-3">
                    <div className="flex items-center gap-3">
                      <span className="flex size-9 shrink-0 items-center justify-center rounded-xl bg-forest-100 text-forest-700">
                        <Video className="size-4" />
                      </span>

                      <div className="min-w-0">
                        {webcam.url ? (
                          <a
                            className="group flex items-center gap-1 font-semibold text-forest-900 hover:text-forest-600"
                            href={webcam.url}
                            rel="noopener noreferrer"
                            target="_blank"
                          >
                            <span className="truncate">{webcam.name}</span>

                            <ExternalLink className="size-3 shrink-0 opacity-0 transition-opacity group-hover:opacity-100" />
                          </a>
                        ) : (
                          <span className="font-semibold text-forest-900">
                            {webcam.name}
                          </span>
                        )}

                        <p className="text-xs text-forest-900/45">
                          {tHome(webcam.cameraType)}
                        </p>
                      </div>
                    </div>
                  </td>

                  <td className="p-3">
                    <IntegrationBadge
                      code={webcam.integrationStatus.code}
                      labelKey={webcam.integrationStatus.labelKey}
                    />
                  </td>

                  <td className="p-3">
                    <ActivityBadge status={webcam.activityStatus} />
                  </td>

                  <td className="p-3 text-forest-900/70">
                    {webcam.mediaType
                      ? t(`mediaType.${webcam.mediaType}`)
                      : "—"}
                  </td>

                  <td className="p-3 text-right tabular-nums text-forest-900/70">
                    {number(webcam.refreshMinutes, " min")}
                  </td>

                  <td className="p-3 text-right tabular-nums text-forest-900/70">
                    {number(webcam.angleOfView, "°")}
                  </td>

                  <td className="p-3 text-right tabular-nums text-forest-900/70">
                    {number(webcam.elevation, " m")}
                  </td>

                  <td className="px-5 py-3 text-right font-mono text-xs tabular-nums text-forest-900/55">
                    {`${webcam.latitude.toFixed(4)}, ${webcam.longitude.toFixed(4)}`}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {visible.length === 0 && (
          <p className="px-5 py-12 text-center text-sm text-forest-900/50">
            {t("empty")}
          </p>
        )}
      </div>
    </div>
  );
};

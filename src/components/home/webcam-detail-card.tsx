"use client";

import { ReactNode } from "react";

import { useFormatter, useTranslations } from "next-intl";

import {
  Compass,
  ExternalLink,
  MapPin,
  Mountain,
  RefreshCw,
  X,
} from "lucide-react";

import {
  ActivityBadge,
  IntegrationBadge,
} from "@/components/webcams/webcam-badges";
import { WebcamSnapshot } from "@/components/webcams/webcam-snapshot";

import { cn } from "@/lib/utils";

import { MapWebcam } from "@/types/home-webcam-types";

const Fact = ({
  icon,
  label,
  value,
}: {
  icon: ReactNode;
  label: string;
  value: string;
}) => (
  <div className="flex flex-col gap-1">
    <dt className="flex items-center gap-1 text-[11px] font-medium text-forest-900/50">
      {icon}

      {label}
    </dt>

    <dd className="text-[13px] font-bold text-forest-900">{value}</dd>
  </div>
);

type WebcamDetailCardProps = {
  className?: string;
  onClose: () => void;
  webcam: MapWebcam;
};

export const WebcamDetailCard = ({
  className,
  onClose,
  webcam,
}: WebcamDetailCardProps) => {
  const t = useTranslations("home.card");
  const tWebcams = useTranslations("webcams.webcamList");
  const format = useFormatter();

  const coordinate = (value: number, positive: string, negative: string) =>
    `${format.number(Math.abs(value), { maximumFractionDigits: 4 })}° ${
      value >= 0 ? positive : negative
    }`;

  const refresh =
    webcam.mediaType === "LIVE"
      ? t("live")
      : webcam.refreshMinutes
        ? t("everyMinutes", { count: webcam.refreshMinutes })
        : "—";

  return (
    <article
      className={cn(
        "flex animate-fade-up flex-col overflow-hidden rounded-3xl bg-white shadow-float ring-1 ring-black/5",
        className,
      )}
    >
      <div className="flex items-start justify-between gap-3 px-5 pt-5">
        <div className="min-w-0">
          <p className="text-[10px] font-bold uppercase tracking-[0.18em] text-forest-900/45">
            {t("eyebrow")}
          </p>

          <h2 className="mt-1 truncate text-xl font-bold text-forest-900">
            {webcam.name}
          </h2>
        </div>

        <div className="flex shrink-0 items-center gap-2">
          <ActivityBadge status={webcam.activityStatus} />

          <button
            aria-label={t("close")}
            className="rounded-full p-1 text-forest-900/40 transition-colors hover:bg-stone-100 hover:text-forest-900"
            onClick={onClose}
            type="button"
          >
            <X className="size-4" />
          </button>
        </div>
      </div>

      {webcam.url && (
        <div className="px-5 pt-3">
          <p className="text-[11px] font-medium text-forest-900/50">
            {t("url")}
          </p>

          <a
            className="block truncate text-[13px] font-semibold text-forest-700 underline-offset-2 hover:underline"
            href={webcam.url}
            rel="noopener noreferrer"
            target="_blank"
          >
            {webcam.url}
          </a>
        </div>
      )}

      <div className="px-5 pt-4">
        <WebcamSnapshot
          className="aspect-[16/9]"
          id={webcam.id}
          sizes="(max-width: 640px) 92vw, 320px"
        >
          {webcam.url && (
            <a
              className="absolute right-2 top-2 flex items-center gap-1 rounded-full bg-white/85 px-2.5 py-1 text-[11px] font-semibold text-forest-800 shadow-sm backdrop-blur transition-colors hover:bg-white"
              href={webcam.url}
              rel="noopener noreferrer"
              target="_blank"
            >
              {t("openStream")}

              <ExternalLink className="size-3" />
            </a>
          )}
        </WebcamSnapshot>

        <div className="mt-2 flex flex-wrap items-center gap-1.5">
          <IntegrationBadge
            code={webcam.integrationStatus.code}
            labelKey={webcam.integrationStatus.labelKey}
          />

          <span className="rounded-full bg-stone-100 px-2.5 py-0.5 text-[11px] font-semibold text-stone-600">
            {t(`type.${webcam.cameraType}`)}
          </span>

          {webcam.mediaType && (
            <span className="rounded-full bg-stone-100 px-2.5 py-0.5 text-[11px] font-semibold text-stone-600">
              {tWebcams(`mediaType.${webcam.mediaType}`)}
            </span>
          )}
        </div>
      </div>

      <dl className="mt-4 grid grid-cols-2 gap-4 border-t border-stone-100 px-5 py-4">
        <Fact
          icon={<RefreshCw className="size-3" />}
          label={t("refresh")}
          value={refresh}
        />

        <Fact
          icon={<Compass className="size-3" />}
          label={t("angle")}
          value={
            webcam.angleOfView === null
              ? "—"
              : `${format.number(webcam.angleOfView)}°`
          }
        />

        <Fact
          icon={<MapPin className="size-3" />}
          label={t("coordinates")}
          value={`${coordinate(webcam.latitude, t("north"), t("south"))} · ${coordinate(
            webcam.longitude,
            t("east"),
            t("west"),
          )}`}
        />

        <Fact
          icon={<Mountain className="size-3" />}
          label={t("elevation")}
          value={
            webcam.elevation === null
              ? "—"
              : `${format.number(webcam.elevation)} m`
          }
        />
      </dl>
    </article>
  );
};

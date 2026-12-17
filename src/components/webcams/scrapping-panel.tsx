"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { useRouter } from "next/navigation";

import { useFormatter, useTranslations } from "next-intl";

import {
  CheckCircle2,
  ChevronDown,
  Loader2,
  TriangleAlert,
} from "lucide-react";

import type { ScrappingJobState, ScrappingSource } from "@/lib/scrappingRunner";
import { cn } from "@/lib/utils";

const POLL_INTERVAL_MS = 2000;
const SOURCES: ScrappingSource[] = ["savoie", "skaping", "france-montagnes"];

export const ScrappingPanel = () => {
  const t = useTranslations("webcams.scrapping");
  const format = useFormatter();
  const router = useRouter();
  const [source, setSource] = useState<ScrappingSource>("savoie");
  const [job, setJob] = useState<ScrappingJobState | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [requestError, setRequestError] = useState<string | null>(null);
  const [showLogs, setShowLogs] = useState(false);
  const prevStatusRef = useRef<string | null>(null);

  const applyJobState = useCallback(
    (nextJob: ScrappingJobState) => {
      const prevStatus = prevStatusRef.current;

      prevStatusRef.current = nextJob.status;
      setJob(nextJob);

      if (prevStatus === "running" && nextJob.status !== "running") {
        router.refresh();
      }
    },
    [router],
  );

  const fetchStatus = useCallback(async () => {
    try {
      const response = await fetch("/api/scrapping", { cache: "no-store" });

      if (response.ok) {
        applyJobState((await response.json()) as ScrappingJobState);
      }
    } catch {
      // Ignore transient polling failures; the next interval retries.
    }
  }, [applyJobState]);

  useEffect(() => {
    void fetchStatus();
  }, [fetchStatus]);

  useEffect(() => {
    if (job?.status !== "running") {
      return undefined;
    }

    const timer = setInterval(() => void fetchStatus(), POLL_INTERVAL_MS);

    return () => clearInterval(timer);
  }, [fetchStatus, job?.status]);

  const handleLaunch = async () => {
    setIsSubmitting(true);
    setRequestError(null);

    try {
      const response = await fetch("/api/scrapping", {
        body: JSON.stringify({ source }),
        headers: { "Content-Type": "application/json" },
        method: "POST",
      });
      const data = (await response.json()) as {
        error?: string;
        job?: ScrappingJobState;
      };

      if (data.job) {
        applyJobState(data.job);
      }

      if (!response.ok && response.status !== 409) {
        setRequestError(t("requestError"));
      }
    } catch {
      setRequestError(t("requestError"));
    } finally {
      setIsSubmitting(false);
    }
  };

  const isRunning = job?.status === "running";
  const isBusy = isRunning || isSubmitting;
  const lastLog = job?.recentLogs[job.recentLogs.length - 1];
  const time = (value: string | null) =>
    value
      ? format.dateTime(new Date(value), {
          dateStyle: "medium",
          timeStyle: "short",
        })
      : null;

  return (
    <div className="flex flex-col items-center gap-10">
      <div
        aria-label={t("sourceLabel")}
        className="flex flex-wrap justify-center gap-1 rounded-2xl bg-white/70 p-1.5 shadow-sm ring-1 ring-black/5"
        role="radiogroup"
      >
        {SOURCES.map((value) => (
          <button
            aria-checked={source === value}
            className={cn(
              "rounded-xl px-4 py-2 text-[13px] font-semibold transition-colors disabled:cursor-not-allowed",
              source === value
                ? "bg-forest-700 text-cream shadow-sm"
                : "text-forest-900/60 hover:bg-white hover:text-forest-900",
            )}
            disabled={isBusy}
            key={value}
            onClick={() => setSource(value)}
            role="radio"
            type="button"
          >
            {t(`sources.${value}`)}
          </button>
        ))}
      </div>

      <button
        className={cn(
          "relative flex h-24 min-w-[280px] items-center justify-center gap-3 rounded-2xl bg-forest-700 px-14 text-3xl font-extrabold tracking-[0.2em] text-cream shadow-[0_18px_40px_-12px_rgba(14,32,27,0.55)] transition-all",
          "hover:-translate-y-0.5 hover:bg-forest-800 active:translate-y-0 disabled:cursor-wait disabled:hover:translate-y-0",
          isRunning && "bg-forest-800",
        )}
        disabled={isBusy}
        onClick={handleLaunch}
        type="button"
      >
        {isBusy && <Loader2 className="size-7 animate-spin" />}

        {isRunning ? t("runningShort") : t("bigButton")}

        {isRunning && (
          <span className="absolute inset-0 animate-pulse rounded-2xl ring-4 ring-ember/50" />
        )}
      </button>

      <div className="w-full max-w-xl">
        {requestError && (
          <StatusCard tone="error">
            <TriangleAlert className="size-5 shrink-0" />

            <p className="font-semibold">{requestError}</p>
          </StatusCard>
        )}

        {!requestError && isRunning && (
          <StatusCard tone="info">
            <Loader2 className="size-5 shrink-0 animate-spin" />

            <div className="min-w-0">
              <p className="font-semibold">
                {t("runningStatus", {
                  step: job.currentStep ?? job.source ?? source,
                })}
              </p>

              {lastLog && (
                <p className="mt-1 truncate font-mono text-xs opacity-70">
                  {lastLog}
                </p>
              )}
            </div>
          </StatusCard>
        )}

        {!requestError && job?.status === "success" && (
          <StatusCard tone="success">
            <CheckCircle2 className="size-5 shrink-0" />

            <div className="min-w-0">
              <p className="font-semibold">{t("successStatus")}</p>

              {job.finishedAt && (
                <p className="text-xs opacity-70">
                  {t("finishedAt", { date: time(job.finishedAt) ?? "" })}
                </p>
              )}

              {job.summaries.length > 0 && (
                <ul className="mt-2 space-y-0.5 font-mono text-xs">
                  {job.summaries.map((line) => (
                    <li key={line}>{line}</li>
                  ))}
                </ul>
              )}
            </div>
          </StatusCard>
        )}

        {!requestError && job?.status === "error" && (
          <StatusCard tone="error">
            <TriangleAlert className="size-5 shrink-0" />

            <p className="font-semibold">
              {t("errorStatus", { error: job.error ?? "unknown" })}
            </p>
          </StatusCard>
        )}

        {!requestError && (!job || job.status === "idle") && (
          <p className="text-center text-sm text-forest-900/50">
            {t("idleStatus")}
          </p>
        )}

        {job && job.recentLogs.length > 0 && (
          <div className="mt-4">
            <button
              aria-expanded={showLogs}
              className="mx-auto flex items-center gap-1 text-xs font-semibold text-forest-900/50 hover:text-forest-900"
              onClick={() => setShowLogs((open) => !open)}
              type="button"
            >
              {t("logs")}

              <ChevronDown
                className={cn(
                  "size-3.5 transition-transform",
                  showLogs && "rotate-180",
                )}
              />
            </button>

            {showLogs && (
              <pre className="mt-3 max-h-72 overflow-auto rounded-2xl bg-forest-950 p-4 font-mono text-[11px] leading-relaxed text-forest-100 shadow-float">
                {job.recentLogs.join("\n")}
              </pre>
            )}
          </div>
        )}
      </div>
    </div>
  );
};

const TONES = {
  error: "bg-rose-50 text-rose-800 ring-rose-200",
  info: "bg-white text-forest-800 ring-black/5",
  success: "bg-emerald-50 text-emerald-800 ring-emerald-200",
};

const StatusCard = ({
  children,
  tone,
}: {
  children: React.ReactNode;
  tone: keyof typeof TONES;
}) => (
  <div
    className={cn(
      "flex animate-fade-up items-start gap-3 rounded-2xl px-5 py-4 text-sm shadow-sm ring-1",
      TONES[tone],
    )}
    role="status"
  >
    {children}
  </div>
);

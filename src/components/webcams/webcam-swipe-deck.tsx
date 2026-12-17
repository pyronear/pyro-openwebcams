"use client";

import { PointerEvent, useCallback, useEffect, useRef, useState } from "react";

import { useFormatter, useTranslations } from "next-intl";

import {
  Check,
  Compass,
  ExternalLink,
  Info,
  MapPin,
  Mountain,
  RefreshCw,
  RotateCcw,
  SkipForward,
  X,
} from "lucide-react";

import { cn } from "@/lib/utils";

import { WebcamWithStatus } from "@/types/webcam-types";

import { ActivityBadge } from "./webcam-badges";
import { WebcamSnapshot } from "./webcam-snapshot";

type Decision = "keep" | "reject" | "skip";

const SWIPE_THRESHOLD = 110;
const EXIT_DISTANCE = 640;

type SwipeDeckProps = {
  webcams: WebcamWithStatus[];
};

/**
 * Tinder-like review of the webcams waiting for evaluation. Decisions stay
 * in the browser for now: nothing is sent to the backend.
 */
export const WebcamSwipeDeck = ({ webcams }: SwipeDeckProps) => {
  const t = useTranslations("tinder");
  const [index, setIndex] = useState(0);
  const [decisions, setDecisions] = useState<Record<string, Decision>>({});
  const [drag, setDrag] = useState(0);
  const [leaving, setLeaving] = useState<Decision | null>(null);
  const [isDragging, setIsDragging] = useState(false);
  const startX = useRef<number | null>(null);

  const current = webcams[index];
  const done = index >= webcams.length;

  const decide = useCallback(
    (decision: Decision) => {
      if (!current || leaving) {
        return;
      }

      setLeaving(decision);
      setDecisions((prev) => ({ ...prev, [current.id]: decision }));
      window.setTimeout(() => {
        setIndex((value) => value + 1);
        setLeaving(null);
        setDrag(0);
      }, 260);
    },
    [current, leaving],
  );

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "ArrowRight") decide("keep");

      if (event.key === "ArrowLeft") decide("reject");

      if (event.key === "ArrowDown") decide("skip");
    };

    window.addEventListener("keydown", onKey);

    return () => window.removeEventListener("keydown", onKey);
  }, [decide]);

  const onPointerDown = (event: PointerEvent<HTMLDivElement>) => {
    if ((event.target as HTMLElement).closest("a, button")) {
      return;
    }

    startX.current = event.clientX;
    setIsDragging(true);
    event.currentTarget.setPointerCapture(event.pointerId);
  };

  const onPointerMove = (event: PointerEvent<HTMLDivElement>) => {
    if (startX.current !== null) {
      setDrag(event.clientX - startX.current);
    }
  };

  const onPointerUp = () => {
    if (startX.current === null) {
      return;
    }

    startX.current = null;
    setIsDragging(false);

    if (drag > SWIPE_THRESHOLD) {
      decide("keep");
    } else if (drag < -SWIPE_THRESHOLD) {
      decide("reject");
    } else {
      setDrag(0);
    }
  };

  const restart = () => {
    setIndex(0);
    setDecisions({});
    setDrag(0);
  };

  if (webcams.length === 0) {
    return (
      <div className="mx-auto max-w-md rounded-3xl bg-white p-10 text-center shadow-float">
        <p className="text-lg font-bold text-forest-900">{t("empty.title")}</p>

        <p className="mt-2 text-sm text-forest-900/60">
          {t("empty.description")}
        </p>
      </div>
    );
  }

  if (done) {
    const values = Object.values(decisions);
    const count = (decision: Decision) =>
      values.filter((value) => value === decision).length;

    return (
      <div className="mx-auto max-w-md animate-fade-up rounded-3xl bg-white p-8 text-center shadow-float">
        <p className="text-xl font-bold text-forest-900">{t("done.title")}</p>

        <div className="mt-6 grid grid-cols-3 gap-3">
          {(["keep", "skip", "reject"] as const).map((decision) => (
            <div className="rounded-2xl bg-stone-50 py-3" key={decision}>
              <p className="text-2xl font-bold text-forest-800">
                {count(decision)}
              </p>

              <p className="text-xs text-forest-900/55">
                {t(`decisions.${decision}`)}
              </p>
            </div>
          ))}
        </div>

        <button
          className="mx-auto mt-6 flex items-center gap-2 rounded-full bg-forest-700 px-5 py-2.5 text-sm font-semibold text-cream hover:bg-forest-800"
          onClick={restart}
          type="button"
        >
          <RotateCcw className="size-4" />

          {t("done.restart")}
        </button>
      </div>
    );
  }

  const offset =
    leaving === "keep"
      ? EXIT_DISTANCE
      : leaving === "reject"
        ? -EXIT_DISTANCE
        : drag;
  const keepOpacity = Math.min(Math.max(offset / SWIPE_THRESHOLD, 0), 1);
  const rejectOpacity = Math.min(Math.max(-offset / SWIPE_THRESHOLD, 0), 1);

  return (
    <div className="mx-auto flex w-full max-w-md flex-col items-center gap-6">
      <div className="flex w-full items-center gap-3">
        <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-forest-900/10">
          <div
            className="h-full rounded-full bg-forest-600 transition-all"
            style={{ width: `${(index / webcams.length) * 100}%` }}
          />
        </div>

        <span className="text-xs font-semibold tabular-nums text-forest-900/55">
          {`${index + 1} / ${webcams.length}`}
        </span>
      </div>

      <div className="relative h-[440px] w-full">
        {webcams
          .slice(index + 1, index + 3)
          .reverse()
          .map((webcam, position, stack) => {
            const depth = stack.length - position;

            return (
              <div
                aria-hidden
                className="absolute inset-0 rounded-3xl bg-white shadow-float ring-1 ring-black/5 transition-transform"
                key={webcam.id}
                style={{
                  transform: `translateY(${depth * 12}px) scale(${1 - depth * 0.04})`,
                }}
              />
            );
          })}

        <div
          className={cn(
            "absolute inset-0 cursor-grab touch-pan-y select-none active:cursor-grabbing",
            !isDragging &&
              "transition-[transform,opacity] duration-300 ease-out",
            leaving === "skip" && "translate-y-10 opacity-0",
          )}
          key={current.id}
          onPointerCancel={onPointerUp}
          onPointerDown={onPointerDown}
          onPointerMove={onPointerMove}
          onPointerUp={onPointerUp}
          style={
            leaving === "skip"
              ? undefined
              : {
                  transform: `translateX(${offset}px) rotate(${offset / 22}deg)`,
                }
          }
        >
          <SwipeCard webcam={current} />

          <span
            className="absolute left-6 top-8 -rotate-12 rounded-xl border-4 border-emerald-500 px-3 py-1 text-2xl font-black uppercase tracking-widest text-emerald-500"
            style={{ opacity: keepOpacity }}
          >
            {t("stamps.keep")}
          </span>

          <span
            className="absolute right-6 top-8 rotate-12 rounded-xl border-4 border-rose-500 px-3 py-1 text-2xl font-black uppercase tracking-widest text-rose-500"
            style={{ opacity: rejectOpacity }}
          >
            {t("stamps.reject")}
          </span>
        </div>
      </div>

      <div className="mt-2 flex items-center gap-5">
        <RoundButton
          className="size-16 text-rose-500 hover:bg-rose-50"
          label={t("decisions.reject")}
          onClick={() => decide("reject")}
        >
          <X className="size-7" strokeWidth={3} />
        </RoundButton>

        <RoundButton
          className="size-12 text-forest-900/50 hover:bg-stone-50"
          label={t("decisions.skip")}
          onClick={() => decide("skip")}
        >
          <SkipForward className="size-5" />
        </RoundButton>

        <RoundButton
          className="size-16 text-emerald-600 hover:bg-emerald-50"
          label={t("decisions.keep")}
          onClick={() => decide("keep")}
        >
          <Check className="size-7" strokeWidth={3} />
        </RoundButton>
      </div>

      <p className="flex items-center gap-1.5 text-center text-xs text-forest-900/45">
        <Info className="size-3.5" />

        {t("hint")}
      </p>
    </div>
  );
};

const RoundButton = ({
  children,
  className,
  label,
  onClick,
}: {
  children: React.ReactNode;
  className: string;
  label: string;
  onClick: () => void;
}) => (
  <button
    aria-label={label}
    className={cn(
      "flex items-center justify-center rounded-full bg-white shadow-float ring-1 ring-black/5 transition-transform hover:scale-110 active:scale-95",
      className,
    )}
    onClick={onClick}
    title={label}
    type="button"
  >
    {children}
  </button>
);

const SwipeCard = ({ webcam }: { webcam: WebcamWithStatus }) => {
  const t = useTranslations("home.card");
  const tTypes = useTranslations("home.map.type");
  const format = useFormatter();

  const facts = [
    {
      icon: <RefreshCw className="size-3" />,
      label: t("refresh"),
      value:
        webcam.mediaType === "LIVE"
          ? t("live")
          : webcam.refreshMinutes
            ? t("everyMinutes", { count: webcam.refreshMinutes })
            : "—",
    },
    {
      icon: <Compass className="size-3" />,
      label: t("angle"),
      value: `${format.number(webcam.angleOfView)}°`,
    },
    {
      icon: <MapPin className="size-3" />,
      label: t("coordinates"),
      value: `${webcam.latitude.toFixed(3)}, ${webcam.longitude.toFixed(3)}`,
    },
    {
      icon: <Mountain className="size-3" />,
      label: t("elevation"),
      value:
        webcam.elevation === null
          ? "—"
          : `${format.number(webcam.elevation)} m`,
    },
  ];

  return (
    <article className="flex size-full flex-col overflow-hidden rounded-3xl bg-white shadow-float ring-1 ring-black/5">
      <WebcamSnapshot
        className="h-48 shrink-0 rounded-none"
        id={webcam.id}
        sizes="448px"
      >
        <div className="absolute left-4 top-4">
          <ActivityBadge status={webcam.activityStatus} />
        </div>
      </WebcamSnapshot>

      <div className="flex flex-1 flex-col p-6">
        <p className="text-[10px] font-bold uppercase tracking-[0.18em] text-forest-500">
          {tTypes(webcam.cameraType)}
        </p>

        <h2 className="mt-1 text-2xl font-bold text-forest-900">
          {webcam.name}
        </h2>

        {webcam.url && (
          <a
            className="mt-1 flex items-center gap-1 truncate text-[13px] font-semibold text-forest-600 hover:underline"
            href={webcam.url}
            rel="noopener noreferrer"
            target="_blank"
          >
            <span className="truncate">{webcam.url}</span>

            <ExternalLink className="size-3 shrink-0" />
          </a>
        )}

        <dl className="mt-auto grid grid-cols-2 gap-4 border-t border-stone-100 pt-4">
          {facts.map((fact) => (
            <div key={fact.label}>
              <dt className="flex items-center gap-1 text-[11px] font-medium text-forest-900/50">
                {fact.icon}

                {fact.label}
              </dt>

              <dd className="text-[13px] font-bold text-forest-900">
                {fact.value}
              </dd>
            </div>
          ))}
        </dl>
      </div>
    </article>
  );
};

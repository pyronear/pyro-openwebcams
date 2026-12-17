"use client";

import { useCallback, useEffect, useMemo, useState } from "react";

import dynamic from "next/dynamic";

import { useTranslations } from "next-intl";

import { WebcamFormState } from "@/app/[locale]/webcams/types";
import { ChevronDown, Loader2, MousePointerClick, Plus, X } from "lucide-react";

import { BackendNotice } from "@/components/webcams/backend-notice";
import { WebcamForm } from "@/components/webcams/webcam-form";

import { cn } from "@/lib/utils";

import {
  CameraType,
  IntegrationStatusCode,
  MapWebcam,
  PickedPosition,
} from "@/types/home-webcam-types";

import { WebcamDetailCard } from "./webcam-detail-card";

const WebcamMapCanvas = dynamic(
  () =>
    import("@/components/home/webcam-map-canvas").then(
      (mod) => mod.WebcamMapCanvas,
    ),
  {
    loading: () => (
      <div className="flex size-full items-center justify-center bg-[#e9ece4]">
        <Loader2 className="size-6 animate-spin text-forest-600" />
      </div>
    ),
    ssr: false,
  },
);

const STATUS_CODES: IntegrationStatusCode[] = [
  "INTEGRATED",
  "EVALUATION",
  "REJECTED",
];
const CAMERA_TYPES: CameraType[] = ["PYRONEAR", "COMMUNAUTAIRE"];

const STATUS_LABEL_KEYS: Record<IntegrationStatusCode, string> = {
  EVALUATION: "integrationStatus.evaluation",
  INTEGRATED: "integrationStatus.integrated",
  REJECTED: "integrationStatus.rejected",
};

const STATUS_DOTS: Record<IntegrationStatusCode, string> = {
  EVALUATION: "bg-ember",
  INTEGRATED: "bg-forest-500",
  REJECTED: "bg-stone-400",
};

type ChipProps = {
  active: boolean;
  dot?: string;
  label: string;
  onClick: () => void;
};

const FilterChip = ({ active, dot, label, onClick }: ChipProps) => (
  <button
    aria-pressed={active}
    className={cn(
      "flex items-center gap-1.5 rounded-full px-3 py-1.5 text-xs font-semibold transition-all",
      active
        ? "bg-forest-700 text-cream shadow-sm"
        : "bg-stone-100 text-forest-900/60 hover:bg-stone-200",
    )}
    onClick={onClick}
    type="button"
  >
    {dot && (
      <span
        className={cn(
          "size-2 rounded-full",
          dot,
          active && "ring-2 ring-cream/80",
        )}
      />
    )}

    {label}
  </button>
);

type WebcamMapSectionProps = {
  backendFailed: boolean;
  createAction: (
    prevState: WebcamFormState,
    formData: FormData,
  ) => Promise<WebcamFormState>;
  integratedPercentage: number;
  totalWebcams: number;
  webcams: MapWebcam[];
};

export const WebcamMapSection = ({
  backendFailed,
  createAction,
  integratedPercentage,
  totalWebcams,
  webcams,
}: WebcamMapSectionProps) => {
  const t = useTranslations("home");
  const tDb = useTranslations("db");
  const [selectedStatus, setSelectedStatus] = useState<
    Record<IntegrationStatusCode, boolean>
  >({ EVALUATION: false, INTEGRATED: true, REJECTED: false });
  const [selectedTypes, setSelectedTypes] = useState<
    Record<CameraType, boolean>
  >({ COMMUNAUTAIRE: false, PYRONEAR: true });
  const [filtersOpen, setFiltersOpen] = useState(true);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [isFormOpen, setIsFormOpen] = useState(false);
  const [pickedPosition, setPickedPosition] = useState<PickedPosition | null>(
    null,
  );

  // Keep the map visible on small screens: filters start collapsed there.
  useEffect(() => {
    if (window.matchMedia("(max-width: 639px)").matches) {
      setFiltersOpen(false);
    }
  }, []);

  const filteredWebcams = useMemo(
    () =>
      webcams.filter(
        (webcam) =>
          selectedStatus[webcam.integrationStatus.code] &&
          selectedTypes[webcam.cameraType],
      ),
    [selectedStatus, selectedTypes, webcams],
  );

  const selected =
    filteredWebcams.find((webcam) => webcam.id === selectedId) ?? null;

  const handleMapClick = useCallback(
    (position: PickedPosition) => {
      if (isFormOpen) {
        setPickedPosition(position);
      } else {
        setSelectedId(null);
      }
    },
    [isFormOpen],
  );

  const handleSelect = useCallback((webcam: MapWebcam) => {
    setSelectedId(webcam.id);
  }, []);

  const openForm = () => {
    setSelectedId(null);
    setIsFormOpen(true);
  };

  const closeForm = () => {
    setIsFormOpen(false);
    setPickedPosition(null);
  };

  return (
    <main className="fixed inset-0">
      <WebcamMapCanvas
        isPicking={isFormOpen}
        onMapClick={handleMapClick}
        onSelect={handleSelect}
        pickedPosition={pickedPosition}
        selectedId={selected?.id ?? null}
        webcams={filteredWebcams}
      />

      {/* Filters and figures */}
      <section className="absolute left-3 top-32 z-[1000] w-[calc(100%-1.5rem)] max-w-[290px] sm:left-5">
        <div className="overflow-hidden rounded-2xl bg-white/95 shadow-float ring-1 ring-black/5 backdrop-blur">
          <button
            aria-expanded={filtersOpen}
            className="flex w-full items-center justify-between gap-2 px-4 py-3 text-left"
            onClick={() => setFiltersOpen((open) => !open)}
            type="button"
          >
            <span>
              <span className="block text-[10px] font-bold uppercase tracking-[0.18em] text-forest-500">
                {t("map.eyebrow")}
              </span>

              <span className="text-sm font-bold text-forest-900">
                {t("map.visible", { count: filteredWebcams.length })}
              </span>
            </span>

            <ChevronDown
              className={cn(
                "size-4 text-forest-900/50 transition-transform",
                filtersOpen && "rotate-180",
              )}
            />
          </button>

          {filtersOpen && (
            <div className="flex flex-col gap-4 border-t border-stone-100 px-4 pb-4 pt-3">
              <div className="grid grid-cols-2 gap-2">
                <div className="rounded-xl bg-forest-50 px-3 py-2">
                  <p className="text-lg font-bold leading-tight text-forest-800">
                    {totalWebcams}
                  </p>

                  <p className="text-[11px] text-forest-900/55">
                    {t("kpis.proposed")}
                  </p>
                </div>

                <div className="rounded-xl bg-forest-50 px-3 py-2">
                  <p className="text-lg font-bold leading-tight text-forest-800">
                    {integratedPercentage}%
                  </p>

                  <p className="text-[11px] text-forest-900/55">
                    {t("kpis.connected")}
                  </p>
                </div>
              </div>

              <div>
                <p className="mb-2 text-[11px] font-bold uppercase tracking-wider text-forest-900/45">
                  {t("map.statusTitle")}
                </p>

                <div className="flex flex-wrap gap-1.5">
                  {STATUS_CODES.map((code) => (
                    <FilterChip
                      active={selectedStatus[code]}
                      dot={STATUS_DOTS[code]}
                      key={code}
                      label={tDb(STATUS_LABEL_KEYS[code])}
                      onClick={() =>
                        setSelectedStatus((prev) => ({
                          ...prev,
                          [code]: !prev[code],
                        }))
                      }
                    />
                  ))}
                </div>
              </div>

              <div>
                <p className="mb-2 text-[11px] font-bold uppercase tracking-wider text-forest-900/45">
                  {t("map.typeTitle")}
                </p>

                <div className="flex flex-wrap gap-1.5">
                  {CAMERA_TYPES.map((type) => (
                    <FilterChip
                      active={selectedTypes[type]}
                      key={type}
                      label={t(`map.type.${type}`)}
                      onClick={() =>
                        setSelectedTypes((prev) => ({
                          ...prev,
                          [type]: !prev[type],
                        }))
                      }
                    />
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>

        {filteredWebcams.length === 0 && !backendFailed && (
          <p className="mt-3 rounded-xl bg-white/90 px-4 py-3 text-xs text-forest-900/70 shadow-float">
            {t("map.empty")}
          </p>
        )}
      </section>

      {/* Selected webcam */}
      {selected && !isFormOpen && (
        <WebcamDetailCard
          className="absolute inset-x-3 bottom-3 z-[1000] sm:inset-x-auto sm:bottom-auto sm:right-5 sm:top-32 sm:w-[360px]"
          key={selected.id}
          onClose={() => setSelectedId(null)}
          webcam={selected}
        />
      )}

      {/* Proposal form */}
      {isFormOpen && (
        <>
          <div className="absolute left-1/2 top-32 z-[1000] hidden -translate-x-1/2 items-center gap-2 rounded-full bg-forest-900/90 px-4 py-2 text-xs font-semibold text-cream shadow-float backdrop-blur lg:flex">
            <MousePointerClick className="size-4 text-ember" />

            {t("form.pickHint")}
          </div>

          <aside className="absolute inset-x-3 bottom-3 top-[45%] z-[1000] flex animate-fade-up flex-col overflow-hidden rounded-3xl bg-white shadow-float ring-1 ring-black/5 sm:inset-x-auto sm:right-5 sm:top-32 sm:w-[420px]">
            <div className="flex items-start justify-between gap-3 border-b border-stone-100 px-6 py-5">
              <div>
                <p className="text-[10px] font-bold uppercase tracking-[0.18em] text-forest-500">
                  {t("form.eyebrow")}
                </p>

                <h2 className="mt-1 text-xl font-bold text-forest-900">
                  {t("form.title")}
                </h2>

                <p className="mt-1 text-[13px] text-forest-900/55">
                  {t("form.description")}
                </p>
              </div>

              <button
                aria-label={t("form.close")}
                className="rounded-full p-1.5 text-forest-900/40 transition-colors hover:bg-stone-100 hover:text-forest-900"
                onClick={closeForm}
                type="button"
              >
                <X className="size-5" />
              </button>
            </div>

            <div className="flex-1 overflow-y-auto p-6">
              <WebcamForm
                action={createAction}
                onPositionChange={setPickedPosition}
                position={pickedPosition}
                positionHint={t("form.pickHint")}
              />
            </div>
          </aside>
        </>
      )}

      {!isFormOpen && (
        <button
          aria-label={t("form.open")}
          className={cn(
            "group absolute bottom-6 right-6 z-[1000] flex size-16 items-center justify-center rounded-full bg-forest-700 text-cream shadow-float ring-4 ring-cream/70 transition-all hover:scale-105 hover:bg-forest-800 active:scale-95",
            selected && "max-sm:hidden",
          )}
          onClick={openForm}
          title={t("form.open")}
          type="button"
        >
          <Plus className="size-8 transition-transform group-hover:rotate-90" />
        </button>
      )}

      {backendFailed && (
        <BackendNotice className="absolute bottom-6 left-1/2 z-[1000] w-[min(92%,480px)] -translate-x-1/2" />
      )}
    </main>
  );
};

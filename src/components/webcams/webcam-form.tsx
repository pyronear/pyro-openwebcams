"use client";

import { ReactNode, useActionState, useEffect, useState } from "react";

import { useRouter } from "next/navigation";

import { useTranslations } from "next-intl";

import { WebcamFormState } from "@/app/[locale]/webcams/types";
import {
  CheckCircle2,
  Compass,
  Link2,
  Loader2,
  MapPin,
  Mountain,
  Plus,
  RefreshCw,
  TriangleAlert,
  Video,
} from "lucide-react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

import { cn } from "@/lib/utils";

import { PickedPosition } from "@/types/home-webcam-types";

type WebcamFormAction = (
  prevState: WebcamFormState,
  formData: FormData,
) => Promise<WebcamFormState>;

type WebcamFormProps = {
  action: WebcamFormAction;
  className?: string;
  /** Coordinates picked elsewhere (e.g. by clicking the map). */
  position?: PickedPosition | null;
  onPositionChange?: (position: PickedPosition | null) => void;
  /** Hint shown under the coordinates (e.g. "click on the map"). */
  positionHint?: string;
};

const initialState: WebcamFormState = { errors: {} };

type FieldProps = {
  children: ReactNode;
  error?: string;
  hint?: string;
  icon: ReactNode;
  label: string;
  name: string;
  optional?: boolean;
};

const Field = ({
  children,
  error,
  hint,
  icon,
  label,
  name,
  optional,
}: FieldProps) => {
  const t = useTranslations("webcams.webcamCreation");

  return (
    <div className="flex flex-col gap-1.5">
      <label
        className="flex items-center gap-1.5 text-[13px] font-semibold text-forest-900"
        htmlFor={name}
      >
        <span className="text-forest-500">{icon}</span>

        {label}

        {optional && (
          <span className="ml-auto text-[11px] font-medium text-forest-900/40">
            {t("optional")}
          </span>
        )}
      </label>

      {children}

      {error ? (
        <p className="text-xs font-medium text-rose-600" id={`${name}-error`}>
          {error}
        </p>
      ) : (
        hint && <p className="text-xs text-forest-900/50">{hint}</p>
      )}
    </div>
  );
};

const inputClass = (hasError: boolean) =>
  cn(
    "h-11 rounded-xl border-stone-200 bg-stone-50/80 transition-colors focus-visible:bg-white focus-visible:ring-forest-500/40 focus-visible:ring-offset-0",
    hasError && "border-rose-300 bg-rose-50/60",
  );

const Section = ({
  children,
  title,
}: {
  children: ReactNode;
  title: string;
}) => (
  <fieldset className="flex flex-col gap-4">
    <legend className="mb-3 text-[11px] font-bold uppercase tracking-[0.16em] text-forest-500">
      {title}
    </legend>

    {children}
  </fieldset>
);

export const WebcamForm = ({
  action,
  className,
  onPositionChange,
  position,
  positionHint,
}: WebcamFormProps) => {
  const t = useTranslations("webcams");
  const router = useRouter();
  const [state, formAction, isPending] = useActionState(action, initialState);
  const [coords, setCoords] = useState({ lat: "", lng: "" });

  // Keep the coordinate inputs in sync with a position picked on the map.
  useEffect(() => {
    if (position) {
      setCoords({
        lat: position.lat.toFixed(5),
        lng: position.lng.toFixed(5),
      });
    }
  }, [position]);

  useEffect(() => {
    if (state.success) {
      setCoords({ lat: "", lng: "" });
      onPositionChange?.(null);
      router.refresh();
    }
    // Only react to a new successful submission.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [state]);

  const errorFor = (field: string) => {
    const message = state.errors?.[field]?.[0];

    if (!message) {
      return undefined;
    }

    return t.has(message) ? t(message) : message;
  };

  const updateCoord = (key: "lat" | "lng", value: string) => {
    const next = { ...coords, [key]: value };
    const lat = Number.parseFloat(next.lat);
    const lng = Number.parseFloat(next.lng);

    setCoords(next);
    onPositionChange?.(
      Number.isFinite(lat) && Number.isFinite(lng) ? { lat, lng } : null,
    );
  };

  const defaultValue = (field: string) =>
    (state.createWebcamForm?.get(field) as string | null) ?? "";

  const fieldProps = (field: string) => ({
    "aria-describedby": errorFor(field) ? `${field}-error` : undefined,
    "aria-invalid": Boolean(errorFor(field)),
    className: inputClass(Boolean(errorFor(field))),
    id: field,
    name: field,
  });

  return (
    <form action={formAction} className={cn("flex flex-col gap-7", className)}>
      {state.success && (
        <div className="flex animate-fade-up items-center gap-2 rounded-xl bg-emerald-50 px-4 py-3 text-sm font-medium text-emerald-800 ring-1 ring-emerald-200">
          <CheckCircle2 className="size-4" />

          {t("webcamCreation.successMessage")}
        </div>
      )}

      {state.formError && (
        <div className="flex animate-fade-up items-center gap-2 rounded-xl bg-rose-50 px-4 py-3 text-sm font-medium text-rose-800 ring-1 ring-rose-200">
          <TriangleAlert className="size-4" />

          {t(state.formError)}
        </div>
      )}

      <Section title={t("webcamCreation.sections.identity")}>
        <Field
          error={errorFor("name")}
          icon={<Video className="size-3.5" />}
          label={t("webcamCreation.nameLabel")}
          name="name"
        >
          <Input
            {...fieldProps("name")}
            defaultValue={defaultValue("name")}
            placeholder={t("webcamCreation.placeholders.name")}
          />
        </Field>

        <Field
          error={errorFor("url")}
          icon={<Link2 className="size-3.5" />}
          label={t("webcamCreation.urlLabel")}
          name="url"
        >
          <Input
            {...fieldProps("url")}
            defaultValue={defaultValue("url")}
            inputMode="url"
            placeholder="https://www.skaping.com/…"
          />
        </Field>
      </Section>

      <Section title={t("webcamCreation.sections.location")}>
        <div className="grid grid-cols-2 gap-3">
          <Field
            error={errorFor("latitude")}
            icon={<MapPin className="size-3.5" />}
            label={t("webcamCreation.latitudeLabel")}
            name="latitude"
          >
            <Input
              {...fieldProps("latitude")}
              onChange={(event) => updateCoord("lat", event.target.value)}
              placeholder="45.5646"
              step="any"
              type="number"
              value={coords.lat}
            />
          </Field>

          <Field
            error={errorFor("longitude")}
            icon={<MapPin className="size-3.5" />}
            label={t("webcamCreation.longitudeLabel")}
            name="longitude"
          >
            <Input
              {...fieldProps("longitude")}
              onChange={(event) => updateCoord("lng", event.target.value)}
              placeholder="6.3973"
              step="any"
              type="number"
              value={coords.lng}
            />
          </Field>
        </div>

        {positionHint && (
          <p className="-mt-2 flex items-center gap-1.5 rounded-lg bg-forest-50 px-3 py-2 text-xs text-forest-700">
            <MapPin className="size-3.5 shrink-0" />

            {positionHint}
          </p>
        )}

        <Field
          error={errorFor("elevation")}
          hint={t("webcamCreation.hints.elevation")}
          icon={<Mountain className="size-3.5" />}
          label={t("webcamCreation.elevationLabel")}
          name="elevation"
          optional
        >
          <Input
            {...fieldProps("elevation")}
            defaultValue={defaultValue("elevation")}
            placeholder="1650"
            type="number"
          />
        </Field>
      </Section>

      <Section title={t("webcamCreation.sections.characteristics")}>
        <div className="grid grid-cols-2 gap-3">
          <Field
            error={errorFor("angleOfView")}
            icon={<Compass className="size-3.5" />}
            label={t("webcamCreation.angleOfViewLabel")}
            name="angleOfView"
          >
            <Input
              {...fieldProps("angleOfView")}
              defaultValue={defaultValue("angleOfView")}
              placeholder="90"
              step="any"
              type="number"
            />
          </Field>

          <Field
            error={errorFor("refreshMinutes")}
            icon={<RefreshCw className="size-3.5" />}
            label={t("webcamCreation.refreshMinutesLabel")}
            name="refreshMinutes"
            optional
          >
            <Input
              {...fieldProps("refreshMinutes")}
              defaultValue={defaultValue("refreshMinutes")}
              placeholder="10"
              type="number"
            />
          </Field>
        </div>
      </Section>

      <Button
        className="h-12 rounded-xl bg-forest-700 text-[15px] font-semibold text-cream shadow-float hover:bg-forest-800"
        disabled={isPending}
        type="submit"
      >
        {isPending ? (
          <Loader2 className="mr-2 size-4 animate-spin" />
        ) : (
          <Plus className="mr-2 size-4" />
        )}

        {t("webcamCreation.submitButton")}
      </Button>
    </form>
  );
};

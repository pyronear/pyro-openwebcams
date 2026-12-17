"use client";

import { ReactNode, useState } from "react";

import Image from "next/image";

import { useTranslations } from "next-intl";

import { cn } from "@/lib/utils";

import { WebcamPreview } from "./webcam-preview";

type WebcamSnapshotProps = {
  children?: ReactNode;
  className?: string;
  id: string;
  /** Rendered width, for the image optimizer (e.g. "360px"). */
  sizes: string;
};

/**
 * Latest picture of the webcam, fetched through our API and resized by
 * next/image. The illustration stays visible while it loads, and replaces it
 * when the source does not publish a picture.
 */
export const WebcamSnapshot = ({
  children,
  className,
  id,
  sizes,
}: WebcamSnapshotProps) => {
  const t = useTranslations("home.card");
  const [status, setStatus] = useState<"loading" | "loaded" | "error">(
    "loading",
  );

  return (
    <WebcamPreview className={className} seed={id}>
      {status !== "error" && (
        <Image
          alt={t("snapshotAlt")}
          className={cn(
            "object-cover transition-opacity duration-500",
            status === "loaded" ? "opacity-100" : "opacity-0",
          )}
          fill
          onError={() => setStatus("error")}
          onLoad={() => setStatus("loaded")}
          sizes={sizes}
          src={`/api/webcams/${encodeURIComponent(id)}/snapshot`}
        />
      )}

      {status === "loading" && (
        <div className="absolute inset-0 animate-pulse bg-white/20" />
      )}

      {status === "loaded" && (
        <span className="absolute bottom-2 left-2 flex items-center gap-1.5 rounded-full bg-black/45 px-2 py-0.5 text-[10px] font-semibold text-white backdrop-blur">
          <span className="size-1.5 rounded-full bg-emerald-400" />

          {t("snapshotLabel")}
        </span>
      )}

      {children}
    </WebcamPreview>
  );
};

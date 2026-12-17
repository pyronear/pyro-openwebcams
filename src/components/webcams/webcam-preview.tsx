import { CSSProperties, ReactNode } from "react";

import { cn } from "@/lib/utils";

/** Small deterministic hash so each webcam gets its own landscape. */
const hash = (value: string) => {
  let result = 0;

  for (let index = 0; index < value.length; index++) {
    result = (result * 31 + value.charCodeAt(index)) | 0;
  }

  return Math.abs(result);
};

const SKIES = [
  "from-[#cfe2e4] via-[#e7ece2] to-[#f6eedb]",
  "from-[#d7dfec] via-[#ebe8e4] to-[#f7e7d2]",
  "from-[#cde3d8] via-[#e8eee0] to-[#f3f0dd]",
  "from-[#dde3e8] via-[#eceae3] to-[#f5e3cf]",
];

type WebcamPreviewProps = {
  children?: ReactNode;
  className?: string;
  seed: string;
};

/**
 * Illustrated stand-in for the webcam picture (the API does not expose
 * snapshots yet): a sky, hills and a forest drawn with the same masks as
 * the header, varied by the webcam id.
 */
export const WebcamPreview = ({
  children,
  className,
  seed,
}: WebcamPreviewProps) => {
  const value = hash(seed);
  const layer = (
    type: "hills" | "trees",
    tile: number,
    offset: number,
  ): CSSProperties =>
    ({
      "--forest-offset": `${-((value >> offset) % tile)}px`,
      "--forest-tile": `${tile}px`,
    }) as CSSProperties;

  return (
    <div
      className={cn(
        "relative overflow-hidden rounded-xl bg-gradient-to-b",
        SKIES[value % SKIES.length],
        className,
      )}
    >
      <div
        className="absolute size-10 rounded-full bg-[#f8d98a]/80 blur-[1px]"
        style={{ left: `${15 + (value % 60)}%`, top: "18%" }}
      />

      <div className="absolute inset-x-0 bottom-0 h-[62%] -scale-y-100">
        <div
          className="forest-mask-hills absolute inset-x-0 top-0 h-full bg-forest-300/70"
          style={layer("hills", 420, 2)}
        />

        <div
          className="forest-mask-trees-back absolute inset-x-0 top-0 h-[78%] bg-forest-500/80"
          style={layer("trees", 320, 4)}
        />

        <div
          className="forest-mask-trees absolute inset-x-0 top-0 h-[55%] bg-forest-700"
          style={layer("trees", 260, 6)}
        />
      </div>

      {children}
    </div>
  );
};

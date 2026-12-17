import { CSSProperties } from "react";

import { cn } from "@/lib/utils";

type ForestLayer = {
  className: string;
  /** Height of the layer, in px. */
  height: number;
  /** Horizontal offset of the repeated tile, in px. */
  offset: number;
  /** Width of one repeated tile, in px (hills only: trees keep their ratio). */
  tile: number;
  type: "hills" | "trees" | "trees-back";
};

// Full class names so Tailwind keeps them in the build.
const MASK_CLASSES: Record<ForestLayer["type"], string> = {
  hills: "forest-mask-hills",
  trees: "forest-mask-trees",
  "trees-back": "forest-mask-trees-back",
};

const DEFAULT_LAYERS: ForestLayer[] = [
  {
    className: "bg-forest-600/70",
    height: 70,
    offset: 0,
    tile: 720,
    type: "hills",
  },
  {
    className: "bg-forest-500/90",
    height: 82,
    offset: -230,
    tile: 0,
    type: "trees-back",
  },
  {
    className: "bg-forest-700",
    height: 64,
    offset: 0,
    tile: 0,
    type: "trees",
  },
];

type ForestEdgeProps = {
  className?: string;
  /** "down": trees hang below a band (header). "up": trees grow from the bottom. */
  direction?: "down" | "up";
  layers?: ForestLayer[];
};

/**
 * Layered conifer and hill silhouettes, drawn from the SVG masks in
 * `public/forest`, so their colour comes from Tailwind classes.
 */
export const ForestEdge = ({
  className,
  direction = "down",
  layers = DEFAULT_LAYERS,
}: ForestEdgeProps) => {
  const height = Math.max(...layers.map((layer) => layer.height));

  return (
    <div
      aria-hidden
      className={cn(
        "pointer-events-none relative w-full overflow-hidden",
        direction === "up" && "-scale-y-100",
        className,
      )}
      style={{ height }}
    >
      {layers.map((layer, index) => (
        <div
          className={cn(
            "absolute inset-x-0 top-0",
            MASK_CLASSES[layer.type],
            layer.className,
          )}
          key={index}
          style={
            {
              "--forest-offset": `${layer.offset}px`,
              "--forest-tile": `${layer.tile}px`,
              height: layer.height,
            } as CSSProperties
          }
        />
      ))}
    </div>
  );
};

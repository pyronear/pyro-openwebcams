import { ReactNode } from "react";

import { cn } from "@/lib/utils";

import { ForestEdge } from "./forest-edge";

type PageShellProps = {
  children: ReactNode;
  className?: string;
  description?: string;
  eyebrow?: string;
  title?: string;
  actions?: ReactNode;
};

/** Standard page below the forest header: padded, centered, with a footer edge. */
export const PageShell = ({
  actions,
  children,
  className,
  description,
  eyebrow,
  title,
}: PageShellProps) => {
  return (
    <main className="relative flex min-h-screen flex-col bg-[#efede5]">
      <div
        className={cn(
          "relative z-10 mx-auto w-full max-w-6xl flex-1 px-4 pb-24 pt-36 sm:px-6",
          className,
        )}
      >
        {title && (
          <div className="mb-8 flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
            <div className="max-w-2xl">
              {eyebrow && (
                <p className="mb-2 text-xs font-bold uppercase tracking-[0.18em] text-forest-500">
                  {eyebrow}
                </p>
              )}

              <h1 className="text-3xl font-bold tracking-tight text-forest-900 sm:text-4xl">
                {title}
              </h1>

              {description && (
                <p className="mt-3 text-[15px] leading-relaxed text-forest-900/65">
                  {description}
                </p>
              )}
            </div>

            {actions && <div className="flex shrink-0 gap-2">{actions}</div>}
          </div>
        )}

        {children}
      </div>

      <ForestEdge
        className="absolute inset-x-0 bottom-0 opacity-[0.12]"
        direction="up"
      />
    </main>
  );
};

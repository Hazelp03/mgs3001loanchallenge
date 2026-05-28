import type { ReactNode } from "react";
import type { ShellStatus } from "@/types/gochina";

interface PlaceholderPanelProps {
  featureName: string;
  owner: string;
  status: ShellStatus;
  description: string;
  preview?: ReactNode;
  children?: ReactNode;
}

export function PlaceholderPanel({
  featureName,
  owner,
  status,
  description,
  preview,
  children,
}: PlaceholderPanelProps) {
  const statusLabel = {
    available: "Ready",
    saved: "Saved",
    guide: "Guide",
  }[status];

  return (
    <section className="paper-panel p-5 md:p-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <p className="mono-label text-shell-accent">
            {owner}
          </p>
          <h2 className="display-heading mt-2 text-2xl font-semibold text-shell-text md:text-3xl">
            {featureName}
          </h2>
        </div>
        <span className="mono-label inline-flex min-h-[32px] w-fit items-center rounded-full bg-shell-accentSoft px-3 text-shell-accent">
          {statusLabel}
        </span>
      </div>

      <p className="mt-4 max-w-2xl text-base leading-7 text-shell-muted">{description}</p>

      {preview ? <div className="mt-5">{preview}</div> : null}
      {children ? <div className="mt-5">{children}</div> : null}
    </section>
  );
}

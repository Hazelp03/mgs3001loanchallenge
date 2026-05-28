"use client";

export default function Error({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <section className="rounded-xl border border-shell-border bg-shell-surface p-5 shadow-shell">
      <p className="text-xs font-bold uppercase tracking-[0.08em] text-shell-accent">
        Something needs attention
      </p>
      <h1 className="mt-2 text-xl font-bold text-shell-text">This page did not load.</h1>
      <p className="mt-3 max-w-2xl text-sm leading-6 text-shell-muted">
        Try again. If it keeps failing, return to your trip home and continue from another area.
      </p>
      <p className="mt-3 text-xs text-shell-muted">{error.message}</p>
      <button
        className="mt-5 min-h-[44px] rounded-full bg-shell-accent px-4 text-sm font-bold text-shell-surface focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-shell-accent"
        onClick={reset}
        type="button"
      >
        Try again
      </button>
    </section>
  );
}

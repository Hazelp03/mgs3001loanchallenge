import Link from "next/link";

export default function NotFound() {
  return (
    <section className="rounded-xl border border-shell-border bg-shell-surface p-5 shadow-shell">
      <p className="text-xs font-bold uppercase tracking-[0.08em] text-shell-accent">
        Not found
      </p>
      <h1 className="mt-2 text-xl font-bold text-shell-text">This page does not exist.</h1>
      <p className="mt-3 max-w-2xl text-sm leading-6 text-shell-muted">
        Use your trip home to return to the main travel tools.
      </p>
      <Link
        className="mt-5 inline-flex min-h-[44px] items-center rounded-full bg-shell-accent px-4 text-sm font-bold text-shell-surface focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-shell-accent"
        href="/dashboard"
      >
        Go to dashboard
      </Link>
    </section>
  );
}

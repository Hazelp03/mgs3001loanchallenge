export default function Loading() {
  return (
    <section aria-label="Loading page" className="space-y-4">
      <div className="h-5 w-40 rounded-md bg-shell-border" />
      <div className="rounded-lg border border-shell-border bg-shell-surface p-5">
        <div className="h-4 w-2/3 rounded-md bg-shell-border" />
        <div className="mt-4 h-4 w-full rounded-md bg-shell-border" />
        <div className="mt-3 h-4 w-5/6 rounded-md bg-shell-border" />
      </div>
    </section>
  );
}

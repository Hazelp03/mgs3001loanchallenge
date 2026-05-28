import type { ToolkitArticle } from "@/types/gochina";

interface ToolkitMountProps {
  articles: ToolkitArticle[];
}

export function ToolkitMount({ articles }: ToolkitMountProps) {
  return (
    <div className="archive-enter min-h-[calc(100vh-22rem)]">
      <section className="max-w-3xl">
        <p className="mono-label text-wallet-muted">
          GoChina Archive
        </p>
        <h1 className="display-heading mt-8 text-6xl font-semibold leading-none text-wallet-ink md:text-7xl">
          Archival Tools
        </h1>
        <p className="mt-8 max-w-2xl text-xl leading-9 text-shell-text">
          Instruments for documenting, translating, and preserving your journey across the Middle
          Kingdom. A curated collection of essential utilities.
        </p>
      </section>

      <section
        aria-label={`${articles.length} toolkit articles not yet published`}
        className="relative mx-auto mb-12 mt-12 flex min-h-[24rem] max-w-4xl items-center justify-center md:mt-16"
      >
        <div className="archive-card paper-settle absolute inset-x-4 top-8 h-[21rem] rotate-[2deg] bg-wallet-clay opacity-90" />
        <div className="archive-card paper-settle archive-enter-delay-1 absolute inset-x-6 top-3 h-[22rem] rotate-[-1deg] bg-wallet-receipt opacity-95" />

        <article className="archive-card ticket-cutout paper-settle archive-enter-delay-2 relative z-10 flex min-h-[21rem] w-full flex-col items-center justify-center bg-wallet-ticket p-8 text-center md:p-10">
          <span className="ticket-glint" aria-hidden="true" />
          <span className="corner-stamp stamp-label stamp-pulse left-8 top-10 h-16 w-16 rounded-xl">
            TOOL{"\n"}KIT
          </span>
          <div className="grid h-16 w-16 place-items-center rounded-full border-4 border-wallet-ink text-wallet-ink">
            <svg aria-hidden="true" fill="none" height="34" viewBox="0 0 34 34" width="34">
              <path d="m12.5 21.5 9-9" stroke="currentColor" strokeLinecap="round" strokeWidth="3" />
              <path d="m11.4 12.7-3.3-3.3 1.7-1.7 3.4 1.2 1.2 3.4-1.7 1.7Z" fill="currentColor" />
              <path d="m21 13 4.5 4.5-7.8 7.8-4.5-4.5" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="3" />
            </svg>
          </div>
          <h2 className="display-heading mt-8 text-5xl font-semibold italic leading-none text-wallet-ink md:text-6xl">
            Arriving Soon
          </h2>
          <p className="mono-label mt-7 max-w-xl text-wallet-ink/82">
            New archival tools are currently being prepared. Please check back before departure for
            the complete instrument set.
          </p>

          <div className="absolute bottom-8 right-8 flex gap-2 opacity-55" aria-hidden="true">
            <span className="h-2.5 w-2.5 rounded-full bg-wallet-ink" />
            <span className="h-2.5 w-2.5 rounded-full bg-wallet-ink" />
            <span className="h-2.5 w-2.5 rounded-full bg-wallet-ink" />
          </div>
          <div className="absolute inset-x-0 bottom-0 border-b-2 border-dashed border-wallet-ink/18" />
        </article>
      </section>
    </div>
  );
}

import Link from "next/link";

export default function HomePage() {
  return (
    <div className="notebook-ground space-y-16" data-design-surface="travel-wallet">
      <section className="travel-wallet-hero grid min-w-0 gap-12 lg:grid-cols-[0.9fr_1.1fr] lg:items-center">
        <div className="motion-rise min-w-0 max-w-2xl">
          <h1 className="display-heading text-6xl font-semibold leading-[0.94] text-wallet-ink md:text-7xl">
            Plan the trip.
            <span className="block">Handle the moment.</span>
          </h1>
          <p className="mt-6 text-sm text-wallet-muted">
            Travel in China with fewer unknowns.
          </p>
          <p className="mt-9 max-w-[20rem] break-words text-lg leading-8 text-shell-text md:max-w-[58ch]">
            A curated archive of your journey. Build your itinerary, save critical phrases, and
            keep key details close when the day gets busy.
          </p>
          <div className="mt-7 flex w-full max-w-[20rem] flex-col gap-3 sm:max-w-none sm:flex-row">
            <Link
              className="mono-label tactile-action inline-flex min-h-[48px] w-full max-w-full items-center justify-center rounded-full bg-shell-text px-5 text-shell-surface transition-colors hover:bg-shell-accent focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-shell-accent sm:w-auto"
              href="/planner"
            >
              Plan a trip
            </Link>
            <Link
              className="mono-label tactile-action paper-link inline-flex min-h-[48px] w-full max-w-full items-center justify-center px-5 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-shell-accent sm:w-auto"
              href="/cards"
            >
              Create a card
            </Link>
          </div>
        </div>

        <div
          aria-label="GoChina trip wallet preview"
          className="relative min-h-[34rem] overflow-hidden motion-rise motion-delay-1"
        >
          <article className="archive-card paper-settle absolute right-2 top-0 z-20 w-[62%] rotate-[-1deg] bg-wallet-receipt p-7 pt-20">
            <span className="corner-stamp stamp-label stamp-pulse right-5 top-5 h-16 w-16 rounded-xl text-wallet-muted">
              SHANGHAI{"\n"}ENTRY
            </span>
            <p className="mono-label text-wallet-muted">Destination</p>
            <div className="receipt-row mt-2">
              <p className="display-heading text-2xl font-medium text-wallet-ink">Shanghai</p>
            </div>
            <p className="mono-label mt-5 text-wallet-muted">Date</p>
            <div className="receipt-row mt-2">
              <p className="text-base text-wallet-ink">Oct 14 - Oct 21</p>
            </div>
          </article>

          <div className="archive-card paper-settle archive-enter-delay-1 absolute bottom-20 right-16 z-10 h-56 w-[48%] rotate-[2deg] bg-wallet-clay" />

          <article className="archive-card ticket-cutout paper-settle archive-enter-delay-2 absolute bottom-10 right-0 z-30 w-[72%] bg-wallet-ticket p-7 pt-16">
            <span className="ticket-glint" aria-hidden="true" />
            <p className="stamp-label text-wallet-ink">GO CHINA PASS</p>
            <h2 className="display-heading mt-2 text-5xl font-semibold leading-none text-wallet-ink">
              Primary
            </h2>
            <p className="mt-3 text-base text-wallet-ink/82">Valid for travel</p>
            <span className="delight-stamp mono-label" aria-hidden="true">
              ready
            </span>
          </article>
        </div>

        <div className="motion-rise motion-delay-2 grid gap-5 lg:col-span-2 lg:grid-cols-3">
          {[
            ["/dashboard", "Trip info", "Today, hotel, next move"],
            ["/assistant", "Assist", "Text, menu, voice"],
            ["/cards", "Cards", "Saved phrases"],
          ].map(([href, title, body]) => (
            <Link
              className="archive-card hover-fan flex min-h-28 items-center gap-4 bg-wallet-paper p-5"
              href={href}
              key={title}
            >
              <span className="icon-button" aria-hidden="true">
                +
              </span>
              <span>
                <span className="display-heading block text-3xl font-medium leading-none text-wallet-ink">
                  {title}
                </span>
                <span className="mt-1 block text-sm text-shell-muted">{body}</span>
              </span>
            </Link>
          ))}
        </div>
      </section>

      <section className="space-y-8">
        <article className="archive-card grid gap-8 bg-wallet-paper p-8 md:grid-cols-[1fr_20rem] md:p-10">
          <div className="flex max-w-2xl flex-col justify-center">
            <p className="mono-label text-wallet-muted">Archive toolkit</p>
            <h2 className="display-heading mt-4 text-4xl font-semibold text-wallet-ink">
              Travel Planner
            </h2>
            <p className="mt-4 text-base leading-7 text-shell-text">
              Organize your itinerary layer by layer. Attach hotels, flights, and notes to specific
              days. Everything is stored locally in your physical-style digital wallet.
            </p>
            <Link
              className="mono-label tactile-action mt-7 inline-flex min-h-[46px] w-fit items-center rounded-full bg-wallet-ink px-5 text-wallet-paper"
              href="/planner"
            >
              Start planning -&gt;
            </Link>
          </div>
          <div className="archive-card hidden aspect-square place-items-center bg-shell-accentSoft text-wallet-muted md:grid">
            <span className="text-5xl" aria-hidden="true">
              +
            </span>
          </div>
        </article>

        <article className="archive-card grid gap-8 bg-wallet-receipt p-8 md:grid-cols-[20rem_1fr] md:p-10">
          <div className="archive-card hidden aspect-square place-items-center bg-shell-accentSoft text-wallet-muted md:grid">
            <span className="text-5xl" aria-hidden="true">
              +
            </span>
          </div>
          <div className="flex max-w-2xl flex-col justify-center">
            <p className="mono-label text-wallet-muted">Live support</p>
            <h2 className="display-heading mt-4 text-4xl font-semibold text-wallet-ink">
              Communication Assistant
            </h2>
            <p className="mt-4 text-base leading-7 text-shell-text">
              Translate menus instantly, speak through voice translation, or type messages. Save
              frequent phrases as physical cards for immediate access offline.
            </p>
            <Link
              className="mono-label tactile-action mt-7 inline-flex min-h-[46px] w-fit items-center rounded-full bg-wallet-ink px-5 text-wallet-paper"
              href="/assistant"
            >
              Get help now
            </Link>
          </div>
        </article>
      </section>
    </div>
  );
}

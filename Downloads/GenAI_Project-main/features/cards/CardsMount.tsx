import type { CommunicationCard } from "@/types/gochina";

interface CardsMountProps {
  card: CommunicationCard;
}

const filters = [
  { label: "Food", active: true, marker: "border border-wallet-muted" },
  { label: "Transport", active: false, marker: "border border-wallet-muted" },
  { label: "Shopping", active: false, marker: "bg-wallet-clay/35" },
  { label: "Emergency", active: false, marker: "bg-wallet-muted" },
];

const libraryCards = [
  {
    title: "Table for two",
    category: "Restaurant",
    surface: "bg-wallet-ticket text-wallet-ink",
    rotation: "rotate-[-1deg]",
    marker: "bg-wallet-ink",
    bookmark: true,
    lift: "",
  },
  {
    title: "Spicy?",
    category: "Ordering",
    surface: "bg-wallet-paper text-wallet-ink",
    rotation: "rotate-[1deg]",
    marker: "bg-wallet-ticket",
    stamp: "QSTN\nMRK",
    lift: "md:mt-12",
  },
  {
    title: "No cilantro",
    category: "Allergies",
    surface: "bg-wallet-line/70 text-wallet-ink",
    rotation: "rotate-[-2deg]",
    marker: "bg-wallet-ticket",
    lift: "md:-mt-5",
  },
  {
    title: "Check please",
    category: "Payment",
    surface: "bg-wallet-ticket text-wallet-ink",
    rotation: "rotate-[2deg]",
    marker: "bg-wallet-ink",
    lift: "md:mt-8",
  },
  {
    title: "Tap water",
    category: "Drinks",
    surface: "bg-wallet-clay text-wallet-paper",
    rotation: "rotate-[-1deg]",
    marker: "bg-wallet-ticket",
    lift: "md:mt-4",
  },
];

function BookmarkIcon() {
  return (
    <svg aria-hidden="true" fill="none" height="24" viewBox="0 0 24 24" width="24">
      <path d="M7 4.5h10v15l-5-3-5 3v-15Z" stroke="currentColor" strokeLinejoin="round" strokeWidth="1.8" />
    </svg>
  );
}

export function CardsMount({ card }: CardsMountProps) {
  return (
    <div className="archive-enter">
      <section className="relative border-b-2 border-wallet-ink pb-7">
        <div>
          <h1 className="display-heading text-6xl font-semibold leading-none text-wallet-ink md:text-7xl">
            Library
          </h1>
          <div className="mt-8 flex flex-wrap items-center gap-x-8 gap-y-3">
            {filters.map((filter) => (
              <button
                className={[
                  "group inline-flex min-h-[34px] items-center gap-2 transition-opacity",
                  filter.active ? "opacity-100" : "opacity-55 hover:opacity-100",
                ].join(" ")}
                key={filter.label}
                type="button"
              >
                {filter.active ? null : (
                  <span className={`h-2 w-2 rounded-full ${filter.marker}`} aria-hidden="true" />
                )}
                <span
                  className={[
                    "mono-label",
                    filter.active
                      ? "border-b-2 border-wallet-ink pb-1 text-wallet-ink"
                      : "text-wallet-muted",
                  ].join(" ")}
                >
                  {filter.label}
                </span>
              </button>
            ))}
          </div>
        </div>

        <button
          aria-label={`Add a new saved card after ${card.scenario}`}
          className="tactile-action absolute bottom-7 right-0 grid h-16 w-16 place-items-center rounded-xl bg-wallet-ink text-wallet-paper shadow-wallet transition-transform duration-200 hover:bg-wallet-clay"
          type="button"
        >
          <span aria-hidden="true" className="text-4xl leading-none">
            +
          </span>
        </button>
      </section>

      <section
        aria-label="Saved phrase cards"
        className="grid gap-8 pb-20 pt-14 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4"
      >
        {libraryCards.map((item, index) => (
          <article
            className={[
              "archive-card hover-fan paper-settle relative flex aspect-[3/4] flex-col justify-between overflow-hidden p-7 transition-transform duration-300 hover:z-20",
              item.surface,
              item.rotation,
              item.lift,
              index % 3 === 1 ? "archive-enter-delay-1" : index % 3 === 2 ? "archive-enter-delay-2" : "",
            ].join(" ")}
            key={item.title}
          >
            <span className="ticket-glint" aria-hidden="true" />
            <div className="flex items-start justify-between">
              <span className={`h-3 w-3 rounded-full ${item.marker}`} />
              {item.bookmark ? <BookmarkIcon /> : null}
            </div>
            {item.stamp ? (
              <span className="corner-stamp stamp-label right-7 top-7 h-16 w-16 rounded-full text-wallet-muted">
                {item.stamp}
              </span>
            ) : null}
            <div className="mt-auto pb-10">
              <h2 className="display-heading text-4xl font-medium leading-tight">{item.title}</h2>
            </div>
            <p className={item.surface.includes("clay") ? "mono-label text-wallet-paper/82" : "mono-label text-wallet-ink/70"}>
              {item.category}
            </p>
          </article>
        ))}

        <button
          className="tactile-action flex aspect-[3/4] items-center justify-center rounded-lg border-2 border-dashed border-wallet-line/70 text-wallet-muted/65 transition-colors hover:border-wallet-ink/35 hover:text-wallet-ink"
          type="button"
        >
          <span aria-hidden="true" className="text-4xl">
            +
          </span>
          <span className="sr-only">Add phrase card</span>
        </button>
      </section>
    </div>
  );
}

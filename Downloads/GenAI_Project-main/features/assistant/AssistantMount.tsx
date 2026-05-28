import type {
  AssistantSessionSummary,
  CommunicationCard,
  TranslationItem,
} from "@/types/gochina";

interface AssistantMountProps {
  sessionSummary: AssistantSessionSummary;
  translationItem: TranslationItem;
  communicationCard: CommunicationCard;
}

const pinnedCards = [
  {
    category: "Restaurant",
    english: '"I would like a table for two."',
    chinese: "我想要一张双人桌。",
    pinyin: "Wo xiang yao yi zhang shuang ren zhuo.",
    tone: "ticket",
    rotation: "rotate-[1deg]",
    stamp: "STAMPED",
  },
  {
    category: "Transport",
    english: '"Please take me to this address."',
    chinese: "请带我去这个地址。",
    pinyin: "Qing dai wo qu zhe ge di zhi.",
    tone: "receipt",
    rotation: "rotate-[-2deg]",
  },
  {
    category: "Hotel",
    english: '"I have a reservation under Smith."',
    chinese: "我用史密斯的名字预订了。",
    pinyin: "Wo yong Shimisi de mingzi yuding le.",
    tone: "clay",
    rotation: "rotate-[2deg]",
  },
];

function MicrophoneIcon() {
  return (
    <svg aria-hidden="true" fill="none" height="20" viewBox="0 0 20 20" width="20">
      <rect height="8.5" rx="3" stroke="currentColor" strokeWidth="1.7" width="6" x="7" y="2.5" />
      <path d="M4.5 9.5a5.5 5.5 0 0 0 11 0" stroke="currentColor" strokeLinecap="round" strokeWidth="1.7" />
      <path d="M10 15v2.5" stroke="currentColor" strokeLinecap="round" strokeWidth="1.7" />
    </svg>
  );
}

function CameraIcon() {
  return (
    <svg aria-hidden="true" fill="none" height="20" viewBox="0 0 20 20" width="20">
      <path d="M6.4 6.2 7.6 4.5h4.8l1.2 1.7h2.1v10H4.3v-10h2.1Z" stroke="currentColor" strokeLinejoin="round" strokeWidth="1.7" />
      <circle cx="10" cy="11" r="2.6" stroke="currentColor" strokeWidth="1.7" />
    </svg>
  );
}

function SpeakerIcon() {
  return (
    <svg aria-hidden="true" fill="none" height="22" viewBox="0 0 22 22" width="22">
      <path d="M4 13.5H7l4.5 3.5V5L7 8.5H4v5Z" stroke="currentColor" strokeLinejoin="round" strokeWidth="1.8" />
      <path d="M15 8.5c.8.7 1.2 1.5 1.2 2.5s-.4 1.8-1.2 2.5" stroke="currentColor" strokeLinecap="round" strokeWidth="1.8" />
      <path d="M17.4 6.2A6.5 6.5 0 0 1 19 11a6.5 6.5 0 0 1-1.6 4.8" stroke="currentColor" strokeLinecap="round" strokeWidth="1.8" />
    </svg>
  );
}

export function AssistantMount({
  sessionSummary,
  translationItem,
  communicationCard,
}: AssistantMountProps) {
  return (
    <div className="archive-enter grid gap-12 lg:grid-cols-[0.78fr_1.22fr] lg:items-start">
      <section className="max-w-2xl">
        <h1 className="display-heading text-6xl font-semibold leading-[0.98] text-wallet-ink md:text-7xl">
          Translation
          <span className="block">Desk</span>
        </h1>

        <div className="archive-card paper-settle relative mt-14 w-full max-w-[20rem] overflow-hidden rotate-[-1deg] bg-wallet-receipt p-6 pt-20 transition-transform duration-300 hover:rotate-0 md:max-w-full md:p-8 md:pt-24">
          <span className="corner-stamp stamp-label stamp-pulse right-7 top-6 h-16 w-16 rounded-xl">
            AUTH{"\n"}2024
          </span>
          <label className="relative block min-w-0 border-b border-wallet-ink/20 pb-10">
            <span className="sr-only">Text to translate</span>
            <span className="pointer-events-none absolute left-0 top-0 max-w-[18rem] display-heading text-4xl font-medium leading-tight text-wallet-muted/82 md:max-w-none md:whitespace-nowrap">
              What do you want to say?
            </span>
            <textarea
              className="min-h-32 w-full resize-none border-0 bg-transparent p-0 display-heading text-4xl font-medium leading-tight text-wallet-ink outline-none"
              aria-label={translationItem.explanation}
              rows={3}
            />
          </label>

          <div className="mt-8 flex flex-col gap-5 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex gap-3">
              <button aria-label="Use voice input" className="icon-button" type="button">
                <MicrophoneIcon />
              </button>
              <button aria-label="Use camera input" className="icon-button" type="button">
                <CameraIcon />
              </button>
            </div>
            <button
              className="mono-label tactile-action inline-flex min-h-[54px] items-center justify-center gap-4 rounded-full bg-wallet-ink px-8 text-wallet-paper transition-colors hover:bg-wallet-clay focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-shell-accent"
              type="button"
            >
              Translate
              <span aria-hidden="true" className="text-base">
                -&gt;
              </span>
            </button>
          </div>
        </div>
      </section>

      <section
        aria-label={`${sessionSummary.scenario} phrase cards, including ${communicationCard.scenario}`}
        className="grid gap-7 md:grid-cols-2"
      >
        {pinnedCards.map((card, index) => {
          const isClay = card.tone === "clay";
          const isTicket = card.tone === "ticket";
          const surfaceClass = isClay
            ? "bg-wallet-clay text-wallet-paper"
            : isTicket
              ? "bg-wallet-ticket text-wallet-ink ticket-cutout"
              : "bg-wallet-receipt text-wallet-ink";

          return (
            <article
              className={[
                "archive-card hover-fan paper-settle relative min-h-[20rem] p-7 transition-transform duration-300 hover:z-20",
                surfaceClass,
                card.rotation,
                index === 1 ? "archive-enter-delay-1" : index === 2 ? "archive-enter-delay-2" : "",
                index === 2 ? "md:col-span-2 lg:col-span-1" : "",
              ].join(" ")}
              key={card.category}
            >
              {card.stamp ? (
                <span className="stamp-label absolute right-6 top-6 rotate-[-15deg] text-wallet-ink/48">
                  {card.stamp}
                </span>
              ) : null}
              <div className="flex items-start justify-between gap-6">
                <p className={isClay ? "mono-label text-wallet-paper/82" : "mono-label text-wallet-ink/70"}>
                  {card.category}
                </p>
                <button
                  aria-label={`Play ${card.category} phrase`}
                  className={isClay ? "text-wallet-paper hover:text-wallet-ticket" : "text-wallet-ink hover:text-wallet-clay"}
                  type="button"
                >
                  <SpeakerIcon />
                </button>
              </div>

              <h2 className="display-heading mt-9 text-4xl font-medium leading-tight">
                {card.english}
              </h2>

              <div className={isClay ? "mt-7 border-t border-wallet-paper/28 pt-5" : "mt-7 border-t border-wallet-ink/18 pt-5"}>
                <p className="text-lg font-medium leading-8">{card.chinese}</p>
                <p className={isClay ? "mt-1 text-base leading-7 text-wallet-paper/72" : "mt-1 text-base leading-7 text-wallet-ink/68"}>
                  {card.pinyin}
                </p>
              </div>
            </article>
          );
        })}
      </section>
    </div>
  );
}

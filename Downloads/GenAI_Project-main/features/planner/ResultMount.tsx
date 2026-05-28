"use client";

import { useEffect, useState } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import type { ItineraryDay } from "@/types/gochina";
import { useAuth, authHeaders } from "@/hooks/useAuth";
import { AuthModal } from "@/features/auth/AuthModal";

// ─── card-stack cycling loader ────────────────────────────────────────────────

const LOADER_CARDS = [
  { bg: "#1C3A2B" },
  { bg: "#3D2010" },
  { bg: "#10213D" },
];

const LOADING_STAGES = [
  { until: 14,       label: "Analysing your preferences..." },
  { until: 32,       label: "Searching flights & hotels..." },
  { until: 58,       label: "Planning daily activities..." },
  { until: Infinity, label: "Optimising your budget..." },
];

function getLoadingProgress(elapsed: number): number {
  if (elapsed <= 14)  return (elapsed / 14) * 26;
  if (elapsed <= 32)  return 26 + ((elapsed - 14) / 18) * 24;
  if (elapsed <= 58)  return 50 + ((elapsed - 32) / 26) * 28;
  if (elapsed <= 85)  return 78 + ((elapsed - 58) / 27) * 12;
  return Math.min(93, 90 + (elapsed - 85) * 0.1);
}

function getStageLabel(elapsed: number): string {
  for (const s of LOADING_STAGES) if (elapsed < s.until) return s.label;
  return LOADING_STAGES[LOADING_STAGES.length - 1].label;
}

function CardLoader({ city }: { city: string }) {
  const [front, setFront]     = useState(0);
  const [elapsed, setElapsed] = useState(0);

  useEffect(() => {
    const t = setInterval(() => setFront((f) => (f + 1) % 3), 2200);
    return () => clearInterval(t);
  }, []);

  useEffect(() => {
    const t = setInterval(() => setElapsed((e) => e + 1), 1000);
    return () => clearInterval(t);
  }, []);

  const progress  = getLoadingProgress(elapsed);
  const stageLabel = getStageLabel(elapsed);

  return (
    <div className="fixed inset-0 flex flex-col items-center justify-center bg-wallet-paper" style={{ zIndex: 9999 }}>
      <div className="relative mb-16" style={{ width: 340, height: 210 }}>
        {LOADER_CARDS.map((card, i) => {
          const pos = (i - front + 3) % 3;
          const transforms = [
            "translateY(0px) rotate(0deg) scale(1)",
            "translateY(14px) rotate(4deg) scale(0.96)",
            "translateY(22px) rotate(-4deg) scale(0.92)",
          ];
          const zIndexes = [3, 2, 1];
          const opacities = [1, 1, 0.65];
          return (
            <div key={i} style={{
              position: "absolute", inset: 0, borderRadius: 20, background: card.bg,
              transition: "transform 0.65s cubic-bezier(0.4,0,0.2,1), opacity 0.65s",
              transform: transforms[pos],
              zIndex: zIndexes[pos],
              opacity: opacities[pos],
            }} />
          );
        })}
      </div>

      <p className="mono-label mb-3 text-xs text-wallet-muted">AI PLANNING · {city.toUpperCase()}</p>
      <h2 className="display-heading text-4xl font-semibold italic text-wallet-ink">Preparing your itinerary</h2>

      {/* status message */}
      <p className="mt-4 text-sm text-wallet-muted" style={{ minWidth: 260, textAlign: "center" }}>
        {stageLabel}
      </p>

      {/* progress bar */}
      <div className="mt-4 overflow-hidden rounded-full bg-wallet-line" style={{ width: 280, height: 3 }}>
        <div
          className="h-full rounded-full bg-wallet-ink"
          style={{ width: `${progress}%`, transition: "width 1s ease-out" }}
        />
      </div>
    </div>
  );
}

// ─── day accent colours (cycles) ─────────────────────────────────────────────

const DAY_ACCENTS = [
  "#1C3A2B",  // deep green
  "#10213D",  // deep navy
  "#3D2010",  // deep terracotta
  "#2B1C3A",  // deep plum
  "#1A3A3A",  // deep teal
  "#3A2B10",  // deep amber
  "#2B0E0E",  // deep burgundy
];

// ─── Wikipedia image helpers ──────────────────────────────────────────────────

const WIKI_TITLE_MAP: [string, string][] = [
  ["the bund","Pudong"],["bund waterfront","Pudong"],["waitan","Pudong"],
  ["yu garden","Yu Garden"],["yuyuan","Yu Garden"],
  ["shanghai museum","Shanghai Museum"],
  ["nanjing road","Nanjing Road"],
  ["oriental pearl","Oriental Pearl Tower"],
  ["xintiandi","Shanghai"],["french concession","Shanghai"],
  ["shanghai tower","Shanghai"],["pudong","Pudong"],["tianzifang","Shanghai"],
  ["giant panda","Giant panda"],
  ["panda base","Chengdu Research Base of Giant Panda Breeding"],
  ["panda research","Chengdu Research Base of Giant Panda Breeding"],
  ["leshan","Leshan Giant Buddha"],
  ["sichuan cuisine","Sichuan cuisine"],["mapo tofu","Mapo tofu"],
  ["hotpot","Hot pot"],["hot pot","Hot pot"],
  ["jinli","Chengdu"],["wuhou","Chengdu"],["kuanzhai","Chengdu"],["sanxingdui","Chengdu"],
  ["li river","Li River (Guangxi)"],
  ["reed flute","Reed Flute Cave"],
  ["elephant trunk","Elephant Trunk Hill"],
  ["longji","Longji Rice Terraces"],["dragon's backbone","Longji Rice Terraces"],
  ["dragon backbone","Longji Rice Terraces"],["rice terrace","Longji Rice Terraces"],
  ["yangshuo","Yangshuo County"],
  ["karst","Guilin"],["guilin","Guilin"],
  ["oct-loft","Shenzhen"],["oct loft","Shenzhen"],["dafen","Shenzhen"],
  ["window of the world","Shenzhen"],["shenzhen bay","Shenzhen"],
  ["ping an","Shenzhen"],["huaqiangbei","Shenzhen"],
  ["great wall","Great Wall of China"],["forbidden city","Forbidden City"],
];

const CITY_WIKI: Record<string,string> = {
  Shanghai:"Shanghai",Chengdu:"Chengdu",Guilin:"Guilin",Shenzhen:"Shenzhen",
};

function resolveWikiTitle(title: string, city: string): string {
  const lower = title.toLowerCase();
  for (const [kw, wt] of WIKI_TITLE_MAP) if (lower.includes(kw)) return wt;
  return CITY_WIKI[city] ?? "China";
}

function wikiSrc(wikiTitle: string) {
  return `/api/wiki-image?title=${encodeURIComponent(wikiTitle)}`;
}

// ─── weather lookup (seasonal estimates, no external API) ────────────────────

interface WeatherInfo { icon: string; condition: string; tempLow: number; tempHigh: number; tip: string }

const WEATHER: Record<string, WeatherInfo[]> = {
  Shanghai: [
    { icon:"❄️", condition:"Cold & overcast",        tempLow:1,  tempHigh:8,  tip:"Warm layers needed" },
    { icon:"🌧️", condition:"Cool & rainy",            tempLow:3,  tempHigh:10, tip:"Rain jacket recommended" },
    { icon:"🌤️", condition:"Cool, occasional rain",   tempLow:8,  tempHigh:15, tip:"Light jacket" },
    { icon:"🌸", condition:"Mild & pleasant",          tempLow:13, tempHigh:20, tip:"Spring clothes" },
    { icon:"☀️", condition:"Warm & sunny",             tempLow:18, tempHigh:25, tip:"Light clothes" },
    { icon:"🌧️", condition:"Hot & rainy season",       tempLow:22, tempHigh:29, tip:"Umbrella essential" },
    { icon:"🌩️", condition:"Hot & humid",              tempLow:26, tempHigh:34, tip:"Stay hydrated, pack light" },
    { icon:"☀️", condition:"Very hot",                 tempLow:26, tempHigh:34, tip:"Sunscreen + water essential" },
    { icon:"🌤️", condition:"Warm & clearing",          tempLow:22, tempHigh:29, tip:"Light jacket for evenings" },
    { icon:"🍂", condition:"Mild & pleasant",          tempLow:15, tempHigh:23, tip:"Ideal sightseeing weather" },
    { icon:"🌂", condition:"Cool, occasional rain",   tempLow:8,  tempHigh:16, tip:"Light jacket" },
    { icon:"❄️", condition:"Cold",                    tempLow:2,  tempHigh:9,  tip:"Warm coat needed" },
  ],
  Chengdu: [
    { icon:"🌫️", condition:"Cold & foggy",            tempLow:3,  tempHigh:9,  tip:"Warm clothes + scarf" },
    { icon:"🌫️", condition:"Cool & misty",             tempLow:5,  tempHigh:12, tip:"Jacket needed" },
    { icon:"🌧️", condition:"Cool & rainy",             tempLow:9,  tempHigh:17, tip:"Light rain jacket" },
    { icon:"🌧️", condition:"Warm & rainy",             tempLow:14, tempHigh:22, tip:"Umbrella recommended" },
    { icon:"⛅", condition:"Warm & often cloudy",     tempLow:18, tempHigh:26, tip:"Light clothes, umbrella handy" },
    { icon:"🌧️", condition:"Hot & rainy",              tempLow:21, tempHigh:28, tip:"Umbrella essential" },
    { icon:"☀️", condition:"Hot & humid",              tempLow:24, tempHigh:31, tip:"Light clothes + hydration" },
    { icon:"⛅", condition:"Hot & overcast",           tempLow:23, tempHigh:30, tip:"Light clothes" },
    { icon:"🌧️", condition:"Warm & rainy",             tempLow:19, tempHigh:26, tip:"Rain jacket recommended" },
    { icon:"🌫️", condition:"Cool & misty",             tempLow:14, tempHigh:20, tip:"Light jacket" },
    { icon:"🌫️", condition:"Cool & foggy",             tempLow:8,  tempHigh:14, tip:"Warm jacket" },
    { icon:"🌫️", condition:"Cold & foggy",             tempLow:3,  tempHigh:9,  tip:"Warm coat" },
  ],
  Guilin: [
    { icon:"🌧️", condition:"Cool & rainy",             tempLow:5,  tempHigh:12, tip:"Waterproof jacket" },
    { icon:"🌧️", condition:"Cool & drizzly",           tempLow:7,  tempHigh:14, tip:"Rain gear needed" },
    { icon:"🌧️", condition:"Warm & rainy",             tempLow:12, tempHigh:19, tip:"Umbrella essential" },
    { icon:"🌧️", condition:"Warm & rainy",             tempLow:17, tempHigh:24, tip:"Rain gear" },
    { icon:"🌧️", condition:"Hot & heavy rain",         tempLow:21, tempHigh:28, tip:"Waterproof shoes recommended" },
    { icon:"⛈️", condition:"Hot & stormy",             tempLow:24, tempHigh:31, tip:"Be alert for flash floods" },
    { icon:"☀️", condition:"Hot & sunny",              tempLow:26, tempHigh:33, tip:"Sunscreen + hydration" },
    { icon:"☀️", condition:"Hot & sunny",              tempLow:26, tempHigh:33, tip:"Ideal for Li River cruise" },
    { icon:"🌤️", condition:"Warm & clear",             tempLow:22, tempHigh:29, tip:"Best season — very comfortable" },
    { icon:"☀️", condition:"Mild & sunny",             tempLow:16, tempHigh:24, tip:"Best time to visit" },
    { icon:"🌤️", condition:"Cool & clear",             tempLow:10, tempHigh:18, tip:"Jacket for evenings" },
    { icon:"🌧️", condition:"Cool & rainy",             tempLow:5,  tempHigh:12, tip:"Waterproof jacket" },
  ],
  Shenzhen: [
    { icon:"☀️", condition:"Mild & sunny",             tempLow:12, tempHigh:20, tip:"Light jacket" },
    { icon:"🌧️", condition:"Cool & overcast",          tempLow:14, tempHigh:19, tip:"Rain jacket handy" },
    { icon:"🌧️", condition:"Warm & rainy",             tempLow:17, tempHigh:22, tip:"Umbrella" },
    { icon:"🌧️", condition:"Warm & rainy",             tempLow:21, tempHigh:27, tip:"Rain gear" },
    { icon:"⛈️", condition:"Hot & stormy",             tempLow:24, tempHigh:30, tip:"Watch for thunderstorms" },
    { icon:"⛈️", condition:"Hot, typhoon risk",        tempLow:26, tempHigh:32, tip:"Monitor weather alerts" },
    { icon:"⛈️", condition:"Very hot, typhoon risk",   tempLow:27, tempHigh:33, tip:"Stay informed about typhoons" },
    { icon:"⛈️", condition:"Very hot, typhoon risk",   tempLow:27, tempHigh:33, tip:"Indoor backup plans recommended" },
    { icon:"🌤️", condition:"Hot & clearing",           tempLow:25, tempHigh:31, tip:"Light clothes" },
    { icon:"☀️", condition:"Warm & sunny",             tempLow:21, tempHigh:28, tip:"Ideal season" },
    { icon:"☀️", condition:"Mild & pleasant",          tempLow:16, tempHigh:24, tip:"Best time to visit" },
    { icon:"☀️", condition:"Mild & sunny",             tempLow:12, tempHigh:21, tip:"Light jacket for evenings" },
  ],
};

function getWeather(city: string, startDate: string): WeatherInfo | null {
  const month = parseInt(startDate.split("-")[1] ?? "6", 10);
  const table = WEATHER[city];
  return table ? (table[month - 1] ?? null) : null;
}

// ─── booking info lookup ──────────────────────────────────────────────────────

const BOOKING_INFO: Record<string,{hours:string;booking:string;tip:string}> = {
  "The Bund":        { hours:"Open 24h",              booking:"No ticket needed",       tip:"Best at sunrise or after dark for the skyline" },
  "Yu Garden":       { hours:"8:30am – 5:00pm",       booking:"Book online, ~€3",       tip:"Go early; adjacent bazaar is free" },
  "Shanghai Museum": { hours:"9:00am – 5:00pm (closed Mon)", booking:"Free, timed entry", tip:"Bring passport for free admission" },
  "Giant Panda":     { hours:"7:30am – 6:00pm",       booking:"Book online, ~€12",      tip:"Arrive before 10am to see pandas most active" },
  "Jinli":           { hours:"9:00am – 10:00pm",      booking:"Free entry",             tip:"Try the rabbit skewers and sweet rice cakes" },
  "Li River":        { hours:"Departs 9am & 2pm",     booking:"Book 1 day ahead, ~€30", tip:"Morning cruise has better light" },
  "Reed Flute Cave": { hours:"8:00am – 5:30pm",       booking:"Ticket ~€8",             tip:"Wear layers — cave stays cool" },
  "Longji Rice Terraces":{ hours:"Sunrise – sunset",  booking:"Entry ~€6",              tip:"Hire a local guide for best viewpoints" },
};

function getBookingInfo(name: string) {
  for (const [key, info] of Object.entries(BOOKING_INFO)) {
    if (name.toLowerCase().includes(key.toLowerCase())) return info;
  }
  return null;
}

function addHours(timeStr: string, hours: number): string {
  const [h, m] = timeStr.split(":").map(Number);
  const total = (h ?? 9) * 60 + (m ?? 0) + Math.round(hours * 60);
  return `${String(Math.floor(total / 60) % 24).padStart(2,"0")}:${String(total % 60).padStart(2,"0")}`;
}

const TYPE_LABELS: Record<string,string> = {
  poi:"Attraction", meal:"Dining", transport:"Transport", free:"Free Time",
};

// ─── card assist modal ────────────────────────────────────────────────────────

interface AssistItem {
  title: string;
  chineseName?: string;
  pinyin?: string;
  chineseAddress?: string;
}

function CardAssistModal({ item, onClose }: { item: AssistItem; onClose: () => void }) {
  useEffect(() => {
    const handler = (e: KeyboardEvent) => { if (e.key === "Escape") onClose(); };
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, [onClose]);

  return (
    <div
      className="fixed inset-0 z-50 flex items-end sm:items-center justify-center p-4"
      style={{ background: "rgba(0,0,0,0.55)" }}
      onClick={onClose}
    >
      <div
        className="w-full max-w-sm rounded-3xl bg-white p-8 shadow-2xl"
        onClick={e => e.stopPropagation()}
      >
        {/* header */}
        <div className="mb-6 flex items-start justify-between">
          <div>
            <p className="mono-label text-xs text-wallet-muted">SHOW TO YOUR DRIVER / LOCAL</p>
            <p className="mt-1 text-sm font-medium text-wallet-ink">{item.title}</p>
          </div>
          <button onClick={onClose} className="ml-4 shrink-0 text-wallet-muted hover:text-wallet-ink text-xl leading-none">✕</button>
        </div>

        {/* Chinese name — big for easy reading */}
        {item.chineseName ? (
          <div className="mb-4 rounded-2xl bg-wallet-receipt px-6 py-8 text-center">
            <p className="text-5xl font-bold leading-tight text-wallet-ink tracking-wider">{item.chineseName}</p>
            {item.pinyin && (
              <p className="mt-3 text-base text-wallet-muted">{item.pinyin}</p>
            )}
          </div>
        ) : (
          <div className="mb-4 rounded-2xl bg-wallet-receipt px-6 py-6 text-center">
            <p className="text-sm text-wallet-muted italic">Chinese name not available</p>
          </div>
        )}

        {/* address */}
        {item.chineseAddress && (
          <div className="flex items-start gap-2 rounded-xl border border-wallet-line px-4 py-3">
            <svg className="mt-0.5 shrink-0 text-wallet-muted" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/>
            </svg>
            <p className="text-sm text-wallet-ink">{item.chineseAddress}</p>
          </div>
        )}
      </div>
    </div>
  );
}

// ─── transit pill (between cards) ────────────────────────────────────────────

const TRANSIT_ICONS: Record<string, string> = { walk:"🚶", metro:"🚇", taxi:"🚕", bus:"🚌" };

function TransitPill({ minutes, mode, accent }: { minutes: number; mode: string; accent: string }) {
  return (
    <div className="flex-none flex flex-col items-center justify-center gap-1.5 self-center px-1" style={{ width: 68 }}>
      <span className="text-xl leading-none">{TRANSIT_ICONS[mode] ?? "🚇"}</span>
      <span className="mono-label text-xs font-semibold leading-none" style={{ color: accent }}>{minutes} min</span>
    </div>
  );
}

// ─── activity mini-card (horizontal strip) ────────────────────────────────────

function ActivityCard({
  item, city, accent, onAssist,
}: {
  item: { id:string; timeBlock:string; title:string; type:string; note:string; duration?:number; transitMinutes?:number; transitMode?:string; chineseName?:string; pinyin?:string; chineseAddress?:string };
  city: string;
  accent: string;
  onAssist: (item: AssistItem) => void;
}) {
  const [imgError, setImgError] = useState(false);
  const info = getBookingInfo(item.title);
  const endTime = addHours(item.timeBlock, item.duration ?? 2);
  const imgSrc = wikiSrc(resolveWikiTitle(item.title, city));

  return (
    <div
      className="flex-none overflow-hidden rounded-2xl border border-wallet-line bg-white shadow-sm"
      style={{ width: 280 }}
    >
      {/* image */}
      <div className="relative overflow-hidden bg-wallet-receipt" style={{ height: 160 }}>
        {!imgError ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img src={imgSrc} alt={item.title} className="h-full w-full object-cover" onError={() => setImgError(true)} />
        ) : (
          <div className="flex h-full w-full items-end p-3 text-white text-xs font-medium"
            style={{ background: `linear-gradient(135deg, ${accent}cc, ${accent}66)` }}>
            {item.title}
          </div>
        )}
      </div>

      {/* content */}
      <div className="p-4">
        {/* time + type */}
        <p className="mono-label mb-1.5 text-xs font-semibold" style={{ color: accent }}>
          {item.timeBlock} — {endTime} · {TYPE_LABELS[item.type] ?? item.type}
        </p>

        {/* title */}
        <h4 className="mb-1.5 text-sm font-bold leading-snug text-wallet-ink">{item.title}</h4>

        {/* description */}
        {item.note && (
          <p className="mb-3 text-xs italic leading-5 text-wallet-muted">{item.note}</p>
        )}

        {/* booking details */}
        {info && (
          <div className="mt-2 space-y-1.5 rounded-lg p-2.5 text-xs" style={{ background: `${accent}12` }}>
            <div className="flex gap-1.5">
              <span className="mono-label shrink-0 text-wallet-muted">HOURS</span>
              <span className="text-wallet-ink">{info.hours}</span>
            </div>
            <div className="flex gap-1.5">
              <span className="mono-label shrink-0 text-wallet-muted">TICKETS</span>
              <span className="text-wallet-ink">{info.booking}</span>
            </div>
            <div className="flex gap-1.5">
              <span className="mono-label shrink-0 text-wallet-muted">TIP</span>
              <span className="text-wallet-ink">{info.tip}</span>
            </div>
          </div>
        )}

        {/* bottom actions */}
        <div className="mt-3 flex items-center gap-3">
          <a
            href={`https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(`${item.title} ${city}`)}`}
            target="_blank"
            rel="noopener noreferrer"
            className="flex items-center gap-1.5 text-xs font-medium hover:opacity-70 transition-opacity"
            style={{ color: accent }}
          >
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/>
            </svg>
            Maps
          </a>
          <span className="text-wallet-line">·</span>
          <button
            onClick={() => onAssist({ title: item.title, chineseName: item.chineseName, pinyin: item.pinyin, chineseAddress: item.chineseAddress })}
            className="flex items-center gap-1.5 text-xs font-medium hover:opacity-70 transition-opacity"
            style={{ color: accent }}
          >
            <span className="text-sm leading-none">🀄</span>
            Show to locals
          </button>
        </div>
      </div>
    </div>
  );
}

// ─── day card ─────────────────────────────────────────────────────────────────

function DayCard({
  day, city, accent, startDate, onAssist,
}: {
  day: ItineraryDay & { items: Array<{ id:string; timeBlock:string; title:string; type:string; note:string; duration?:number; transitMinutes?:number; transitMode?:string; chineseName?:string; pinyin?:string; chineseAddress?:string }> };
  city: string;
  accent: string;
  startDate: string;
  onAssist: (item: AssistItem) => void;
}) {
  const weather = getWeather(city, startDate);

  const routeUrl = `https://www.google.com/maps/dir/${
    day.items.map(item => encodeURIComponent(`${item.title} ${city}`)).join("/")
  }`;

  return (
    <div className="overflow-hidden rounded-2xl border border-wallet-line bg-wallet-paper shadow-sm">
      {/* day header */}
      <div className="flex flex-wrap items-center gap-3 px-6 py-4" style={{ background: accent }}>
        <span className="mono-label rounded-md px-2.5 py-1 text-xs font-bold" style={{ background: "rgba(255,255,255,0.15)", color: "#fff" }}>
          DAY {day.dayNumber}
        </span>
        <h3 className="text-sm font-medium" style={{ color: "#ffffffcc" }}>{day.dateLabel}</h3>
        {weather && (
          <span className="mono-label flex items-center gap-1.5 text-xs" style={{ color: "rgba(255,255,255,0.85)" }}>
            {weather.icon} {weather.tempLow}–{weather.tempHigh}°C
          </span>
        )}
        <span className="mono-label text-xs" style={{ color: "rgba(255,255,255,0.45)" }}>
          {day.items.length} stops
        </span>
        <a
          href={routeUrl}
          target="_blank"
          rel="noopener noreferrer"
          className="ml-auto flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold mono-label transition-opacity hover:opacity-80"
          style={{ background: "rgba(255,255,255,0.18)", color: "#fff" }}
        >
          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
            <path d="M3 12h18M3 6h18M3 18h18"/>
          </svg>
          View Route
        </a>
      </div>

      {/* weather tip strip */}
      {weather && (
        <div className="px-6 py-2 text-xs text-wallet-muted border-b border-wallet-line" style={{ background: `${accent}0a` }}>
          {weather.condition} · {weather.tip}
        </div>
      )}

      {/* horizontal activity strip */}
      <div
        className="flex items-start gap-0 overflow-x-auto p-5"
        style={{ scrollbarWidth: "thin" }}
      >
        {day.items.map((item, idx) => (
          <div key={item.id} className="flex items-center">
            {idx > 0 && item.transitMinutes != null && (
              <TransitPill minutes={item.transitMinutes} mode={item.transitMode ?? "metro"} accent={accent} />
            )}
            <ActivityCard item={item} city={city} accent={accent} onAssist={onAssist} />
          </div>
        ))}
        {/* end spacer */}
        <div className="flex-none w-1" />
      </div>
    </div>
  );
}

// ─── types ────────────────────────────────────────────────────────────────────

interface PlannerResponse {
  days: ItineraryDay[];
  destination: string;
  country: string;
  flightInfo: { outbound?:string; return?:string; totalCost?:number };
  hotelInfo: { name?:string; stars?:number; pricePerNight?:number; totalNights?:number; totalCost?:number };
  budgetSummary: { flights:number; hotel:number; activities:number; total:number; budget:number; withinBudget:boolean; remaining:number };
  warnings: string[];
}

// ─── main ─────────────────────────────────────────────────────────────────────

export function ResultMount() {
  const params       = useSearchParams();
  const router       = useRouter();
  const city         = params.get("city") ?? "Shanghai";
  const startDate    = params.get("startDate") ?? "";
  const endDate      = params.get("endDate") ?? "";
  const budget       = params.get("budget") ?? "mid";
  const pace         = params.get("pace") ?? "moderate";
  const interests    = params.get("interests") ? params.get("interests")!.split(",").filter(Boolean) : [];
  const departureCity = params.get("departureCity") ?? "London";
  const notes        = params.get("notes") ?? "";

  const { user } = useAuth();

  const [loading, setLoading] = useState(true);
  const [result, setResult]   = useState<PlannerResponse | null>(null);
  const [error, setError]     = useState<string | null>(null);

  // card assist
  const [assistItem, setAssistItem] = useState<AssistItem | null>(null);

  // save plan
  const [showSave, setShowSave]     = useState(false);
  const [showAuthModal, setShowAuthModal] = useState(false);
  const [saveName, setSaveName]     = useState("");
  const [saveStatus, setSaveStatus] = useState<"idle" | "saving" | "done" | "error">("idle");

  useEffect(() => {
    if (!startDate || !endDate) { router.replace("/planner"); return; }
    fetch("/api/planner/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ city, startDate, endDate, budget, pace, interests, departureCity, notes }),
    })
      .then(res => res.ok ? res.json() : res.json().then(d => { throw new Error(d?.error ?? "Failed"); }))
      .then((d: PlannerResponse) => setResult(d))
      .catch((e: unknown) => setError(e instanceof Error ? e.message : "Something went wrong."))
      .finally(() => setLoading(false));
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleSave = async () => {
    if (!result || !saveName.trim()) return;
    setSaveStatus("saving");
    try {
      const res = await fetch("/api/plans/save", {
        method: "POST",
        headers: { "Content-Type": "application/json", ...authHeaders() },
        body: JSON.stringify({ name: saveName.trim(), plan: result }),
      });
      if (!res.ok) throw new Error("Failed");
      setSaveStatus("done");
      setTimeout(() => { setShowSave(false); setSaveStatus("idle"); setSaveName(""); }, 1800);
    } catch {
      setSaveStatus("error");
    }
  };

  if (loading) return <CardLoader city={city} />;

  if (error) return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-6 bg-wallet-paper px-6">
      <p className="text-lg text-wallet-clay">{error}</p>
      <button className="mono-label rounded-full bg-wallet-ink px-6 py-3 text-sm text-wallet-paper" onClick={() => router.back()}>← Go back</button>
    </div>
  );

  if (!result) return null;

  const bs = result.budgetSummary;

  return (
    <div className="archive-enter">
      {/* ── card assist modal ── */}
      {assistItem && <CardAssistModal item={assistItem} onClose={() => setAssistItem(null)} />}

      {/* ── auth modal (triggered by save) ── */}
      {showAuthModal && (
        <AuthModal
          onClose={() => setShowAuthModal(false)}
          onSuccess={() => setShowSave(true)}
        />
      )}

      {/* ── save modal ── */}
      {showSave && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4" style={{ background: "rgba(0,0,0,0.45)" }} onClick={() => setShowSave(false)}>
          <div className="w-full max-w-xs rounded-2xl bg-white p-6 shadow-2xl" onClick={e => e.stopPropagation()}>
            <p className="mono-label mb-4 text-xs text-wallet-muted">SAVE THIS PLAN</p>
            {saveStatus === "done" ? (
              <p className="py-4 text-center text-sm font-medium text-wallet-ink">✓ Saved as "{saveName}"</p>
            ) : (
              <>
                <input
                  autoFocus
                  className="stationery-input w-full mb-4"
                  placeholder="e.g. Shanghai June Trip"
                  value={saveName}
                  onChange={e => setSaveName(e.target.value)}
                  onKeyDown={e => { if (e.key === "Enter") handleSave(); }}
                />
                {saveStatus === "error" && <p className="mb-3 text-xs text-wallet-clay">Something went wrong, try again.</p>}
                <div className="flex gap-2">
                  <button onClick={() => setShowSave(false)} className="mono-label flex-1 rounded-full border border-wallet-line py-2 text-xs text-wallet-muted hover:border-wallet-ink">Cancel</button>
                  <button
                    onClick={handleSave}
                    disabled={!saveName.trim() || saveStatus === "saving"}
                    className="mono-label flex-1 rounded-full bg-wallet-ink py-2 text-xs text-wallet-paper disabled:opacity-40"
                  >{saveStatus === "saving" ? "Saving..." : "Save"}</button>
                </div>
              </>
            )}
          </div>
        </div>
      )}

      {/* ── sticky header bar ── */}
      <div className="sticky top-0 z-40 border-b border-wallet-line bg-wallet-paper/95 backdrop-blur-sm">
        <div className="mx-auto flex max-w-5xl items-center gap-6 px-6 py-3">
          <button onClick={() => router.back()} className="mono-label text-xs text-wallet-muted hover:text-wallet-ink">← Edit</button>
          <div className="flex-1">
            <p className="mono-label text-sm font-semibold text-wallet-ink">
              {result.destination}, {result.country}
            </p>
            <p className="mono-label text-xs text-wallet-muted">{startDate} → {endDate} · {result.days.length} days</p>
          </div>
          {bs && (
            <div className="flex items-center gap-5">
              {[
                { l:"Flights",    v: bs.flights },
                { l:"Hotel",      v: bs.hotel },
                { l:"Activities", v: bs.activities },
              ].map(({ l, v }) => (
                <div key={l} className="hidden sm:block text-right">
                  <p className="mono-label text-xs text-wallet-muted">{l}</p>
                  <p className="text-sm font-medium text-wallet-ink">€{Math.round(v)}</p>
                </div>
              ))}
              <div className="text-right">
                <p className="mono-label text-xs text-wallet-muted">TOTAL</p>
                <p className={`text-sm font-semibold ${bs.withinBudget ? "text-wallet-ink" : "text-wallet-clay"}`}>
                  €{Math.round(bs.total)}
                </p>
              </div>
            </div>
          )}
          <button
            onClick={() => user ? setShowSave(true) : setShowAuthModal(true)}
            className="mono-label shrink-0 rounded-full bg-wallet-ink px-4 py-2 text-xs text-wallet-paper hover:bg-wallet-clay transition-colors"
          >
            {user ? "Save Plan" : "Sign in to Save"}
          </button>
        </div>
      </div>

      <div className="mx-auto max-w-5xl space-y-6 px-6 py-10">
        {/* ── page title ── */}
        <div className="mb-8">
          <p className="mono-label mb-2 text-xs text-wallet-muted">YOUR ITINERARY</p>
          <h1 className="display-heading text-5xl font-semibold italic leading-tight text-wallet-ink">
            {result.destination},<br />{result.country}
          </h1>
        </div>

        {/* ── flight + hotel ── */}
        {(result.flightInfo.outbound ?? result.hotelInfo.name) && (
          <div className="grid gap-4 sm:grid-cols-2">
            {result.flightInfo.outbound && (
              <div className="rounded-xl border border-wallet-line p-5">
                <p className="mono-label mb-2 text-xs text-wallet-muted">FLIGHTS</p>
                <p className="text-sm text-wallet-ink">{result.flightInfo.outbound}</p>
                {result.flightInfo.return && <p className="mt-1 text-sm text-wallet-ink">{result.flightInfo.return}</p>}
              </div>
            )}
            {result.hotelInfo.name && (
              <div className="rounded-xl border border-wallet-line p-5">
                <p className="mono-label mb-2 text-xs text-wallet-muted">HOTEL</p>
                <p className="text-sm font-medium text-wallet-ink">{result.hotelInfo.name}</p>
                <p className="mt-1 text-xs text-wallet-muted">
                  {"⭐".repeat(Math.round(result.hotelInfo.stars ?? 3))} · €{Math.round(result.hotelInfo.pricePerNight ?? 0)}/night × {result.hotelInfo.totalNights} nights
                </p>
              </div>
            )}
          </div>
        )}

        {/* ── day cards ── */}
        <div className="space-y-5">
          {result.days.map((day, idx) => (
            <DayCard
              key={day.id}
              day={day as ItineraryDay & { items: Array<{ id:string; timeBlock:string; title:string; type:string; note:string; duration?:number; transitMinutes?:number; transitMode?:string; chineseName?:string; pinyin?:string; chineseAddress?:string }> }}
              city={result.destination}
              accent={DAY_ACCENTS[idx % DAY_ACCENTS.length]}
              startDate={startDate}
              onAssist={setAssistItem}
            />
          ))}
        </div>

        {/* ── warnings ── */}
        {result.warnings.length > 0 && (
          <div className="rounded-xl border border-wallet-clay/30 bg-wallet-clay/10 p-4 space-y-1">
            {result.warnings.map((w, i) => <p key={i} className="text-sm text-wallet-ink">{w}</p>)}
          </div>
        )}
      </div>
    </div>
  );
}

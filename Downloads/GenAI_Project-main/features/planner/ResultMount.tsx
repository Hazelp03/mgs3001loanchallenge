"use client";

import { type ReactNode, useEffect, useRef, useState } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import { track } from "@/lib/analytics";
import { useAuth, authHeaders } from "@/hooks/useAuth";
import { AuthModal } from "@/features/auth/AuthModal";
import { AmapDayMap, type PickedPlace } from "@/features/planner/AmapDayMap";
import { AddPlaceSearch } from "@/features/planner/AddPlaceSearch";
import { amapNavUrl } from "@/features/planner/amap-navigation";
import { type WeatherInfo, amapForecastToWeather, addDays } from "@/features/planner/weather";
import {
  DndContext,
  closestCenter,
  PointerSensor,
  useSensor,
  useSensors,
  type DragEndEvent,
} from "@dnd-kit/core";
import {
  SortableContext,
  horizontalListSortingStrategy,
  useSortable,
} from "@dnd-kit/sortable";
import { CSS } from "@dnd-kit/utilities";
import {
  type EditItem,
  reorderWithinDay,
  removeById,
  restampTimes,
  insertAt,
  applyOptimizeResult,
  localOptimize,
} from "@/features/planner/itinerary-editor";
import {
  normalizePlannerResponse,
  type PlannerResponse,
} from "@/features/planner/planner-response";

interface EditDay {
  id: string;
  dayNumber: number;
  dateLabel: string;
  items: EditItem[];
}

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

// Only entries where Wikipedia title DIFFERS from the common attraction name
const WIKI_TITLE_MAP: [string, string][] = [
  // "The Bund" article thumbnail is calligraphy; Huangpu River shows the panoramic skyline
  ["the bund","Huangpu River"],["bund waterfront","Huangpu River"],["waitan","Huangpu River"],
  ["yu garden","Yu Garden"],["yuyuan","Yu Garden"],
  ["nanjing road","Nanjing Road (Shanghai)"],
  ["oriental pearl","Oriental Pearl Tower"],
  ["xintiandi","Xintiandi"],
  ["french concession","French Concession, Shanghai"],
  ["shanghai tower","Shanghai Tower"],
  ["tianzifang","Tianzifang"],
  ["lujiazui","Lujiazui"],
  ["fuxing park","Fuxing Park, Shanghai"],
  ["people's square","People's Square, Shanghai"],
  ["peoples square","People's Square, Shanghai"],
  ["jin mao","Jin Mao Tower"],
  ["giant panda","Giant panda"],
  ["panda base","Chengdu Research Base of Giant Panda Breeding"],
  ["panda research","Chengdu Research Base of Giant Panda Breeding"],
  ["leshan","Leshan Giant Buddha"],
  ["sichuan cuisine","Sichuan cuisine"],["mapo tofu","Mapo tofu"],
  ["hotpot","Hot pot"],["hot pot","Hot pot"],
  ["jinli","Jinli, Chengdu"],["wuhou","Wuhou Shrine"],
  ["kuanzhai","Kuanzhai Alley"],["sanxingdui","Sanxingdui"],
  ["li river","Li River (Guangxi)"],
  ["reed flute","Reed Flute Cave"],
  ["elephant trunk","Elephant Trunk Hill"],
  ["longji","Longji Rice Terraces"],["dragon's backbone","Longji Rice Terraces"],
  ["dragon backbone","Longji Rice Terraces"],["rice terrace","Longji Rice Terraces"],
  ["yangshuo","Yangshuo County"],
  ["window of the world","Window of the World"],
  ["shenzhen bay","Shenzhen Bay"],
  ["ping an finance","Ping An Finance Centre"],
  ["great wall","Great Wall of China"],["forbidden city","Forbidden City"],
  ["temple of heaven","Temple of Heaven"],
  ["summer palace","Summer Palace"],
  ["west lake","West Lake"],
];

const CITY_WIKI: Record<string,string> = {
  Shanghai:"Shanghai",Chengdu:"Chengdu",Guilin:"Guilin",Shenzhen:"Shenzhen",
  Beijing:"Beijing",Hangzhou:"Hangzhou",Xian:"Xi'an",
};

// Descriptors to strip from the end so we get the core attraction name
const STRIP_SUFFIXES = /\s+(sunset walk|observation deck|walking tour|night walk|night cruise|night view|dinner|lunch|breakfast|transfer|visit|tour|cruise|admission|entrance)(\s.*)?$/i;

const FOOD_WIKI_MAP: [string, string][] = [
  ["xiaolongbao","Xiaolongbao"],["soup dumpling","Xiaolongbao"],
  ["dumpling","Jiaozi"],["dim sum","Dim sum"],
  ["peking duck","Peking duck"],["beijing duck","Peking duck"],
  ["hot pot","Hot pot"],["hotpot","Hot pot"],["shabu","Hot pot"],
  ["mapo tofu","Mapo tofu"],["mapo","Mapo tofu"],
  ["noodle","Chinese noodles"],["ramen","Ramen"],["pho","Pho"],
  ["sichuan","Sichuan cuisine"],["szechuan","Sichuan cuisine"],
  ["cantonese","Cantonese cuisine"],["yum cha","Dim sum"],
  ["wonton","Wonton"],["baozi","Baozi"],["bao","Baozi"],
  ["congee","Congee"],["fried rice","Fried rice"],
  ["bbq","Barbecue"],["roast","Roasting"],
  ["seafood","Seafood"],["fish","Fish as food"],
  ["steak","Steak"],["burger","Hamburger"],
  ["sushi","Sushi"],["japanese","Japanese cuisine"],
  ["italian","Italian cuisine"],["pasta","Pasta"],
  ["yunnan","Yunnan cuisine"],["beijing","Beijing cuisine"],
  ["shanghai cuisine","Shanghai cuisine"],["shanghainese","Shanghai cuisine"],
];

function resolveWikiTitle(title: string, city: string, type?: string): string {
  const lower = title.toLowerCase();

  // For meals: try to match specific dish/cuisine, then fall back to generic Chinese food
  if (type === "meal") {
    for (const [kw, wt] of FOOD_WIKI_MAP) if (lower.includes(kw)) return wt;
    return "Chinese cuisine";
  }

  // 1. Strip Chinese characters and parenthetical content
  let clean = title
    .replace(/[一-鿿㐀-䶿＀-￯]+/g, "")
    .replace(/\s*[((（][^)）]*[)）]/g, "")
    .replace(/\s*,.*$/, "")
    .replace(STRIP_SUFFIXES, "")
    .trim();

  // 2. Check explicit map for cases where Wikipedia title differs
  const cleanLower = clean.toLowerCase();
  for (const [kw, wt] of WIKI_TITLE_MAP) if (cleanLower.includes(kw)) return wt;

  // 3. Use cleaned name directly — Wikipedia usually has the article
  return clean || (CITY_WIKI[city] ?? "China");
}

function wikiSrc(wikiTitle: string) {
  return `/api/wiki-image?title=${encodeURIComponent(wikiTitle)}`;
}

function imageCandidatesFor(item: EditItem, city: string): string[] {
  const primary = resolveWikiTitle(item.title, city, item.type);
  const candidates = [primary];
  const lower = `${item.title} ${item.chineseName ?? ""} ${item.note ?? ""}`.toLowerCase();

  if (item.type === "meal" || /food|meal|dining|lunch|dinner|breakfast|cuisine|restaurant|hotpot|hot pot|snack|market|夜市|午餐|美食/.test(lower)) {
    candidates.push("Chinese cuisine", "Sichuan cuisine", "Street food");
  } else if (/panda|熊猫/.test(lower)) {
    candidates.push("Giant panda", "Chengdu Research Base of Giant Panda Breeding");
  } else if (/museum|history|temple|shrine|文化|博物馆|寺|祠/.test(lower)) {
    candidates.push("Chinese architecture", CITY_WIKI[city] ?? "China");
  } else if (/park|garden|nature|river|mountain|公园|园|山|河/.test(lower)) {
    candidates.push("Chinese garden", CITY_WIKI[city] ?? "China");
  } else {
    candidates.push(CITY_WIKI[city] ?? "China", "China");
  }

  return [...new Set(candidates.filter(Boolean))];
}

// ─── weather lookup (seasonal estimates — fallback when Amap has no forecast) ──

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

const TRANSIT_ICONS: Record<string, string> = { walk:"🚶", metro:"🚇", taxi:"🚕", bus:"🚌", transit:"🚇", drive:"🚗" };

const MODE_META: Record<string, { icon: string; amap: string; label: string }> = {
  walk:    { icon: "🚶", amap: "walk", label: "Walk" },
  transit: { icon: "🚇", amap: "bus",  label: "Transit" },
  drive:   { icon: "🚗", amap: "car",  label: "Drive" },
};
const ALL_MODES = ["walk", "transit", "drive"] as const;

// Straight-line distance (km) — used to pick the single default mode before routing.
function haversineKm(a: EditItem, b: EditItem): number {
  if (a.lat == null || a.lng == null || b.lat == null || b.lng == null) return Infinity;
  const R = 6371;
  const dLat = ((b.lat - a.lat) * Math.PI) / 180;
  const dLng = ((b.lng - a.lng) * Math.PI) / 180;
  const la1 = (a.lat * Math.PI) / 180;
  const la2 = (b.lat * Math.PI) / 180;
  const h = Math.sin(dLat / 2) ** 2 + Math.sin(dLng / 2) ** 2 * Math.cos(la1) * Math.cos(la2);
  return 2 * R * Math.asin(Math.min(1, Math.sqrt(h)));
}

function kmLabel(m: number): string {
  return m >= 1000 ? `${(m / 1000).toFixed(1)} km` : `${m} m`;
}

interface TransitOption { mode: string; durationMin: number; distanceM: number }

function TransitPill({ options, expanded, onExpand, from, to, accent, fallbackMinutes, fallbackMode }: {
  options?: TransitOption[];
  expanded?: boolean;
  onExpand: () => void;
  from: EditItem;
  to: EditItem;
  accent: string;
  fallbackMinutes: number;
  fallbackMode: string;
}) {
  const canLink = from.lng != null && to.lng != null;

  // Real Amap options: default shows the one picked mode; "+ modes" fetches the rest.
  if (options && options.length && canLink) {
    const shown = expanded ? options : options.slice(0, 1);
    return (
      <div className="flex-none flex flex-col gap-0.5 self-center px-1 py-1" style={{ width: 86 }}>
        {shown.map(o => {
          const meta = MODE_META[o.mode] ?? { icon: "🚇", amap: "bus", label: o.mode };
          const href = amapNavUrl(from, to, meta.amap);
          return (
            <a
              key={o.mode}
              href={href}
              target="_blank"
              rel="noopener noreferrer"
              onClick={(e) => e.stopPropagation()}
              aria-label={`Open ${meta.label} directions in Amap`}
              title={`${meta.label} · ${kmLabel(o.distanceM)} — open in Amap`}
              className="flex cursor-pointer items-center justify-center gap-1 rounded-full px-1.5 py-0.5 transition-colors hover:bg-wallet-receipt"
            >
              <span className="text-sm leading-none">{meta.icon}</span>
              <span className="mono-label text-[11px] font-semibold leading-none" style={{ color: accent }}>{o.durationMin}′ ↗</span>
            </a>
          );
        })}
        {!expanded && (
          <button
            onClick={onExpand}
            title="Compare walking / transit / driving"
            className="mono-label rounded-full px-1.5 py-0.5 text-[10px] text-wallet-muted transition-colors hover:bg-wallet-receipt hover:text-wallet-ink"
          >
            + modes
          </button>
        )}
      </div>
    );
  }

  // Fallback: single LLM estimate before real routes are available (not clickable).
  const fallbackMeta = MODE_META[fallbackMode] ?? {
    icon: TRANSIT_ICONS[fallbackMode] ?? "🚇",
    amap: fallbackMode === "taxi" ? "car" : fallbackMode,
    label: fallbackMode,
  };
  const fallbackHref = canLink ? amapNavUrl(from, to, fallbackMeta.amap) : undefined;
  if (fallbackHref) {
    return (
      <a
        href={fallbackHref}
        target="_blank"
        rel="noopener noreferrer"
        onClick={(e) => e.stopPropagation()}
        aria-label={`Open ${fallbackMeta.label} directions in Amap`}
        title={`Open in Amap · ${fallbackMeta.label}`}
        className="flex-none flex cursor-pointer flex-col items-center justify-center gap-1 self-center rounded-full px-1 py-2 transition-colors hover:bg-wallet-receipt"
        style={{ width: 72 }}
      >
        <span className="text-xl leading-none">{fallbackMeta.icon}</span>
        <span className="mono-label text-xs font-semibold leading-none" style={{ color: accent }}>{fallbackMinutes} min ↗</span>
      </a>
    );
  }

  return (
    <div className="flex-none flex flex-col items-center justify-center gap-1 self-center px-1" style={{ width: 72 }}>
      <span className="text-xl leading-none">{TRANSIT_ICONS[fallbackMode] ?? "🚇"}</span>
      <span className="mono-label text-xs font-semibold leading-none" style={{ color: accent }}>{fallbackMinutes} min</span>
    </div>
  );
}

// ─── activity mini-card (horizontal strip) ────────────────────────────────────

function ActivityCard({
  item, city, accent, onAssist, onLocate, onRemove, onToBucket,
}: {
  item: EditItem;
  city: string;
  accent: string;
  onAssist: (item: AssistItem) => void;
  onLocate: (id: string) => void;
  onRemove?: () => void;
  onToBucket?: () => void;
}) {
  const [imgError, setImgError] = useState(false);
  const [imgIndex, setImgIndex] = useState(0);
  const info = getBookingInfo(item.title);
  const endTime = addHours(item.timeBlock, item.duration ?? 2);
  const imgCandidates = imageCandidatesFor(item, city);
  const imgSrc = wikiSrc(imgCandidates[Math.min(imgIndex, imgCandidates.length - 1)]);

  return (
    <div
      className="flex-none overflow-hidden rounded-2xl border border-wallet-line bg-white shadow-sm"
      style={{ width: 280 }}
    >
      {/* image */}
      <div className="relative overflow-hidden bg-wallet-receipt" style={{ height: 160 }}>
        {!imgError ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={imgSrc}
            alt={item.title}
            className="h-full w-full object-cover"
            onError={() => {
              setImgIndex((i) => {
                const next = i + 1;
                if (next >= imgCandidates.length) setImgError(true);
                return next;
              });
            }}
          />
        ) : (
          <div className="flex h-full w-full items-end p-3 text-white text-xs font-medium"
            style={{ background: `linear-gradient(135deg, ${accent}cc, ${accent}66)` }}>
            {item.title}
          </div>
        )}

        {/* edit controls */}
        {(onRemove || onToBucket) && (
          <div className="absolute right-2 top-2 flex gap-1.5">
            {onToBucket && (
              <button onClick={onToBucket} title="Move to To-Plan"
                className="grid h-7 w-7 place-items-center rounded-full bg-white/85 text-sm text-wallet-ink shadow hover:bg-white">↩</button>
            )}
            {onRemove && (
              <button onClick={onRemove} title="Remove from day"
                className="grid h-7 w-7 place-items-center rounded-full bg-white/85 text-sm leading-none text-wallet-clay shadow hover:bg-white">✕</button>
            )}
          </div>
        )}
      </div>

      {/* content */}
      <div className="p-4">
        {/* time + type */}
        <p className="mono-label mb-1.5 text-xs font-semibold" style={{ color: accent }}>
          {item.timeBlock} — {endTime} · {TYPE_LABELS[item.type] ?? item.type}
        </p>

        {/* AI optimisation reason */}
        {item.aiReason && (
          <p className="mb-1.5 flex items-start gap-1 text-xs font-medium" style={{ color: accent }}>
            <span>✨</span><span>{item.aiReason}</span>
          </p>
        )}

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
          <button
            onClick={() => onLocate(item.id)}
            className="flex items-center gap-1.5 text-xs font-medium hover:opacity-70 transition-opacity"
            style={{ color: accent }}
          >
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/>
            </svg>
            Map
          </button>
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

// ─── sortable wrapper (drag to reorder within a day) ─────────────────────────

function SortableActivity({ id, children }: { id: string; children: ReactNode }) {
  const { attributes, listeners, setNodeRef, transform, transition, isDragging } = useSortable({ id });
  return (
    <div
      ref={setNodeRef}
      style={{
        transform: CSS.Transform.toString(transform),
        transition,
        opacity: isDragging ? 0.6 : 1,
        zIndex: isDragging ? 30 : undefined,
      }}
      className="relative flex-none"
    >
      <button
        {...attributes}
        {...listeners}
        aria-label="Drag to reorder"
        className="absolute left-2 top-2 z-10 grid h-7 w-7 cursor-grab place-items-center rounded-full bg-white/85 text-wallet-muted shadow hover:bg-white active:cursor-grabbing"
        style={{ touchAction: "none" }}
      >
        ⠿
      </button>
      {children}
    </div>
  );
}

// ─── day card ─────────────────────────────────────────────────────────────────

function DayCard({
  day, city, accent, weather, onAssist,
  onReorder, onRemove, onToBucket, onResolveCoord, onAddPlace, onExpandSegment,
  onOptimize, onUndo, onViewRoute, optimizing, optimizeMsg, canUndo,
}: {
  day: EditDay;
  city: string;
  accent: string;
  weather: WeatherInfo | null;
  onAssist: (item: AssistItem) => void;
  onReorder: (dayId: string, from: number, to: number) => void;
  onRemove: (dayId: string, itemId: string) => void;
  onToBucket: (dayId: string, itemId: string) => void;
  onResolveCoord: (dayId: string, itemId: string, lng: number, lat: number) => void;
  onAddPlace: (place: PickedPlace) => void;
  onExpandSegment: (toItemId: string) => void;
  onOptimize: (dayId: string) => void;
  onUndo: (dayId: string) => void;
  onViewRoute?: () => void;
  optimizing: boolean;
  optimizeMsg?: string;
  canUndo: boolean;
}) {
  const [mapOpen, setMapOpen] = useState(false);
  const [focus, setFocus] = useState<{ id: string; n: number } | null>(null);

  const locate = (id: string) => {
    setMapOpen(true);
    setFocus(f => ({ id, n: (f?.n ?? 0) + 1 }));
  };

  const sensors = useSensors(useSensor(PointerSensor, { activationConstraint: { distance: 6 } }));
  const handleDragEnd = (e: DragEndEvent) => {
    const { active, over } = e;
    if (!over || active.id === over.id) return;
    const from = day.items.findIndex(i => i.id === active.id);
    const to = day.items.findIndex(i => i.id === over.id);
    if (from < 0 || to < 0) return;
    onReorder(day.id, from, to);
  };

  const mapKey = day.items.map(i => `${i.id}:${i.lng ?? ""}:${i.lat ?? ""}`).join(",");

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

        <div className="ml-auto flex items-center gap-2">
          {canUndo && (
            <button
              onClick={() => onUndo(day.id)}
              className="mono-label rounded-full px-3 py-1 text-xs font-semibold hover:opacity-80"
              style={{ background: "rgba(255,255,255,0.18)", color: "#fff" }}
            >
              ↶ Undo
            </button>
          )}
          <button
            onClick={() => onOptimize(day.id)}
            disabled={optimizing || day.items.length < 2}
            className="mono-label flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold hover:opacity-80 disabled:opacity-40"
            style={{ background: "rgba(255,255,255,0.18)", color: "#fff" }}
          >
            ✨ {optimizing ? "Optimising..." : "AI Optimise"}
          </button>
          <button
            onClick={() => { if (!mapOpen) onViewRoute?.(); setMapOpen(o => !o); }}
            aria-expanded={mapOpen}
            className="mono-label flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold transition-opacity hover:opacity-80"
            style={{ background: "rgba(255,255,255,0.18)", color: "#fff" }}
          >
            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
              <path d="M3 12h18M3 6h18M3 18h18"/>
            </svg>
            {mapOpen ? "Hide Map" : "View Route"}
          </button>
        </div>
      </div>

      {/* weather tip strip */}
      {weather && (
        <div className="px-6 py-2 text-xs text-wallet-muted border-b border-wallet-line" style={{ background: `${accent}0a` }}>
          {weather.condition} · {weather.tip}
        </div>
      )}

      {/* AI optimise summary */}
      {optimizeMsg && (
        <div className="flex items-center gap-2 border-b border-wallet-line px-6 py-2 text-xs" style={{ background: `${accent}12`, color: accent }}>
          <span>✨</span><span className="font-medium">{optimizeMsg}</span>
        </div>
      )}

      {/* horizontal activity strip (drag to reorder) */}
      <DndContext sensors={sensors} collisionDetection={closestCenter} onDragEnd={handleDragEnd}>
        <SortableContext items={day.items.map(i => i.id)} strategy={horizontalListSortingStrategy}>
          <div className="flex items-start gap-0 overflow-x-auto p-5" style={{ scrollbarWidth: "thin" }}>
            {day.items.map((item, idx) => {
              const previous = day.items[idx - 1] ?? item;
              const hasAmapLinkFallback =
                idx > 0 &&
                previous?.lng != null &&
                previous.lat != null &&
                item.lng != null &&
                item.lat != null;
              const fallbackMode =
                item.transitMode ?? (hasAmapLinkFallback && haversineKm(previous, item) < 1.5 ? "walk" : "transit");
              const fallbackMinutes = item.transitMinutes ?? 15;

              return (
                <div key={item.id} className="flex items-center">
                  {idx > 0 && (item.transitOptions?.length || item.transitMinutes != null || hasAmapLinkFallback) && (
                    <TransitPill
                      options={item.transitOptions}
                      expanded={item.transitExpanded}
                      onExpand={() => onExpandSegment(item.id)}
                      from={previous}
                      to={item}
                      accent={accent}
                      fallbackMinutes={fallbackMinutes}
                      fallbackMode={fallbackMode}
                    />
                  )}
                  <SortableActivity id={item.id}>
                    <ActivityCard
                      item={item}
                      city={city}
                      accent={accent}
                      onAssist={onAssist}
                      onLocate={locate}
                      onRemove={() => onRemove(day.id, item.id)}
                      onToBucket={() => onToBucket(day.id, item.id)}
                    />
                  </SortableActivity>
                </div>
              );
            })}
            {day.items.length === 0 && (
              <p className="px-2 py-6 text-sm text-wallet-muted">No stops yet — add from the To-Plan list above.</p>
            )}
            {/* end spacer */}
            <div className="flex-none w-1" />
          </div>
        </SortableContext>
      </DndContext>

      {/* embedded Amap route map (lazy — only mounts when opened) */}
      {mapOpen && (
        <div className="border-t border-wallet-line p-5">
          <AmapDayMap
            key={mapKey}
            stops={day.items.map(it => ({ id: it.id, title: it.title, chineseName: it.chineseName, chineseAddress: it.chineseAddress, lng: it.lng, lat: it.lat }))}
            city={city}
            accent={accent}
            focus={focus}
            onResolved={(id, lng, lat) => onResolveCoord(day.id, id, lng, lat)}
            onAddPlace={onAddPlace}
          />
        </div>
      )}
    </div>
  );
}

const DEMO_ACCESS_CODE_STORAGE_KEY = "gochina-demo-access-code";
const DEMO_ACCESS_HEADER = "x-demo-access-code";

function demoApiHeaders(includeJson = true): Record<string, string> {
  const headers: Record<string, string> = {
    [DEMO_ACCESS_HEADER]: sessionStorage.getItem(DEMO_ACCESS_CODE_STORAGE_KEY) ?? "",
  };
  if (includeJson) headers["Content-Type"] = "application/json";
  return headers;
}

// ─── main ─────────────────────────────────────────────────────────────────────

export function ResultMount() {
  const params       = useSearchParams();
  const router       = useRouter();
  const city         = params.get("city") ?? "Shanghai";
  const startDate    = params.get("startDate") ?? "";
  const endDate      = params.get("endDate") ?? "";
  const budget       = parseFloat(params.get("budget") ?? "");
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

  // editable itinerary
  const [editDays, setEditDays] = useState<EditDay[]>([]);
  const [bucket, setBucket] = useState<EditItem[]>([]);
  const [undoSnap, setUndoSnap] = useState<Record<string, EditItem[]>>({});
  const [optimizingDay, setOptimizingDay] = useState<string | null>(null);
  const [optimizeMsg, setOptimizeMsg] = useState<Record<string, string>>({});

  // result_view + time_on_page tracking
  useEffect(() => {
    if (!result) return;
    track("result_view", { days: result.days.length, budget_eur: budget }, result.destination);
    const enteredAt = Date.now();
    const sendTimeOnPage = () => {
      const seconds = Math.round((Date.now() - enteredAt) / 1000);
      const payload = JSON.stringify({
        event: "time_on_page",
        session_id: typeof sessionStorage !== "undefined" ? sessionStorage.getItem("gochina_sid") : null,
        city: result.destination,
        properties: { seconds },
      });
      if (navigator.sendBeacon) {
        navigator.sendBeacon("/api/analytics", new Blob([payload], { type: "application/json" }));
      }
    };
    window.addEventListener("beforeunload", sendTimeOnPage);
    return () => {
      window.removeEventListener("beforeunload", sendTimeOnPage);
      sendTimeOnPage();
    };
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [result]);

  // UAT survey
  const [uatSatisfaction, setUatSatisfaction] = useState(0);
  const [uatUsability, setUatUsability]       = useState<"yes" | "maybe" | "no" | "">("");
  const [uatAiQuality, setUatAiQuality]       = useState(0);
  const [uatStatus, setUatStatus]             = useState<"idle" | "submitting" | "done" | "error">("idle");

  // real Amap forecast keyed by date (today + 3 days); seasonal table fills the rest
  const [liveWeather, setLiveWeather] = useState<Record<string, WeatherInfo>>({});

  // tracks which day signature we have already fetched real Amap travel times for
  const [routesKey, setRoutesKey] = useState<Record<string, string>>({});
  const geocodeKeyRef = useRef("");

  useEffect(() => {
    if (!startDate || !endDate || isNaN(budget) || budget <= 0) { router.replace("/planner"); return; }
    const t0 = Date.now();
    fetch("/api/planner/generate", {
      method: "POST",
      headers: demoApiHeaders(),
      body: JSON.stringify({ city, startDate, endDate, budget, pace, interests, departureCity, notes }),
    })
      .then(async (res) => {
        const data: unknown = await res.json().catch(() => null);
        if (!res.ok) {
          const message = data && typeof data === "object" && "error" in data && typeof data.error === "string"
            ? data.error
            : "Failed to generate itinerary.";
          track("generation_error", { error: message }, city);
          throw new Error(message);
        }
        const normalized = normalizePlannerResponse(data);
        if (!normalized) {
          track("generation_error", { error: "invalid_response" }, city);
          throw new Error("The planner returned an invalid response. Please try again.");
        }
        return normalized;
      })
      .then((d: PlannerResponse) => {
        const latency_ms = Date.now() - t0;
        const total = d.budgetSummary?.total ?? 0;
        const budget_accuracy = budget > 0 ? Math.abs(total - budget) / budget : null;
        track("generation_success", { latency_ms, days: d.days.length, budget_eur: budget, budget_accuracy }, city);
        setResult(d);
        setEditDays(d.days.map(day => ({
          id: day.id,
          dayNumber: day.dayNumber,
          dateLabel: day.dateLabel,
          items: day.items as EditItem[],
        })));
      })
      .catch((e: unknown) => setError(e instanceof Error ? e.message : "Something went wrong."))
      .finally(() => setLoading(false));
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // ── editing handlers ──────────────────────────────────────────────────────
  const reorderDay = (dayId: string, from: number, to: number) =>
    setEditDays(days => days.map(d => d.id === dayId ? { ...d, items: reorderWithinDay(d.items, from, to) } : d));

  const removeFromDay = (dayId: string, itemId: string) =>
    setEditDays(days => days.map(d => d.id === dayId ? { ...d, items: restampTimes(removeById(d.items, itemId)) } : d));

  const moveDayItemToBucket = (dayId: string, itemId: string) => {
    const day = editDays.find(d => d.id === dayId);
    const it = day?.items.find(x => x.id === itemId);
    if (!it) return;
    setBucket(b => b.some(x => x.id === it.id) ? b : [...b, { ...it, aiReason: undefined }]);
    setEditDays(days => days.map(d => d.id === dayId ? { ...d, items: restampTimes(removeById(d.items, itemId)) } : d));
  };

  const removeFromBucket = (itemId: string) =>
    setBucket(b => b.filter(x => x.id !== itemId));

  const addBucketItemToDay = (itemId: string, dayId: string) => {
    const it = bucket.find(x => x.id === itemId);
    if (!it) return;
    setBucket(b => b.filter(x => x.id !== itemId));
    setEditDays(days => days.map(d => d.id === dayId ? { ...d, items: insertAt(d.items, it) } : d));
  };

  // Patch a place's English title + pinyin wherever it currently lives.
  const patchPlaceName = (id: string, english: string, pinyin: string) => {
    const apply = (it: EditItem) =>
      it.id === id ? { ...it, title: english || it.title, pinyin: pinyin || it.pinyin } : it;
    setBucket(b => b.map(apply));
    setEditDays(days => days.map(d => ({ ...d, items: d.items.map(apply) })));
  };

  const addPlaceToBucket = (place: PickedPlace) => {
    const id =
      typeof crypto !== "undefined" && crypto.randomUUID
        ? crypto.randomUUID()
        : `p-${Date.now()}-${Math.round(Math.random() * 1e6)}`;
    // Add immediately with the Chinese name (instant feedback); upgrade to English below.
    const item: EditItem = {
      id,
      timeBlock: "",
      title: place.title,
      type: "poi",
      note: "",
      duration: 1.5,
      chineseName: place.chineseName,
      chineseAddress: place.chineseAddress,
      lng: place.lng,
      lat: place.lat,
    };
    setBucket(b => [...b, item]);

    // If the tapped label is already English, keep it. Only translate Chinese names
    // to English + pinyin to match the AI itinerary. Soft-fails (keeps the original).
    const cn = place.chineseName || place.title;
    if (cn && /[一-鿿]/.test(cn)) {
      fetch("/api/translate-place", {
        method: "POST",
        headers: demoApiHeaders(),
        body: JSON.stringify({ name: cn, address: place.chineseAddress }),
      })
        .then(r => (r.ok ? r.json() : null))
        .then(d => { if (d?.english) patchPlaceName(id, d.english, d.pinyin ?? ""); })
        .catch(() => {});
    }
  };

  const setItemCoord = (dayId: string, itemId: string, lng: number, lat: number) =>
    setEditDays(days => days.map(d => d.id === dayId
      ? { ...d, items: d.items.map(it => it.id === itemId ? { ...it, lng, lat } : it) }
      : d));

  const optimizeDay = async (dayId: string) => {
    const day = editDays.find(d => d.id === dayId);
    if (!day || day.items.length < 2) return;
    setUndoSnap(s => ({ ...s, [dayId]: day.items }));
    setOptimizingDay(dayId);

    let applied: EditItem[] | null = null;
    let message = "";
    try {
      const res = await fetch("/api/planner/optimize", {
        method: "POST",
        headers: demoApiHeaders(),
        body: JSON.stringify({
          city: result?.destination ?? city,
          items: day.items.map(it => ({
            id: it.id, title: it.title, chineseName: it.chineseName,
            type: it.type, duration: it.duration, lng: it.lng, lat: it.lat,
          })),
        }),
      });
      if (res.ok) {
        const data = await res.json();
        applied = applyOptimizeResult(day.items, data);
        if (applied) message = typeof data.summary === "string" && data.summary ? data.summary : "Reordered by AI.";
      }
    } catch {
      // fall through to the offline optimizer below
    }
    if (!applied) {
      const local = localOptimize(day.items);
      applied = applyOptimizeResult(day.items, local);
      message = `${local.summary ?? "Reordered locally."} (offline)`;
    }
    if (applied) {
      const next = applied;
      setEditDays(days => days.map(d => d.id === dayId ? { ...d, items: next } : d));
      setOptimizeMsg(m => ({ ...m, [dayId]: message }));
    }
    setOptimizingDay(null);
  };

  const undoDay = (dayId: string) => {
    const snap = undoSnap[dayId];
    if (!snap) return;
    setEditDays(days => days.map(d => d.id === dayId ? { ...d, items: snap } : d));
    setUndoSnap(s => { const n = { ...s }; delete n[dayId]; return n; });
    setOptimizeMsg(m => { const n = { ...m }; delete n[dayId]; return n; });
  };

  // ── real travel times via Amap routing ──
  type ModeResult = { durationMin: number; distanceM: number } | null;
  type SegModes = Partial<Record<"walk" | "transit" | "drive", ModeResult>> | null;

  // merge=false → replace options (fresh fetch for a segment);
  // merge=true  → add the fetched modes to existing options (user expanded).
  const applyRoutesToDay = (dayId: string, results: SegModes[], merge: boolean) => {
    setEditDays(days => days.map(d => {
      if (d.id !== dayId) return d;
      const items = d.items.map((it, idx) => {
        if (idx === 0) return it;
        const r = results[idx - 1];
        if (!r) return it;
        const byMode = new Map<string, TransitOption>(
          merge ? (it.transitOptions ?? []).map(o => [o.mode, o]) : [],
        );
        for (const m of ALL_MODES) {
          const v = r[m];
          if (v) byMode.set(m, { mode: m, durationMin: v.durationMin, distanceM: v.distanceM });
        }
        const opts = ALL_MODES.map(m => byMode.get(m)).filter((o): o is TransitOption => !!o);
        if (!opts.length) return it;
        const walkOpt = opts.find(o => o.mode === "walk");
        const transitOpt = opts.find(o => o.mode === "transit");
        const primary = walkOpt && walkOpt.distanceM < 1500 ? walkOpt : (transitOpt ?? opts[0]);
        return {
          ...it,
          transitOptions: opts,
          transitMinutes: primary.durationMin,
          transitMode: primary.mode,
          transitDistanceM: primary.distanceM,
          transitExpanded: merge ? true : false,
        };
      });
      return { ...d, items: restampTimes(items) };
    }));
  };

  // Default fetch: ONE mode per segment (walk for short hops, else transit).
  const fetchRoutesForDay = async (day: EditDay, sig: string) => {
    setRoutesKey(k => ({ ...k, [day.id]: sig })); // guard against duplicate fetches
    const segments: { from?: [number, number]; to?: [number, number]; modes?: string[] }[] = [];
    let any = false;
    for (let i = 1; i < day.items.length; i++) {
      const a = day.items[i - 1];
      const b = day.items[i];
      if (a.lng == null || a.lat == null || b.lng == null || b.lat == null) {
        segments.push({});
        continue;
      }
      const mode = haversineKm(a, b) < 1.5 ? "walk" : "transit";
      segments.push({ from: [a.lng, a.lat], to: [b.lng, b.lat], modes: [mode] });
      any = true;
    }
    if (!any) return;
    try {
      const res = await fetch("/api/route", {
        method: "POST",
        headers: demoApiHeaders(),
        body: JSON.stringify({ city: result?.destination ?? city, segments }),
      });
      if (!res.ok) return;
      const data = await res.json();
      applyRoutesToDay(day.id, (data.results ?? []) as SegModes[], false);
    } catch {
      // keep the LLM estimate on failure
    }
  };

  // Expand: fetch the remaining modes for a single segment on demand.
  const expandSegment = async (dayId: string, toItemId: string) => {
    const day = editDays.find(d => d.id === dayId);
    if (!day) return;
    const idx = day.items.findIndex(i => i.id === toItemId);
    if (idx <= 0) return;
    const a = day.items[idx - 1];
    const b = day.items[idx];
    const markExpanded = () =>
      setEditDays(days => days.map(d => d.id !== dayId ? d
        : { ...d, items: d.items.map(it => it.id === toItemId ? { ...it, transitExpanded: true } : it) }));

    const have = new Set((b.transitOptions ?? []).map(o => o.mode));
    const missing = ALL_MODES.filter(m => !have.has(m));
    if (a.lng == null || a.lat == null || b.lng == null || b.lat == null || !missing.length) {
      markExpanded();
      return;
    }
    try {
      const res = await fetch("/api/route", {
        method: "POST",
        headers: demoApiHeaders(),
        body: JSON.stringify({
          city: result?.destination ?? city,
          segments: [{ from: [a.lng, a.lat], to: [b.lng, b.lat], modes: missing }],
        }),
      });
      const data = res.ok ? await res.json() : { results: [] };
      const r = (data.results?.[0] ?? null) as SegModes;
      if (!r) { markExpanded(); return; }
      const aligned: SegModes[] = new Array(day.items.length - 1).fill(null);
      aligned[idx - 1] = r;
      applyRoutesToDay(dayId, aligned, true);
    } catch {
      markExpanded();
    }
  };

  // Auto-fetch real travel times: fetch any segment whose BOTH endpoints have
  // coordinates (resolved when the map opens). A stop that fails to geocode only
  // affects its own segments — the rest still upgrade. The signature includes the
  // coord-coverage so it refetches as more coordinates arrive, then settles.
  useEffect(() => {
    editDays.forEach(day => {
      if (day.items.length < 2) return;
      const routable = day.items.some((it, i) =>
        i > 0 && it.lng != null && it.lat != null && day.items[i - 1].lng != null && day.items[i - 1].lat != null);
      if (!routable) return;
      const sig = day.items.map(i => `${i.id}${i.lng != null ? "+" : "-"}`).join(",");
      if (routesKey[day.id] === sig) return;
      fetchRoutesForDay(day, sig);
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [editDays]);

  // ── live weather: Amap REST forecast covers today + 3 days; seasonal table fills the rest
  useEffect(() => {
    const destination = result?.destination;
    if (!destination) return;
    let cancelled = false;
    fetch(`/api/weather?city=${encodeURIComponent(destination)}`, {
      headers: demoApiHeaders(false),
    })
      .then(r => r.ok ? r.json() : null)
      .then((data) => {
        if (cancelled || !data?.casts) return;
        const map: Record<string, WeatherInfo> = {};
        for (const c of data.casts) {
          if (c?.date) map[c.date] = amapForecastToWeather(c);
        }
        setLiveWeather(map);
      })
      .catch(() => {});
    return () => { cancelled = true; };
  }, [result?.destination]);

  // ── geocode all stops on load so travel times show without opening the map ──
  useEffect(() => {
    if (!result) return;
    const stops = editDays
      .flatMap(d => d.items)
      .filter(it => (it.lng == null || it.lat == null) && (it.chineseName || it.title));
    if (!stops.length) return;
    const requestKey = `${result.destination}:${stops.map((stop) => `${stop.id}:${stop.chineseName || stop.title}`).join("|")}`;
    if (geocodeKeyRef.current === requestKey) return;
    geocodeKeyRef.current = requestKey;
    let cancelled = false;
    const ids = stops.map(s => s.id);
    const names = stops.map(s => s.chineseName || s.title);
    fetch("/api/geocode", {
      method: "POST",
      headers: demoApiHeaders(),
      body: JSON.stringify({ city: result.destination, names }),
    })
      .then(r => (r.ok ? r.json() : null))
      .then((data) => {
        if (cancelled || !Array.isArray(data?.results)) return;
        // Results are positionally aligned to the names we sent. Bail if the server
        // ever breaks that contract so we never assign coordinates to the wrong stop.
        if (data.results.length !== ids.length) return;
        const coordById = new Map<string, { lng: number; lat: number }>();
        ids.forEach((id, i) => { if (data.results[i]) coordById.set(id, data.results[i]); });
        if (!coordById.size) return;
        setEditDays(days => days.map(d => ({
          ...d,
          items: d.items.map(it => {
            const c = coordById.get(it.id);
            return c ? { ...it, lng: c.lng, lat: c.lat } : it;
          }),
        })));
      })
      .catch(() => {});
    return () => { cancelled = true; };
  }, [result?.destination, editDays]);

  const handleSave = async () => {
    if (!result || !saveName.trim()) return;
    setSaveStatus("saving");
    try {
      const res = await fetch("/api/plans/save", {
        method: "POST",
        headers: { "Content-Type": "application/json", ...authHeaders() },
        body: JSON.stringify({ name: saveName.trim(), plan: { ...result, days: editDays } }),
      });
      if (!res.ok) throw new Error("Failed");
      setSaveStatus("done");
      track("save_plan_success", {}, result?.destination);
      setTimeout(() => { setShowSave(false); setSaveStatus("idle"); setSaveName(""); }, 1800);
    } catch {
      setSaveStatus("error");
    }
  };

  const handleUatSubmit = async () => {
    if (!result || uatSatisfaction === 0 || !uatUsability || uatAiQuality === 0) return;
    setUatStatus("submitting");
    const tripDays = result.days.length;
    try {
      const res = await fetch("/api/uat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          city: result.destination,
          trip_days: tripDays,
          budget_eur: budget,
          satisfaction: uatSatisfaction,
          usability: uatUsability,
          ai_quality: uatAiQuality,
        }),
      });
      if (!res.ok) throw new Error("Failed");
      setUatStatus("done");
    } catch {
      setUatStatus("error");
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
      <div className="print-hide sticky top-[73px] z-20 border-b border-wallet-line bg-wallet-paper/95 backdrop-blur-sm">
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
            onClick={() => { track("export_pdf", {}, result.destination); window.print(); }}
            className="mono-label shrink-0 rounded-full border border-wallet-line px-4 py-2 text-xs text-wallet-ink hover:border-wallet-ink transition-colors"
          >
            Export PDF
          </button>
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
          <p className="mono-label mt-2 text-xs text-wallet-muted">{startDate} → {endDate} · {result.days.length} days</p>
          {bs && (
            <div className="print-budget-summary hidden mt-4">
              {[
                { l: "Flights",    v: bs.flights },
                { l: "Hotel",      v: bs.hotel },
                { l: "Activities", v: bs.activities },
                { l: "Total",      v: bs.total },
              ].map(({ l, v }) => (
                <div key={l}>
                  <p style={{ fontSize: "9pt", color: "#888", marginBottom: "2px" }}>{l.toUpperCase()}</p>
                  <p style={{ fontSize: "12pt", fontWeight: 600 }}>€{Math.round(v)}</p>
                </div>
              ))}
            </div>
          )}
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

        {/* ── to-plan bucket ── */}
        <div className="print-hide rounded-2xl border border-dashed border-wallet-line p-5">
          <p className="mono-label mb-3 text-xs text-wallet-muted">TO-PLAN · {bucket.length}</p>
          <AddPlaceSearch city={result.destination} onPick={addPlaceToBucket} />
          {bucket.length > 0 && (
            <div className="mt-4 flex flex-wrap gap-2">
              {bucket.map(it => (
                <div key={it.id} className="flex items-center gap-2 rounded-full border border-wallet-line bg-white py-1.5 pl-3 pr-1.5">
                  <span className="text-xs font-medium text-wallet-ink">{it.title}</span>
                  <select
                    value=""
                    onChange={e => { if (e.target.value) addBucketItemToDay(it.id, e.target.value); }}
                    className="rounded-full bg-wallet-receipt px-2 py-1 text-xs text-wallet-ink"
                  >
                    <option value="">→ add to day</option>
                    {editDays.map(d => <option key={d.id} value={d.id}>Day {d.dayNumber}</option>)}
                  </select>
                  <button onClick={() => removeFromBucket(it.id)} className="grid h-6 w-6 place-items-center rounded-full text-wallet-muted hover:text-wallet-clay" aria-label="Remove">✕</button>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* ── day cards ── */}
        <div className="space-y-5">
          {editDays.map((day, idx) => {
            const dayDate = startDate ? addDays(startDate, day.dayNumber - 1) : startDate;
            const weather = liveWeather[dayDate] ?? getWeather(result.destination, dayDate);
            return (
            <DayCard
              key={day.id}
              day={day}
              city={result.destination}
              accent={DAY_ACCENTS[idx % DAY_ACCENTS.length]}
              weather={weather}
              onAssist={(item) => { track("card_assist_open", { title: item.title }, result.destination); setAssistItem(item); }}
              onReorder={reorderDay}
              onRemove={removeFromDay}
              onToBucket={moveDayItemToBucket}
              onResolveCoord={setItemCoord}
              onAddPlace={addPlaceToBucket}
              onExpandSegment={(itemId) => expandSegment(day.id, itemId)}
              onOptimize={optimizeDay}
              onUndo={undoDay}
              onViewRoute={() => track("view_route_click", { day: day.dayNumber }, result.destination)}
              optimizing={optimizingDay === day.id}
              optimizeMsg={optimizeMsg[day.id]}
              canUndo={!!undoSnap[day.id]}
            />
            );
          })}
        </div>

        {/* ── warnings ── */}
        {result.warnings.length > 0 && (
          <div className="rounded-xl border border-wallet-clay/30 bg-wallet-clay/10 p-4 space-y-1">
            {result.warnings.map((w, i) => <p key={i} className="text-sm text-wallet-ink">{w}</p>)}
          </div>
        )}

        {/* ── UAT survey ── */}
        <div className="print-hide rounded-2xl border border-wallet-line bg-wallet-receipt/40 p-8 space-y-8">
          <div>
            <p className="mono-label text-xs text-wallet-muted mb-1">QUICK FEEDBACK</p>
            <p className="text-base text-wallet-ink">Help us improve — takes 20 seconds.</p>
          </div>

          {uatStatus === "done" ? (
            <div className="py-6 text-center space-y-2">
              <p className="text-3xl">🙏</p>
              <p className="text-sm font-medium text-wallet-ink">Thank you! Your feedback has been recorded.</p>
              <p className="text-xs text-wallet-muted">It helps us make GoChina better for everyone.</p>
            </div>
          ) : (
            <>
              {/* Q1: Satisfaction */}
              <div className="space-y-3">
                <p className="text-sm font-medium text-wallet-ink">Overall, how satisfied are you with this itinerary?</p>
                <div className="flex items-center gap-1">
                  {[1,2,3,4,5].map(n => (
                    <button key={n} type="button" onClick={() => setUatSatisfaction(n)}
                      style={{ fontSize: "28px", color: n <= uatSatisfaction ? "#f59e0b" : "#d1d5db", transition: "color 0.15s, transform 0.1s" }}
                      onMouseEnter={e => { (e.currentTarget as HTMLButtonElement).style.transform = "scale(1.2)"; }}
                      onMouseLeave={e => { (e.currentTarget as HTMLButtonElement).style.transform = "scale(1)"; }}
                    >★</button>
                  ))}
                  {uatSatisfaction > 0 && (
                    <span className="ml-3 text-xs text-wallet-muted">
                      {["","Poor","Fair","Good","Great","Excellent"][uatSatisfaction]}
                    </span>
                  )}
                </div>
              </div>

              {/* Q2: Usability */}
              <div className="space-y-3">
                <p className="text-sm font-medium text-wallet-ink">Would you actually use this plan for your trip?</p>
                <div className="flex gap-3">
                  {([
                    { v: "yes",   label: "✈️  Yes, definitely" },
                    { v: "maybe", label: "🤔  Maybe" },
                    { v: "no",    label: "✗  No" },
                  ] as const).map(({ v, label }) => (
                    <button key={v} type="button" onClick={() => setUatUsability(v)}
                      className={`rounded-xl border px-4 py-2.5 text-sm transition-all ${
                        uatUsability === v
                          ? "border-wallet-ink bg-wallet-ink text-wallet-paper shadow-sm"
                          : "border-wallet-line bg-white text-wallet-ink hover:border-wallet-ink hover:shadow-sm"
                      }`}
                    >{label}</button>
                  ))}
                </div>
              </div>

              {/* Q3: AI Quality */}
              <div className="space-y-3">
                <p className="text-sm font-medium text-wallet-ink">Did the itinerary feel relevant to your preferences?</p>
                <div className="flex items-center gap-1">
                  {[1,2,3,4,5].map(n => (
                    <button key={n} type="button" onClick={() => setUatAiQuality(n)}
                      style={{ fontSize: "28px", color: n <= uatAiQuality ? "#f59e0b" : "#d1d5db", transition: "color 0.15s, transform 0.1s" }}
                      onMouseEnter={e => { (e.currentTarget as HTMLButtonElement).style.transform = "scale(1.2)"; }}
                      onMouseLeave={e => { (e.currentTarget as HTMLButtonElement).style.transform = "scale(1)"; }}
                    >★</button>
                  ))}
                  {uatAiQuality > 0 && (
                    <span className="ml-3 text-xs text-wallet-muted">
                      {["","Not at all","Slightly","Mostly","Very much","Perfectly"][uatAiQuality]}
                    </span>
                  )}
                </div>
              </div>

              {uatStatus === "error" && (
                <p className="text-xs text-wallet-clay">Something went wrong — please try again.</p>
              )}

              <button
                onClick={handleUatSubmit}
                disabled={uatSatisfaction === 0 || !uatUsability || uatAiQuality === 0 || uatStatus === "submitting"}
                className="mono-label rounded-full bg-wallet-ink px-8 py-2.5 text-xs text-wallet-paper disabled:opacity-30 hover:bg-wallet-clay transition-colors"
              >
                {uatStatus === "submitting" ? "Submitting…" : "Submit Feedback"}
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
